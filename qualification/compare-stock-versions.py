#!/usr/bin/env python3
"""Compare immutable official OTA images read-only. No patch application to /2.4, no transport."""
import hashlib, importlib.util, json, pathlib, struct, subprocess, sys, tempfile, zlib
root=pathlib.Path(__file__).resolve().parents[1]
up,oldpath,newpath,out=map(pathlib.Path,sys.argv[1:5])
sha=lambda b:hashlib.sha256(b).hexdigest()
pin=json.loads((root/'firmware/experiment-4-lock.json').read_text())
lock=json.loads((root/'qualification/stock-2.4.0.24-lock.json').read_text())
assert subprocess.check_output(['git','-C',str(up),'rev-parse','HEAD'],text=True).strip()=='f6fdd42389563af9954c4e5321cdeaa02d9ff286'
spec=importlib.util.spec_from_file_location('g2flash',up/'g2flash.py')
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
old=oldpath.read_bytes();new=newpath.read_bytes()
assert sha(old)==pin['stockSha256']
assert len(new)==lock['bytes'] and sha(new)==lock['sha256']
def analyze(image):
    segs=g.validate_firmware(image)
    assert len(segs)==6 and len({s['fn'] for s in segs})==6
    assert all(s['size']==s['ps']+128 and s['off']>=0x40+len(segs)*16 and s['off']+s['size']<=len(image) for s in segs)
    ranges=sorted((s['off'],s['off']+s['size']) for s in segs)
    assert all(a[1]<=b[0] for a,b in zip(ranges,ranges[1:]))
    result={}
    for s in segs:
        p=image[s['off']+128:s['off']+s['size']]
        item={'entryId':s['eid'],'typeId':struct.unpack_from('<I',s['sub'],0x24)[0],'offset':s['off'],'bytes':len(p),'crc32c':f"{s['crc']:08x}",'sha256':sha(p)}
        if s['fn']==g.REQUIRED_SEGMENT:
            assert len(p)>=40
            sp,reset=struct.unpack_from('<II',p,32)
            load=struct.unpack_from('<I',p,0x14)[0]
            crc=struct.unpack_from('<I',p,4)[0]
            assert crc==zlib.crc32(p[8:])&0xffffffff
            assert load==0x438000 and reset&1 and load<=reset-1<load+len(p)-32
            item.update(initialSP=sp,resetVector=reset,loadAddress=load,rawSha256=sha(p[32:]),rawBytes=len(p)-32,internalCRC32=f"{crc:08x}",conservativeMramHeadroom=0x7f0000-(load+len(p)-32))
        result[s['fn']]=item
    return result
a,b=analyze(old),analyze(new)
assert set(a)==set(b)==set(lock['components'])
for name,d in b.items():
    q=lock['components'][name]
    for k in ('typeId','bytes','crc32c','sha256'):assert d[k]==q[k],(name,k,d[k],q[k])
diff=[{'name':n,'identicalPayload':a[n]['sha256']==b[n]['sha256'],'old':a[n],'new':b[n]} for n in sorted(a)]
patch=json.loads((up/'patches/cfw_patches.json').read_text())
assert patch['base_sha256']==sha(old) and len(patch['patches'])==50
# This is only a read-only old-offset comparison, not a relocation or a rebase.
sites=[]
for i,p in enumerate(patch['patches']):
    expected=bytes.fromhex(p['old']);off=p['offset']
    if not expected:
        sites.append({'index':i,'offset':off,'kind':'append','oldEndMatchesNewEnd':off==len(new)})
    else:
        sites.append({'index':i,'offset':off,'kind':'expected-bytes','matchesOldBase':old[off:off+len(expected)]==expected,'matchesNewBase':new[off:off+len(expected)]==expected})
# Verify the actual unmodified upstream patch CLI refuses the new image before writing.
with tempfile.TemporaryDirectory() as tmp:
    dest=pathlib.Path(tmp)/'must-not-exist.bin'
    proc=subprocess.run([sys.executable,str(up/'patches/apply_patches.py'),str(newpath),str(up/'patches/cfw_patches.json'),str(dest)],capture_output=True,text=True)
    assert proc.returncode!=0 and 'base image hash mismatch' in proc.stderr and not dest.exists()
report={'scope':'actual exact stock bytes and old patch-address comparison only; no firmware modification or execution','referenceStockSha256':sha(old),'newStockSha256':sha(new),'components':diff,'changedComponentCount':sum(not d['identicalPayload'] for d in diff),'patchSites':sites,'patchExpectedBytesMismatchCount':sum(s['kind']=='expected-bytes' and not s['matchesNewBase'] for s in sites),'upstreamPatchRefusedBeforeOutput':True,'rebaseQualified':False,'physicalRecoveryVerified':False,'fullBootVerified':False,'liveTransportEnabled':False,'flashAuthorized':False}
out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
