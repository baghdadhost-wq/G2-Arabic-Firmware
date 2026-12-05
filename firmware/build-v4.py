#!/usr/bin/env python3
"""Build dynamic native Arabic experiment in disposable clone, not for flashing."""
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
for name in ('arabic_shape.c','arabic_shape.h'):
    shutil.copyfile(root/'firmware/shaping'/name,patch/name)
for name in ('arabic_dynamic.c','arabic_dynamic.h','arabic_wire.c','arabic_wire.h'):
    shutil.copyfile(root/'firmware/v3'/name,patch/name)
for name in ('arabic_forms.h','arabic_atlas.h'):
    shutil.copyfile(generated/name,patch/name)
def replace_once(path,old,new):
    text=path.read_text()
    assert text.count(old)==1, f'anchor mismatch: {path.name}'
    path.write_text(text.replace(old,new))
replace_once(patch/'patches_main.c','#include "display_list.c"','#include "arabic_shape.c"\n#include "arabic_dynamic.c"\n#include "arabic_wire.c"\n#include "display_list.c"')
replace_once(patch/'display_list.c','    DRAW_OP_LINE = 10,','    DRAW_OP_LINE = 10,\n    DRAW_OP_ARABIC = 11,')
replace_once(patch/'display_list.c','    case DRAW_OP_LINE:\n        return cfw_draw_op_line(&env, r, target);','    case DRAW_OP_LINE:\n        return cfw_draw_op_line(&env, r, target);\n    case DRAW_OP_ARABIC: {\n        cfw_texture_clip b=cfw_draw_bounds(&target);\n        if(!READ_IN_BOUNDS(r))return -1;\n        return g2_ar_wire(target.pixels,target.width,target.height,target.stride,target.shift_x,b.x0,b.y0,b.x1,b.y1,r.p,READ_REMAINING(r),env.apply);\n    }')
replace_once(patch/'debug.c','    draw_string(disp, w, h, IMAGE_X + 2, IMAGE_Y + 26, line, 15, 0);','    draw_string(disp, w, h, IMAGE_X + 2, IMAGE_Y + 26, line, 15, 0);\n    const uint8_t *ar_status=(const uint8_t *)(num_flags ? "أخطاء" : "النظام ١");\n    uint32_t ar_len=0; while(ar_status[ar_len]) ar_len++;\n    g2_ar_draw(disp,w,h,IMAGE_X+140,IMAGE_Y+63,ar_status,ar_len);')
# Export the original sequence entry with a stable AAPCS ABI (no test-only
# code path). Its real callers remain unchanged except for the symbol name.
p=patch/'display_list.c'
s=p.read_text()
assert s.count('static int cfw_draw_sequence(')==2
s=s.replace('static int cfw_draw_sequence(','__attribute__((noinline)) int g2_ar_display_sequence(')
s=s.replace('cfw_draw_sequence(','g2_ar_display_sequence(')
p.write_text(s)
# cfw_draw_bounds can produce inverted/out-of-panel bounds for a disjoint
# inherited clip. Keep preflight strict for malformed text, but normalize
# empty intersections to a valid empty clip like the existing renderer.
replace_once(p,'        if(!READ_IN_BOUNDS(r))return -1;\n        return g2_ar_wire','        if(!READ_IN_BOUNDS(r))return -1;\n        if(b.x0>=b.x1||b.y0>=b.y1){b.x0=b.x1=b.y0=b.y1=0;}\n        return g2_ar_wire')
replace_once(patch/'settings_ext.c','"Faceclaw/45"','"G2Arabic/4"')
# Preserve both streams from upstream mini-linker; the original wrapper
# prefers stderr warnings and loses the actual stdout relocation error.
replace_once(patch/'patch_compress.py','{r.stderr or r.stdout}','{r.stderr}\\n{r.stdout}')
# Exact same translation unit, same compiler, fail closed on all original
# relocation checks. Never permit an undefined runtime helper.
preflight=subprocess.run([sys.executable,str(patch/'build.py'),str(patch/'patches_main.c'),'--json'],capture_output=True,text=True)
if preflight.returncode:
    print(preflight.stderr,file=sys.stderr)
    print(preflight.stdout,file=sys.stderr)
    raise SystemExit('combined Thumb preflight failed')
built_blob=json.loads(preflight.stdout)
print(json.dumps({'combinedThumbBytes':built_blob['text_len'],'rodataBytes':built_blob['rodata_len'],'nativeFunctions':[{k:f[k] for k in ('name','offset','size')} for f in built_blob['functions'] if f['name'].startswith('g2_ar')]}))
candidate,cs=build('arabic-experiment')
assert candidate!=baseline and sha(candidate)!=lock['outputSha256']
assert b'G2Arabic/4\x00' in candidate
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
assert csize-bsize<=49152,'unexpected growth'
# Confirm exact relocation-resolved code in the final bundle.
blob=bytes.fromhex(built_blob['text'])
start=raw.find(blob)
assert start>=32 and raw.find(blob,start+1)==-1
draw=next(f for f in built_blob['functions'] if f['name']=='g2_ar_draw')
wire=next(f for f in built_blob['functions'] if f['name']=='g2_ar_wire')
seq=next(f for f in built_blob['functions'] if f['name']=='g2_ar_display_sequence')
meta={'blobPayloadOffset':start,'blobBytes':len(blob),'blobSha256':sha(blob),
      'drawOffset':draw['offset'],'drawBytes':draw['size'],'drawSha256':sha(bytes.fromhex(draw['bytes'])),'wireOffset':wire['offset'],'wireBytes':wire['size'],'wireSha256':sha(bytes.fromhex(wire['bytes'])),'sequenceOffset':seq['offset'],'sequenceBytes':seq['size'],'sequenceSha256':sha(bytes.fromhex(seq['bytes']))}
(out/'renderer-entry.json').write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps(meta))
report={'scope':'v4 native Arabic integrated display-list experiment; build not boot or flash','revision':'G2Arabic/4','stockSha256':sha(base),'publishedReferenceSha256':lock['outputSha256'],'sameToolchainBaselineSha256':sha(baseline),'publishedReferenceReproducedByCompiler':sha(baseline)==lock['outputSha256'],'candidateSha256':sha(candidate),'rawPayloadSha256':sha(raw),'bundleBytes':len(candidate),'payloadBytes':csize,'deltaPayloadBytes':csize-bsize,'patchCount':len(cs['patches']),'compiler':subprocess.check_output(['clang','--version'],text=True).splitlines()[0],'atlasSha256':sha((generated/'arabic_atlas.h').read_bytes()),'fullBootVerified':False,'flashAuthorized':False}
(out/'dynamic-report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
