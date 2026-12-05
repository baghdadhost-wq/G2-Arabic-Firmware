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
    report={'scope':'reconstructed upstream Faceclaw/45 OTA bundle, not new Arabic firmware or native boot','baseSha256':digest(base),'outputSha256':digest(patched),'bytes':patched.stat().st_size,'patchRevision':pin['revision'],'flash':False}
    (outdir/'firmware-digest.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))
