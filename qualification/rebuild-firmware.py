#!/usr/bin/env python3
"""Reconstruct the already-pinned upstream image; no flash and no binary artifact."""
import hashlib,json,pathlib,subprocess,sys,tempfile
root=pathlib.Path(__file__).resolve().parents[1]
peer=pathlib.Path(sys.argv[1]).resolve()
outdir=pathlib.Path(sys.argv[2]).resolve()
pin=json.loads((root/'integration-lock.json').read_text())['g2flash']
assert subprocess.check_output(['git','-C',str(peer),'rev-parse','HEAD'],text=True).strip()==pin['revision']
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory(dir=outdir) as td:
    base=pathlib.Path(td)/'stock.bin'
    patched=pathlib.Path(td)/'patched.bin'
    subprocess.run(['curl','--fail','--location','--retry','3','--max-time','120','--max-filesize','20000000','https://cdn.evenreal.co/firmware/1dbdf37b03a1169c384945e94d671371.bin','-o',str(base)],check=True)
    assert digest(base)==pin['baseSha256'],'stock digest mismatch'
    subprocess.run([sys.executable,str(peer/'patches/apply_patches.py'),str(base),str(peer/'patches/cfw_patches.json'),str(patched)],check=True)
    assert digest(patched)==pin['outputSha256'],'patched digest mismatch'
    # Test fail-closed behavior on disposable files, never on a device.
    original=base.read_bytes()
    patch_spec=json.loads((peer/'patches/cfw_patches.json').read_text())
    cases=[]
    def rejects(name, data, spec, expected):
        candidate=pathlib.Path(td)/('negative-'+name+'.bin')
        manifest=pathlib.Path(td)/('negative-'+name+'.json')
        dest=pathlib.Path(td)/('rejected-'+name+'.bin')
        candidate.write_bytes(data)
        manifest.write_text(json.dumps(spec))
        result=subprocess.run([sys.executable,str(peer/'patches/apply_patches.py'),str(candidate),str(manifest),str(dest)],capture_output=True,text=True)
        assert result.returncode != 0 and expected in result.stderr and not dest.exists(),name
        cases.append(name)
    changed=bytearray(original)
    changed[len(changed)//2]^=1
    rejects('corrupted-stock',changed,patch_spec,'base image hash mismatch')
    rejects('truncated-stock',original[:-1],patch_spec,'base image hash mismatch')
    rejects('already-patched',patched.read_bytes(),patch_spec,'base image hash mismatch')
    wrong_output={**patch_spec,'output_sha256':'0'*64}
    rejects('wrong-output-digest',original,wrong_output,'patched image hash mismatch')
    # Even a manifest whose base digest is internally consistent must reject
    # an unexpected byte at a nonempty patch site.
    first=next(op for op in patch_spec['patches'] if op['old'] and len(op['old'])==len(op['new']))
    wrong=bytearray(original)
    wrong[first['offset']] = next(v for v in range(256) if v not in (bytes.fromhex(first['old'])[0],bytes.fromhex(first['new'])[0]))
    rejects('wrong-patch-anchor',wrong,{**patch_spec,'base_sha256':hashlib.sha256(wrong).hexdigest()},'expected ')
    assert digest(base)==pin['baseSha256'],'stock source changed'
    assert digest(patched)==pin['outputSha256'],'reference output changed'
    report={'rejectionCases':cases,'sourcePreserved':True,'scope':'reconstructed upstream Faceclaw/45 OTA bundle, not new Arabic firmware or native boot','baseSha256':digest(base),'outputSha256':digest(patched),'bytes':patched.stat().st_size,'patchRevision':pin['revision'],'flash':False}
    (outdir/'firmware-digest.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))
