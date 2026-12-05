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
assert pin['stockSha256']==json.loads(pathlib.Path(sys.argv[2]).read_text())['stockSha256']
bundle=(root/'arabic-experiment.bin').read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(bundle)==pin['candidateSha256']==report['candidateSha256']
assert len(bundle)==pin['bundleBytes']
payload=bundle[-pin['payloadBytes']:]
assert sha(payload)==pin['rawPayloadSha256']
blob=payload[entry['blobPayloadOffset']:entry['blobPayloadOffset']+entry['blobBytes']]
assert sha(blob)==entry['blobSha256']
draw=entry['wireOffset']
assert sha(blob[draw:draw+entry['wireBytes']])==entry['wireSha256']
raw=payload[32:]
base=0x438000
size=(len(raw)+4095)&~4095
pc=base+entry['blobPayloadOffset']-32+draw
assert pc%2==0 and base<=pc<base+len(raw)
host=ctypes.CDLL(sys.argv[3])
host.g2_ar_wire.argtypes=[ctypes.POINTER(ctypes.c_uint8),ctypes.c_uint32,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint32,ctypes.c_int]
host.g2_ar_wire.restype=ctypes.c_int
def packet(s,right=120,baseline=40):
    msg=s.encode();return struct.pack('<hhB',right,baseline,len(msg))+msg
cases=[('left','السَّلَام G2 ١٢.٥',0,21,15,110,50,1,False),
       ('right','السَّلَام G2 ١٢.٥',0,21,15,110,50,1,False),
       ('preflight','السَّلَام G2 ١٢.٥',0,21,15,110,50,0,False),
       ('depth','بَّ',-3,0,0,127,80,1,False),
       ('bad-length','بَّ',0,0,0,127,80,1,True),
       ('unsupported','بَُ',0,0,0,127,80,1,False),
       ('empty-clip','مرحبا',0,20,20,20,20,1,False)]
result=[]
for name,s,shift,x0,y0,x1,y1,apply,truncated in cases:
    w,h=127,80;stride=(w+1)//2;n=stride*h;msg=packet(s)
    if truncated:msg=msg[:-1]
    mem=0x20000000;dst=mem+32;inp=0x21000000;stack=0x22000000;stop=0x23000000
    initial=bytes([0xa5])*32+bytes([0x22])*n+bytes([0xa5])*32
    expected=(ctypes.c_uint8*len(initial)).from_buffer_copy(initial)
    ret=host.g2_ar_wire(ctypes.cast(ctypes.byref(expected,32),ctypes.POINTER(ctypes.c_uint8)),w,h,stride,shift,x0,y0,x1,y1,msg,len(msg),apply)
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
    u.mem_map(base,size);u.mem_write(base,raw);u.mem_protect(base,size,UC_PROT_READ|UC_PROT_EXEC)
    u.mem_map(mem,(len(initial)+4095)&~4095);u.mem_write(mem,initial)
    u.mem_map(inp,4096);u.mem_write(inp,msg)
    u.mem_map(stack,65536);u.mem_map(stop,4096);u.mem_write(stop,b'\x00\xbe')
    sp=stack+65536-64
    u.mem_write(sp,struct.pack('<i4iIII',shift,x0,y0,x1,y1,inp,len(msg),apply))
    for reg,val in [(UC_ARM_REG_R0,dst),(UC_ARM_REG_R1,w),(UC_ARM_REG_R2,h),(UC_ARM_REG_R3,stride),(UC_ARM_REG_SP,sp),(UC_ARM_REG_LR,stop|1)]:u.reg_write(reg,val)
    done=[False];instructions=[0]
    def hook(cpu,address,size,data):
        if address==stop:done[0]=True;cpu.emu_stop();return
        assert base<=address<base+len(raw)
        instructions[0]+=1
    u.hook_add(UC_HOOK_CODE,hook)
    u.emu_start(pc|1,stop+2,count=2000000,timeout=10000000)
    assert done[0] and instructions[0]>0 and u.reg_read(UC_ARM_REG_SP)==sp
    got=ctypes.c_int32(u.reg_read(UC_ARM_REG_R0)).value
    actual=bytes(u.mem_read(mem,len(initial)))
    assert got==ret and actual==bytes(expected),name
    assert actual[:32]==initial[:32] and actual[-32:]==initial[-32:]
    if name in ('preflight','bad-length','unsupported','empty-clip'):assert actual==initial,name
    else:assert actual!=initial,name
    result.append({'case':name,'return':got,'instructions':instructions[0],'framebufferSha256':sha(actual[32:-32])})
assert result[0]['framebufferSha256']==result[1]['framebufferSha256']
report={'scope':'exact firmware wire-handler execution on two independent virtual buffers, not physical dual-lens link or display-task execution','candidateSha256':sha(bundle),'cases':result,'physicalDisplayVerified':False,'physicalLinkVerified':False}
(root/'wire-render-report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
