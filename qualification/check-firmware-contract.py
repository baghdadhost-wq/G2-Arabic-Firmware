#!/usr/bin/env python3
"""Compare exact pinned patch manifest, without fetching stock bytes or flashing."""
import json, pathlib, subprocess, sys
root=pathlib.Path(__file__).resolve().parents[1]
lock=json.loads((root/'integration-lock.json').read_text())
pin=lock['g2flash']
up=pathlib.Path(sys.argv[1]).resolve()
assert subprocess.check_output(['git','-C',str(up),'rev-parse','HEAD'],text=True).strip()==pin['revision']
raw=(root/'faceclaw/app/g2/firmware/cfw-patches.ts').read_text()
app=json.loads(raw.split('export const CFW_PATCH_SET: FirmwarePatchSet = ',1)[1].strip().removesuffix(';'))
peer=json.loads((up/'patches/cfw_patches.json').read_text())
assert app['base']==peer['base']==pin['stock']
assert app['baseSha256']==peer['base_sha256']==pin['baseSha256']
assert app['outputSha256']==peer['output_sha256']==pin['outputSha256']
assert app['patches']==peer['patches']
assert len(app['patches'])==pin['patchCount']
assert lock['newFirmware']['status']=='not-built' and lock['newFirmware']['flashAuthorized'] is False
print(json.dumps({'scope':'exact patch manifest equality only','patches':len(app['patches']),'baseSha256':app['baseSha256'],'outputSha256':app['outputSha256'],'newFirmware':False,'flash':False},indent=2))
