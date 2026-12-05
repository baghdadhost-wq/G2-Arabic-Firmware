#!/usr/bin/env python3
"""Execute exact relocated code from the rebuilt bundle in an isolated Thumb
CPU harness; compare all framebuffer bytes with the identical C host renderer.
Not a G2 board model, boot test or hardware proof.
"""
import ctypes,hashlib,json,pathlib,struct,sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_PROT_READ, UC_PROT_EXEC, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR
root=pathlib.Path(sys.argv[1])
report=json.loads((root/'dynamic-report.json').read_text())
entry=json.loads((root/'renderer-entry.json').read_text())
pin=json.loads((root/'dynamic-report.json').read_text())
assert pin['revision']=='G2Arabic/4' and pin['flashAuthorized'] is False
fixed=json.loads(pathlib.Path(sys.argv[2]).read_text())
for key in ('revision','stockSha256','candidateSha256','rawPayloadSha256','bundleBytes','payloadBytes'):assert pin[key]==fixed[key],key
bundle=(root/'arabic-experiment.bin').read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(bundle)==pin['candidateSha256']==report['candidateSha256']
assert len(bundle)==pin['bundleBytes']
payload=bundle[-pin['payloadBytes']:]
assert sha(payload)==pin['rawPayloadSha256']
blob=payload[entry['blobPayloadOffset']:entry['blobPayloadOffset']+entry['blobBytes']]
assert sha(blob)==entry['blobSha256']
draw=entry['sequenceOffset']
assert sha(blob[draw:draw+entry['sequenceBytes']])==entry['sequenceSha256']
raw=payload[32:]
base=0x438000
size=(len(raw)+4095)&~4095
pc=base+entry['blobPayloadOffset']-32+draw
assert pc%2==0 and base<=pc<base+len(raw)
# Actual production sequence decoder, no peripheral or function-return hooks.
# Only clear (9) and Arabic (11) paths, no resource pointers or side queries.
from unicorn import UC_PROT_WRITE,UC_HOOK_MEM_WRITE
host=ctypes.CDLL(sys.argv[3])
host.g2_ar_wire.argtypes=[ctypes.POINTER(ctypes.c_uint8),ctypes.c_uint32,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint32,ctypes.c_int]
host.g2_ar_wire.restype=ctypes.c_int
W,H=640,480;STRIDE=W//2;N=STRIDE*H
initial=bytes([0xa5])*32+bytes([0x22])*N+bytes([0xa5])*32
def ar(text,right=120,y=40,clip=None):
    b=text.encode();return bytes([11,4 if clip else 0])+(struct.pack('<hhHH',*clip) if clip else b'')+struct.pack('<hhB',right,y,len(b))+b
def seq(*ops):return struct.pack('<H',len(ops))+b''.join(struct.pack('<H',len(op))+op for op in ops)
def expected(calls,clear=None,shift=0):
    a=(ctypes.c_uint8*len(initial)).from_buffer_copy(initial)
    if clear is not None:ctypes.memset(ctypes.addressof(a)+32,clear*17,N)
    for op,clip in calls:
        x0,y0,x1,y1=clip
        assert host.g2_ar_wire(ctypes.cast(ctypes.byref(a,32),ctypes.POINTER(ctypes.c_uint8)),W,H,STRIDE,shift,x0,y0,x1,y1,op,len(op),1)==0
    return bytes(a)
