#!/usr/bin/env python3
"""Read-only Thumb BL-normalized signature triage; never approves a relocation."""
import hashlib
import importlib.util
import json
import pathlib
import struct
import subprocess
import sys
from collections import Counter

BASE = 0x438000
MAX_HITS = 256
sha = lambda b: hashlib.sha256(b).hexdigest()

def normalize(code, addr, decoder):
    """Mask only direct BL displacement, preserving opcode and all other bytes."""
    mask = bytearray(b'\xff' * len(code))
    calls = []
    end = addr
    for ins in decoder.disasm(code, addr):
        if ins.address != end:
            return None
        end += ins.size
        if ins.mnemonic == 'bl' and ins.size == 4:
            i = ins.address - addr
            a, b = struct.unpack_from('<HH', code, i)
            if a & 0xf800 != 0xf000 or b & 0xd000 != 0xd000:
                return None
            mask[i:i+4] = struct.pack('<HH', 0xf800, 0xd000)
            calls.append(i)
    if end != addr + len(code) or not calls:
        return None
    return bytes(mask), calls

def locate(code, mask, image, limit=MAX_HITS):
    # Find longest fully fixed run, then check every bit of the masked signature.
    runs = []
    start = None
    for i, m in enumerate(mask + b'\0'):
        if m == 255:
            if start is None:
                start = i
        elif start is not None:
            runs.append((start, i))
            start = None
    if not runs:
        return [], False
    lo, hi = max(runs, key=lambda r: r[1]-r[0])
    if hi-lo < 4 or sum(m.bit_count() for m in mask) < 96:
        return [], False
    needle = code[lo:hi]
    hits = []
    p = 0
    examined = 0
    while True:
        p = image.find(needle, p)
        if p < 0:
            return hits, True
        i = p-lo
        p += 1
        examined += 1
        if examined > 100000:
            return hits, False
        if i < 0 or i & 1 or i+len(code) > len(image):
            continue
        if all((a ^ b) & m == 0 for a,b,m in zip(code,image[i:i+len(code)],mask)):
            hits.append(i)
            if len(hits) > limit:
                return hits[:limit], False

def main():
    from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS
    up, oldpath, newpath, out = map(pathlib.Path, sys.argv[1:5])
    root = pathlib.Path(__file__).resolve().parents[1]
    assert subprocess.check_output(['git','-C',str(up),'rev-parse','HEAD'],text=True).strip() == 'f6fdd42389563af9954c4e5321cdeaa02d9ff286'
    spec = importlib.util.spec_from_file_location('g2flash',up/'g2flash.py')
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    old,new = oldpath.read_bytes(),newpath.read_bytes()
    pin=json.loads((root/'firmware/experiment-4-lock.json').read_text())
    lock=json.loads((root/'qualification/stock-2.4.0.24-lock.json').read_text())
    assert sha(old)==pin['stockSha256'] and sha(new)==lock['sha256']
    def raw(img):
        s=next(x for x in g.validate_firmware(img) if x['fn']==g.REQUIRED_SEGMENT)
        p=img[s['off']+128:s['off']+128+s['ps']]
        assert len(p)==s['ps'] and struct.unpack_from('<I',p,0x14)[0]==BASE
        return p[32:]
    o,n=raw(old),raw(new)
    abi=json.loads((up/'patches/stock_abi_230.json').read_text())
    assert abi['base_sha256']==sha(old)
    # Only dependency guards are eligible for this code-oriented heuristic.
    # Data guards and patch-site instruction boundaries require separate review.
    decoder=Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_MCLASS)
    rows=[]
    for g in abi['guards']:
        addr=int(g['address'],16)
        code=bytes.fromhex(g['bytes'])
        off=addr-BASE
        assert 0<=off<=len(o)-len(code) and o[off:off+len(code)]==code
        row={'oldAddress':hex(addr),'label':g['label'],'approved':False}
        if not g['label'].startswith('stock dependency '):
            row['status']='not-code-classified'
        else:
            norm=normalize(code,addr,decoder)
            if norm is None:
                row['status']='no-complete-bl-signature'
            else:
                mask,calls=norm
                hits,complete=locate(code,mask,n)
                valid=[]
                for i in hits:
                    candidate=n[i:i+len(code)]
                    if normalize(candidate,BASE+i,decoder)==norm:
                        valid.append(hex(BASE+i))
                row.update(maskedCalls=len(calls),candidates=valid,searchComplete=complete,
                    status=('bounded-or-weak' if not complete else 'unique-structural-candidate' if len(valid)==1 else 'ambiguous' if valid else 'unresolved'))
        rows.append(row)
    report={'scope':'BL-displacement-normalized heuristic; no ABI, callee, code/data or relocation approval','stockSha256':sha(new),'oldRawSha256':sha(o),'newRawSha256':sha(n),'counts':dict(Counter(r['status'] for r in rows)),'rows':rows,'approvedRelocations':0,'fullRebaseQualified':False,'physicalFlashAuthorized':False}
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('counts','approvedRelocations','fullRebaseQualified')}))
if __name__=='__main__':
    main()
