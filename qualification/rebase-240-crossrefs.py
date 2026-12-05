#!/usr/bin/env python3
"""Correlate prior exact/structural reports with stock instruction and RAM witnesses.
Review evidence only: never changes firmware or approves a patch.
"""
import collections, hashlib, importlib.util, json, pathlib, struct, subprocess, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS
from capstone.arm import ARM_OP_IMM, ARM_OP_MEM, ARM_REG_PC, ARM_OP_REG

BASE=0x438000
sha=lambda b:hashlib.sha256(b).hexdigest()
decoder=Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_MCLASS)
decoder.detail=True

def load_word(image, address):
    off=address-BASE
    if off<0 or off+4>len(image): return None
    return struct.unpack_from('<I',image,off)[0]

def literal(image, address):
    off=address-BASE
    if off<0 or off+4>len(image) or address&1: return None
    ins=next(decoder.disasm(image[off:off+4],address,count=1),None)
    if not ins or ins.mnemonic not in ('ldr','ldr.w') or len(ins.operands)!=2: return None
    dst,src=ins.operands
    if dst.type!=ARM_OP_REG or src.type!=ARM_OP_MEM or src.mem.base!=ARM_REG_PC or src.mem.index: return None
    pool=((address+4)&~3)+src.mem.disp
    value=load_word(image,pool)
    if value is None: return None
    return (pool,value,dst.reg,ins.size)

def unique_context(old,new,address,radii=(24,16,12)):
    off=address-BASE
    for r in radii:
        lo=off-r; hi=off+r+4
        if lo<0 or hi>len(old): continue
        needle=old[lo:hi]
        if len(set(needle))<6: continue
        p=new.find(needle)
        if p>=0 and new.find(needle,p+1)<0 and not ((p+r)&1):
            return BASE+p+r,r
    return None

def calls(image,address,length):
    off=address-BASE
    if off<0 or off+length>len(image): return None
    rows={}
    end=address
    for i in decoder.disasm(image[off:off+length],address):
        if i.address!=end: return None
        end+=i.size
        if i.mnemonic=='bl' and len(i.operands)==1 and i.operands[0].type==ARM_OP_IMM:
            rows[i.address-address]=i.operands[0].imm&~1
    return rows if end==address+length else None

def resolve_site(site, guards, old, new):
    addr=int(site['oldAddress'],16)
    size=site['length']
    proposals=collections.defaultdict(set)
    for c in site['context']:
        if c['matchCount']==1:
            proposals[int(c['candidateSiteAddresses'][0],16)].add('exact-context-'+str(c['radius']))
    for g in guards:
        start=g['address']
        if start<=addr and addr+size<=start+g['length'] and g['candidate'] is not None:
            proposals[g['candidate']+addr-start].add('enclosing-guard')
    # Do not treat a short isolated opcode match as sufficient context.
    rows=[]
    for a,why in sorted(proposals.items()):
        o=addr-BASE;n=a-BASE
        if n<0 or n+size>len(new): continue
        rows.append({'address':hex(a),'evidence':sorted(why),'sameSiteBytes':old[o:o+size]==new[n:n+size]})
    return {'oldAddress':hex(addr),'writeSize':site['writeSize'],'candidates':rows,'status':'candidate' if len(rows)==1 else 'conflict' if rows else 'unresolved','approved':False}

