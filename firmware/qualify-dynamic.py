#!/usr/bin/env python3
"""Reuse the immutable native startup model. No new hooks or relaxed anchors."""
import hashlib,json,pathlib,sys,tempfile
root=pathlib.Path(__file__).resolve().parents[1]
lab_path=pathlib.Path(sys.argv[1]).resolve()
blackwall=pathlib.Path(sys.argv[2]).resolve()
built=pathlib.Path(sys.argv[3]).resolve()
sys.path.insert(0,str(lab_path))
from emulation import target_firmware as target
from emulation import lab, faceclaw
pin=json.loads((root/'firmware/experiment-1-lock.json').read_text())
report=json.loads((built/'dynamic-report.json').read_text())
for key in ('revision','stockSha256','sameToolchainBaselineSha256','candidateSha256','rawPayloadSha256','bundleBytes','payloadBytes','deltaPayloadBytes','compiler'):
    assert report[key]==pin[key], 'pinned experiment differs: '+key
assert pin['revision']=='G2Arabic/1' and pin['flashAuthorized'] is False
target.checkout(lab_path,'a96b2623bbf089df1bf62e9d88ccfb5259634550')
blackwall=lab.check_upstream(blackwall)
lab.inspect_image()
for name,key in [('compiled-reference','sameToolchainBaselineSha256'),('arabic-experiment','candidateSha256')]:
    data=(built/(name+'.bin')).read_bytes()
    assert hashlib.sha256(data).hexdigest()==pin[key], 'same-job candidate identity mismatch'
assert pin['candidateSha256']!=pin['sameToolchainBaselineSha256']
reference=target.extract_main(built/'published-reference.bin',blackwall,'69da9e2b9ffdfd2d8f29359b7bab58ecd01b686942be067a3539a186af7a6b6d')
control=target.extract_main(built/'compiled-reference.bin',blackwall,pin['sameToolchainBaselineSha256'])
candidate=target.extract_main(built/'arabic-experiment.bin',blackwall,pin['candidateSha256'])
assert target.digest(reference)=='c7b97cdaa82d1a0614cb1e6d5027a63885f6ec14be2675a777f457dea52b0e58'
model=target.components(blackwall)
addresses=target.anchors(target.prefix(model['run.py']),reference)
for name,raw in [('compiler-control',control),('arabic-candidate',candidate)]:
    meta=target.identity(raw)
    bad=target.incompatible(reference,raw,addresses)
    print(json.dumps({'scope':'startup anchor comparison','case':name,'anchors':len(addresses),'matched':len(addresses)-len(bad),'mismatches':[hex(x) for x in bad],'raw':meta}),flush=True)
    assert not bad and meta['reset_vector']==target.identity(reference)['reset_vector'], 'startup anchor mismatch'
with tempfile.TemporaryDirectory(prefix='g2-arabic-native-') as tmp:
    work=lab.external(tmp,blackwall,lab_path)
    results={}
    for name,raw in [('compiler-control',control),('arabic-candidate',candidate)]:
        result=target.execute(work/name,model,raw)
        print(json.dumps({'case':name,**result}),flush=True)
        assert result['passed'], name+' did not pass original activation hold'
        results[name]=result
    (built/'native-dynamic-report.json').write_text(json.dumps({'candidateBundleSha256':pin['candidateSha256'],'results':results,'scope':'main reset to activation hold only, dynamic renderer not exercised','fullBootVerified':False,'flashAuthorized':False},indent=2)+'\n')
