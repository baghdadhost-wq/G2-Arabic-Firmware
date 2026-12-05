#!/usr/bin/env python3
"""Compare actual component data, not synthetic boot behavior."""
import hashlib,json,pathlib,struct,sys,zlib
root=pathlib.Path(sys.argv[1]);stock=pathlib.Path(sys.argv[2]);lock=json.loads((root/'dynamic-report.json').read_text())
assert lock['revision']=='G2Arabic/3' and lock['stockSha256']==json.loads(pathlib.Path(sys.argv[3]).read_text())['stockSha256']
sha=lambda b:hashlib.sha256(b).hexdigest()
def parse(d):
    n=struct.unpack_from('<I',d,8)[0];out={}
    assert 5<=n<=6
    for i in range(n):
        eid,off,size,crc=struct.unpack_from('<IIII',d,0x40+i*16)
        ps=struct.unpack_from('<I',d,off+8)[0];name=d[off+48:off+128].split(b'\0')[0].decode('latin1')
        assert name not in out and size==ps+128 and off+size<=len(d)
        out[name]=(d[off:off+size],d[off+128:off+size])
    return out
s=stock.read_bytes();c=(root/'arabic-experiment.bin').read_bytes()
assert sha(s)==lock['stockSha256'] and sha(c)==lock['candidateSha256']
a,b=parse(s),parse(c);assert set(a)==set(b)
main='ota/s200_firmware_ota.bin'
changed=[n for n in a if a[n][0]!=b[n][0]]
assert changed==[main],changed
old,new=a[main][1],b[main][1]
assert old[32:40]==new[32:40]
assert struct.unpack_from('<I',new,0x14)[0]==0x438000
assert 0x438000+len(new)-32<=0x7f0000
assert zlib.crc32(new[8:])&0xffffffff==struct.unpack_from('<I',new,4)[0]
# Torn-program illustrations: valid vectors can coexist with damaged body.
# Host CRC detection is NOT a statement of original bootloader rejection.
cases=[]
for offset in (40,4096,len(new)//2,len(new)-1):
    broken=bytearray(new);broken[offset]^=1
    assert broken[32:40]==new[32:40]
    assert zlib.crc32(broken[8:])&0xffffffff!=struct.unpack_from('<I',broken,4)[0]
    cases.append({'offset':offset,'vectorsUnchanged':True,'hostCRCRejects':True,'bootloaderOutcome':'unknown'})
report={'scope':'exact component comparison and torn-image host CRC controls, no bootloader execution','unchangedComponents':sorted(set(a)-{main}),'modifiedComponents':changed,'resetVectorsUnchanged':True,'mramHeadroom':0x7f0000-(0x438000+len(new)-32),'tornImageControls':cases,'fullBootVerified':False,'physicalRecoveryVerified':False}
(root/'boot-integrity-report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
