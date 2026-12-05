#!/usr/bin/env python3
"""Read-only evidence for a future 2.4.0.24 port. Exact byte matches are NOT ABI approval."""
import collections,hashlib,importlib.util,json,pathlib,struct,subprocess,sys
root=pathlib.Path(__file__).resolve().parents[1]
up,oldpath,newpath,out=map(pathlib.Path,sys.argv[1:5])
sha=lambda b:hashlib.sha256(b).hexdigest()
pin=json.loads((root/'firmware/experiment-4-lock.json').read_text())
lock=json.loads((root/'qualification/stock-2.4.0.24-lock.json').read_text())
assert subprocess.check_output(['git','-C',str(up),'rev-parse','HEAD'],text=True).strip()=='f6fdd42389563af9954c4e5321cdeaa02d9ff286'
spec=importlib.util.spec_from_file_location('g2flash',up/'g2flash.py')
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
old=oldpath.read_bytes();new=newpath.read_bytes()
assert sha(old)==pin['stockSha256'] and sha(new)==lock['sha256']
def main_raw(img):
    s=next(x for x in g.validate_firmware(img) if x['fn']==g.REQUIRED_SEGMENT)
    p=img[s['off']+128:s['off']+128+s['ps']]
    assert len(p)==s['ps'] and struct.unpack_from('<I',p,0x14)[0]==0x438000
    return p[32:],s['off']+160
o,old_file=main_raw(old);n,new_file=main_raw(new)
base=0x438000
abi=json.loads((up/'patches/stock_abi_230.json').read_text())
assert abi['base_sha256']==sha(old) and int(abi['file_delta'],16)==base-old_file
assert len(abi['guards'])==176 and len(abi['patch_sites'])==43 and len(abi['dependencies'])==120
def locations(needle):
    # Count all matches (including unaligned data) and preserve a bounded sample.
    hits=[];count=0;start=0
    while True:
        i=n.find(needle,start)
        if i<0:break
        count+=1
        if len(hits)<16:hits.append(base+i)
        start=i+1
    return count,hits
def locate(addr,needle):
    i=addr-base
    assert 0<=i<=len(o)-len(needle) and o[i:i+len(needle)]==needle
    count,hits=locations(needle)
    return {'oldAddress':hex(addr),'length':len(needle),'signatureSha256':sha(needle),'sameAddressBytesMatch':n[i:i+len(needle)]==needle,'exactMatchCount':count,'candidateAddresses':[hex(x) for x in hits],'status':'unique-byte-candidate' if count==1 else 'ambiguous' if count else 'unresolved','approved':False}
guards=[]
for item in abi['guards']:
    addr=int(item['address'],16);needle=bytes.fromhex(item['bytes'])
    guards.append({'label':item['label'],**locate(addr,needle)})
sites=[]
for item in abi['patch_sites']:
    addr=int(item['address'],16);needle=bytes.fromhex(item['old']);i=addr-base
    exact=locate(addr,needle)
    # Longer unchanged windows can disambiguate a short patch opcode; no guessed delta.
    context=[]
    for radius in (8,16,32):
        lo=max(0,i-radius);hi=min(len(o),i+len(needle)+radius)
        count,hits=locations(o[lo:hi])
        context.append({'radius':radius,'matchCount':count,'candidateSiteAddresses':[hex(x+i-lo) for x in hits]})
    sites.append({**exact,'writeSize':item['write_size'],'context':context,'controlFlowReviewed':False})
deps=[]
for d in abi['dependencies']:
    addr=int(d['new'],16)
    relevant=[x for x in guards if int(x['oldAddress'],16)==(addr&~1)]
    deps.append({'oldReference':d['new'],'uses':d.get('uses',[]),'kind':'ram-or-mmio' if addr>=0x20000000 else 'stock-code-or-data','guardMatches':relevant,'approved':False,'reason':'derive from new literal loads and lifetime' if addr>=0x20000000 else 'manual control-flow, calling convention and callee review required'})
report={'scope':'byte signature inventory only; no automatic relocation or writes','oldStockSha256':sha(old),'newStockSha256':sha(new),'oldMainRawSha256':sha(o),'newMainRawSha256':sha(n),'oldFileDelta':hex(base-old_file),'newFileDelta':hex(base-new_file),'guards':guards,'guardCounts':dict(collections.Counter(x['status'] for x in guards)),'patchSites':sites,'patchSiteCounts':dict(collections.Counter(x['status'] for x in sites)),'dependencies':deps,'ramDependencyCount':sum(d['kind']=='ram-or-mmio' for d in deps),'assemblyTargets':abi['assembly_targets'],'ramLayoutReviewFromOldBase':abi['ram_layout_review'],'approvedRelocations':0,'fullRebaseQualified':False,'physicalFlashAuthorized':False}
out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ('guardCounts','patchSiteCounts','ramDependencyCount','approvedRelocations','oldFileDelta','newFileDelta','fullRebaseQualified')},indent=2))
