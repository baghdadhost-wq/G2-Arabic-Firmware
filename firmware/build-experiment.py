#!/usr/bin/env python3
"""Build first native Arabic experiment in disposable clone, not for flashing."""
import hashlib,json,pathlib,shutil,struct,subprocess,sys
root=pathlib.Path(__file__).resolve().parents[1]
peer=pathlib.Path(sys.argv[1]).resolve()
stock=pathlib.Path(sys.argv[2]).resolve()
out=pathlib.Path(sys.argv[3]).resolve()
generated=pathlib.Path(sys.argv[4]).resolve()
lock=json.loads((root/'integration-lock.json').read_text())['g2flash']
def sha(b):return hashlib.sha256(b).hexdigest()
assert subprocess.check_output(['git','-C',str(peer),'rev-parse','HEAD'],text=True).strip()==lock['revision']
assert not subprocess.check_output(['git','-C',str(peer),'status','--porcelain'],text=True).strip()
base=stock.read_bytes()
assert sha(base)==lock['baseSha256']
# Build source baseline first, using the exact same toolchain.
def build(name):
    manifest=out/(name+'.json')
    subprocess.run([sys.executable,str(peer/'patches/gen_patches.py'),str(stock),str(manifest)],check=True)
    binary=out/(name+'.bin')
    subprocess.run([sys.executable,str(peer/'patches/apply_patches.py'),str(stock),str(manifest),str(binary)],check=True)
    spec=json.loads(manifest.read_text())
    data=binary.read_bytes()
    assert spec['base_sha256']==lock['baseSha256'] and sha(data)==spec['output_sha256']
    return data,spec
baseline,bs=build('compiled-reference')
patch=peer/'patches'
shutil.copyfile(root/'firmware/arabic_label.c',patch/'arabic_label.c')
shutil.copyfile(generated,patch/'arabic_label_bitmap.h')
def replace_once(path,old,new):
    text=path.read_text()
    assert text.count(old)==1, f'anchor mismatch: {path.name}'
    path.write_text(text.replace(old,new))
replace_once(patch/'patches_main.c','#include "debug.c"','#include "arabic_label.c"\n#include "debug.c"')
replace_once(patch/'debug.c','    draw_string(disp, w, h, IMAGE_X + 2, IMAGE_Y + 26, line, 15, 0);','    draw_string(disp, w, h, IMAGE_X + 2, IMAGE_Y + 26, line, 15, 0);\n    arabic_label_draw(disp, w, h, IMAGE_X + 2, IMAGE_Y + 40);')
replace_once(patch/'settings_ext.c','"Faceclaw/45"','"G2Arabic/0"')
candidate,cs=build('arabic-experiment')
assert candidate!=baseline and sha(candidate)!=lock['outputSha256']
assert b'G2Arabic/0\x00' in candidate
# Verify original stock has not been touched and main component stays bounded.
assert sha(stock.read_bytes())==lock['baseSha256']
def main(data):
    count=struct.unpack_from('<I',data,8)[0]
    for i in range(count):
        _,off,size,_=struct.unpack_from('<IIII',data,0x40+i*16)
        if data[off+48:off+128].split(b'\0')[0].endswith(b's200_firmware_ota.bin'):
            ps=struct.unpack_from('<I',data,off+8)[0]
            assert ps+128==size and off+size==len(data)
            assert 0x438000+ps-0x20<=0x7f0000
            return ps,data[off+128:off+128+ps]
    raise AssertionError('main app not found')
bsize,_=main(baseline)
csize,raw=main(candidate)
assert csize-bsize<=8192,'unexpected growth'
report={'scope':'experimental diagnostic label only; build not boot or flash','revision':'G2Arabic/0','stockSha256':sha(base),'publishedReferenceSha256':lock['outputSha256'],'sameToolchainBaselineSha256':sha(baseline),'publishedReferenceReproducedByCompiler':sha(baseline)==lock['outputSha256'],'candidateSha256':sha(candidate),'rawPayloadSha256':sha(raw),'bundleBytes':len(candidate),'payloadBytes':csize,'deltaPayloadBytes':csize-bsize,'patchCount':len(cs['patches']),'compiler':subprocess.check_output(['clang','--version'],text=True).splitlines()[0],'fullBootVerified':False,'flashAuthorized':False}
(out/'experiment-report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
