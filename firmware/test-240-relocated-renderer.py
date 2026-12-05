#!/usr/bin/env python3
"""Execute exact relocated code from the rebuilt bundle in an isolated Thumb
CPU harness; compare all framebuffer bytes with the identical C host renderer.
Not a G2 board model, boot test or hardware proof.
"""
import ctypes,hashlib,json,pathlib,struct,sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_PROT_READ, UC_PROT_EXEC, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR
# Compile independent, self-contained renderer using unchanged C sources.
# Map the exact new stock main read-only, append a private CPU-test blob in
# memory only. Never create a modified OTA bundle or execute stock boot.
import importlib.util, subprocess
up,stock,generated,out=map(pathlib.Path,sys.argv[1:5])
root=pathlib.Path(__file__).resolve().parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
pin=json.loads((root/'qualification/stock-2.4.0.24-lock.json').read_text())
assert subprocess.check_output(['git','-C',str(up),'rev-parse','HEAD'],text=True).strip()=='f6fdd42389563af9954c4e5321cdeaa02d9ff286'
spec=importlib.util.spec_from_file_location('g2flash',up/'g2flash.py')
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
image=stock.read_bytes();assert len(image)==pin['bytes'] and sha(image)==pin['sha256']
s=next(s for s in g.validate_firmware(image) if s['fn']==g.REQUIRED_SEGMENT)
payload=image[s['off']+128:s['off']+128+s['ps']]
assert sha(payload)==pin['components'][g.REQUIRED_SEGMENT]['sha256']
original=payload[32:];base=0x438000
# Disposable source directory; no stock address constants in Arabic sources.
import shutil
for directory,names in [(root/'firmware/shaping',('arabic_shape.c','arabic_shape.h')),(root/'firmware/v3',('arabic_dynamic.c','arabic_dynamic.h','arabic_wire.c','arabic_wire.h')),(up/'patches',('memory.c','memory.h'))]:
    for name in names:shutil.copyfile(directory/name,generated/name)
unit=generated/'arabic_240_fixture.c'
unit.write_text('#include "memory.c"\n#include "arabic_shape.c"\n#include "arabic_dynamic.c"\n#include "arabic_wire.c"\n')
b=json.loads(subprocess.check_output([sys.executable,str(up/'patches/build.py'),str(unit),'--json'],text=True))
blob=bytes.fromhex(b['text']);assert len(blob)==b['text_len']
draw=next(x for x in b['functions'] if x['name']=='g2_ar_wire')
assert bytes.fromhex(draw['bytes'])==blob[draw['offset']:draw['offset']+draw['size']]
placement=(len(original)+3)&~3
raw=original+bytes(placement-len(original))+blob
assert raw[:len(original)]==original and base+len(raw)<=0x7f0000
code_start=base+placement;pc=code_start+draw['offset']
size=(len(raw)+4095)&~4095
host=ctypes.CDLL(str(generated/'libarabic.so'))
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
        assert code_start<=address<code_start+len(blob),'unexpected call to stock or outside renderer'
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
report={'scope':'unchanged self-contained Arabic renderer linked and executed at aligned 2.4 stock main tail in CPU fixture only; no display hook, stock boot or OTA candidate','stockSha256':sha(image),'stockRawSha256':sha(original),'rendererBlobSha256':sha(blob),'rendererBytes':len(blob),'simulatedLoadAddress':hex(code_start),'remainingMramHeadroom':0x7f0000-(base+len(raw)),'cases':result,'fullRebaseQualified':False,'fullBootVerified':False,'physicalFlashAuthorized':False}
(out/'renderer-240-fixture-report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