mem=0x20000000;dst=mem+32;inp=0x21000000;STACK_BASE=0x22000000;stop=0x23000000;walk=0x24000000
def execute(data,apply,start=initial,shift=0):
    assert STACK_BASE==0x22000000 and STACK_BASE%4096==0, 'fixture stack mapping changed'
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
    u.mem_map(base,size);u.mem_write(base,raw);u.mem_protect(base,size,UC_PROT_READ|UC_PROT_EXEC)
    u.mem_map(mem,(len(start)+4095)&~4095);u.mem_write(mem,start)
    u.mem_map(inp,((len(data)+4095)//4096)*4096 or 4096);u.mem_write(inp,data);u.mem_protect(inp,((len(data)+4095)//4096)*4096 or 4096,UC_PROT_READ)
    u.mem_map(STACK_BASE,65536);u.mem_map(stop,4096);u.mem_write(stop,b'\x00\xbe')
    u.mem_map(walk,4096);u.mem_write(walk,struct.pack('<I',4096)+bytes(124))
    sp=STACK_BASE+65536-64
    # AAPCS: ctx, p, n, target.pixels in registers. Rest of by-value
    # 40-byte target (9 words), apply and walk on stack.
    u.mem_write(sp,struct.pack('<11I',W,H,STRIDE,shift&0xffffffff,0,0,0,0,0,apply,walk))
    for reg,val in [(UC_ARM_REG_R0,0),(UC_ARM_REG_R1,inp),(UC_ARM_REG_R2,len(data)),(UC_ARM_REG_R3,dst),(UC_ARM_REG_SP,sp),(UC_ARM_REG_LR,stop|1)]:u.reg_write(reg,val)
    done=[False];instructions=[0];low=[sp]
    def code(cpu,address,size,data):
        if address==stop:done[0]=True;cpu.emu_stop();return
        assert base<=address<base+len(raw)
        instructions[0]+=1;low[0]=min(low[0],cpu.reg_read(UC_ARM_REG_SP))
    def write(cpu,access,address,size,value,data):
        assert (dst<=address and address+size<=dst+N) or (STACK_BASE<=address and address+size<=STACK_BASE+65536) or (walk<=address and address+size<=walk+128),'unexpected memory write'
    u.hook_add(UC_HOOK_CODE,code);u.hook_add(UC_HOOK_MEM_WRITE,write)
    u.emu_start(pc|1,stop+2,count=6000000,timeout=20000000)
    assert done[0] and u.reg_read(UC_ARM_REG_SP)==sp and instructions[0]>0
    actual=bytes(u.mem_read(mem,len(start)))
    assert actual[:32]==start[:32] and actual[-32:]==start[-32:]
    return ctypes.c_int32(u.reg_read(UC_ARM_REG_R0)).value,actual,instructions[0],sp-low[0]
# Two independent full-size packed 4bpp buffers. A dropped frame is modeled
# only at the delivery boundary; the real parser runs on each delivered list.
# Depth shifts are explicit inherited target inputs, not physical eye detection.
frames=[
    ('start','مرحبا G2',590,50),
    ('middle','السَّلَام ١٢٣',590,240),
    ('end','النظام ١',590,445),
]
out=[]
previous=[initial,initial]
executions=0
for index,(name,text,right,baseline) in enumerate(frames):
    op=ar(text,right,baseline,clip=(40,baseline-30,560,45))
    packet=seq(bytes([9,0,1]),op)
    for eye,shift in [('left',3),('right',-4)]:
        n=0 if eye=='left' else 1
        if index==1 and eye=='right':
            out.append({'frame':name,'eye':eye,'delivered':False,'previousFramebufferSha256':sha(previous[n][32:-32])})
            continue
        bounds=(40+shift,baseline-30,600+shift,baseline+15)
        want=expected([(op[10:],bounds)],1,shift)
        rc,fb,_,_=execute(packet,0,previous[n],shift)
        assert rc==0 and fb==previous[n]
        rc,fb,ins,stack_used=execute(packet,1,previous[n],shift)
        assert rc==0 and fb==want
        assert execute(packet,1,fb,shift)[1]==fb
        executions+=3
        previous[n]=fb
        out.append({'frame':name,'eye':eye,'delivered':True,'shift':shift,'instructions':ins,'stackBytes':stack_used,'framebufferSha256':sha(fb[32:-32])})
assert executions==15 and len(out)==6 and sum(x['delivered'] for x in out)==5
assert previous[0]!=previous[1] # expected geometric disparity, not sync failure
# Same subsequent frame/geometry independently produces the same pixels.
op=ar('العربية',590,300);packet=seq(bytes([9,0,1]),op)
l=execute(packet,1,previous[0],0);r=execute(packet,1,previous[1],0)
assert l[0]==r[0]==0 and l[1]==r[1]==expected([(op[2:],(0,0,W,H))],1)
bad=packet[:-1]
assert execute(bad,0,l[1],0)[0]<0 and execute(bad,0,l[1],0)[1]==l[1]
report={'scope':'exact production parser on 640x480 packed independent virtual framebuffers with explicit shifts and modeled frame omission; not panel transfer or BLE synchronization','candidateSha256':sha(bundle),'frames':out,'width':W,'height':H,'bytesPerTarget':N,'repeatedFrameExecutions':executions,'neutralFramebufferSha256':sha(l[1][32:-32]),'resynchronizedByFullFrame':True,'physicalLinkVerified':False,'physicalDisplayVerified':False,'fullBootVerified':False,'flashAuthorized':False}
(root/'full-panel-pair-report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