def main():
    up,oldpath,newpath,exactpath,structpath,out=map(pathlib.Path,sys.argv[1:7])
    root=pathlib.Path(__file__).resolve().parents[1]
    assert subprocess.check_output(['git','-C',str(up),'rev-parse','HEAD'],text=True).strip()=='f6fdd42389563af9954c4e5321cdeaa02d9ff286'
    spec=importlib.util.spec_from_file_location('g2flash',up/'g2flash.py')
    g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    old,new=oldpath.read_bytes(),newpath.read_bytes()
    pin=json.loads((root/'firmware/experiment-4-lock.json').read_text())
    lock=json.loads((root/'qualification/stock-2.4.0.24-lock.json').read_text())
    assert sha(old)==pin['stockSha256'] and sha(new)==lock['sha256']
    def raw(img):
        s=next(x for x in g.validate_firmware(img) if x['fn']==g.REQUIRED_SEGMENT)
        p=img[s['off']+128:s['off']+128+s['ps']]
        assert len(p)==s['ps'] and struct.unpack_from('<I',p,0x14)[0]==BASE
        return p[32:]
    o,n=raw(old),raw(new)
    exact=json.loads(exactpath.read_text()); st=json.loads(structpath.read_text())
    assert exact['oldStockSha256']==sha(old) and exact['newStockSha256']==sha(new)
    assert exact['oldMainRawSha256']==st['oldRawSha256']==sha(o)
    assert exact['newMainRawSha256']==st['newRawSha256']==sha(n)
    assert st['stockSha256']==sha(new) and exact['approvedRelocations']==st['approvedRelocations']==0
    abi=json.loads((up/'patches/stock_abi_230.json').read_text())
    assert abi['base_sha256']==sha(old)
    assert len(exact['guards'])==len(st['rows'])==len(abi['guards'])==176
    assert len(exact['patchSites'])==len(abi['patch_sites'])==43 and len(abi['dependencies'])==120
    guards=[]
    for a,b,c in zip(abi['guards'],exact['guards'],st['rows']):
        assert a['address']==b['oldAddress'] or int(a['address'],16)==int(b['oldAddress'],16)
        assert int(a['address'],16)==int(c['oldAddress'],16) and a['label']==b['label']==c['label']
        addr=int(a['address'],16); code=bytes.fromhex(a['bytes']); assert o[addr-BASE:addr-BASE+len(code)]==code
        hits=set()
        if b['exactMatchCount']==1: hits.add(int(b['candidateAddresses'][0],16))
        if c['status']=='unique-structural-candidate' and c['searchComplete']: hits.add(int(c['candidates'][0],16))
        guards.append({'address':addr,'label':a['label'],'length':len(code),'candidate':next(iter(hits)) if len(hits)==1 else None,'status':'candidate' if len(hits)==1 else 'conflict' if hits else 'unresolved','approved':False})
    address_map=collections.defaultdict(set)
    for x in guards:
        if x['candidate'] is not None: address_map[x['address']].add(x['candidate'])
    edges=[]
    for x in guards:
        if x['candidate'] is None or not x['label'].startswith('stock dependency '): continue
        oc=calls(o,x['address'],x['length']); nc=calls(n,x['candidate'],x['length'])
        if oc is None or nc is None or oc.keys()!=nc.keys(): continue
        for offset,target in oc.items():
            known=address_map.get(target,set())
            edges.append({'caller':hex(x['address']),'offset':offset,'oldTarget':hex(target),'newTarget':hex(nc[offset]),'status':'corroborated' if known=={nc[offset]} else 'conflict' if known else 'unmapped-callee','approved':False})
    sites=[resolve_site(s,guards,o,n) for s in exact['patchSites']]
    deps=[]
    for d in abi['dependencies']:
        addr=int(d['new'],16)
        row={'oldReference':d['new'],'uses':d.get('uses',[]),'approved':False}
        if addr<0x20000000:
            hits=address_map.get(addr&~1,set())
            row.update(kind='code-or-data',candidates=[hex(x|(addr&1)) for x in sorted(hits)],status='candidate' if len(hits)==1 else 'conflict' if hits else 'unresolved')
        else:
            witnesses=[]
            for e in d.get('evidence',[]) if isinstance(d.get('evidence'),list) else []:
                if not isinstance(e,dict) or 'new_load' not in e: continue
                a=e['new_load']; prev=literal(o,a)
                if prev is None or prev[0]!=e.get('new_pool') or prev[1]!=addr: continue
                hit=unique_context(o,n,a)
                if not hit: continue
                loc,r=hit; cur=literal(n,loc)
                if not cur or prev[2:]!=cur[2:] or not 0x20000000<=cur[1]<0x60000000: continue
                witnesses.append({'oldLoad':hex(a),'newLoad':hex(loc),'oldPool':hex(prev[0]),'newPool':hex(cur[0]),'value':hex(cur[1]),'radius':r})
            vals={w['value'] for w in witnesses}
            independent=len({w['newPool'] for w in witnesses})
            row.update(kind='ram-or-mmio',witnesses=witnesses,candidates=sorted(vals),independentPools=independent,status='corroborated-candidate' if len(vals)==1 and independent>=2 else 'single-pool-candidate' if len(vals)==1 else 'conflict' if vals else 'unresolved')
        deps.append(row)
    assembly=[]
    for name,targets in abi['assembly_targets'].items():
        for role,value in targets.items():
            addr=int(value,16)
            hits=set(address_map.get(addr&~1,set()))
            for x in guards:
                if x['candidate'] is not None and x['address']<=addr&~1<x['address']+x['length']:
                    hits.add(x['candidate']+(addr&~1)-x['address'])
            assembly.append({'name':name,'role':role,'oldAddress':value,'candidates':[hex(x|(addr&1)) for x in sorted(hits)],'approved':False})
    report={'scope':'cross-reference review only; no stock hook or modified OTA','stockSha256':sha(new),'guards':guards,'patchSites':sites,'dependencies':deps,'callEdges':edges,'assemblyTargets':assembly,'ramLayoutReviewRequired':True,'approvedRelocations':0,'fullRebaseQualified':False,'physicalFlashAuthorized':False}
    for key in ('guards','patchSites','dependencies','callEdges'):
        report[key+'Counts']=dict(collections.Counter(r['status'] for r in report[key]))
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k.endswith('Counts') or k in ('approvedRelocations','fullRebaseQualified')}))
if __name__=='__main__':main()
