#!/usr/bin/env python3
"""Read-only validation of pinned GitHub run identities and exact artifact bytes.
No device connection, publishing or flashing. A passed audit is NOT production approval.
"""
import argparse, hashlib, io, json, os, pathlib, subprocess, urllib.request, zipfile
import xml.etree.ElementTree as ET

ROOT=pathlib.Path(__file__).resolve().parents[1]
REPO='baghdadhost-wq/G2-Arabic-Firmware'
def require(cond,msg):
    if not cond: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def read_json(p):return json.loads(p.read_text())
def validate_policy(m,p):
    require(m['schema']=='g2-arabic-offline-rc/1','schema')
    require(m['firmwareSha256']==p['candidateSha256'] and m['stockSha256']==p['stockSha256'],'firmware identity')
    require(m['firmwareSourceCommit']==p['sourceCommit'],'source identity')
    require(m['stockVersion']=='2.3.0.24','stock version')
    for k in ('physicalFlashAuthorized','productionReleaseAuthorized','liveTransportEnabled'):
        require(m[k] is False,k)
    require(p['flashAuthorized'] is False and p['fullBootVerified'] is False,'firmware lock flags')
    required={'fullBoot','realDisplay','realLink','physicalRecovery','stockCompatibility','localization','liveAppTransport','androidNativeExecution','deviceAppInstall','authorization'}
    require(required==set(m['blocked']) and all(isinstance(v,str) and v.strip() for v in m['blocked'].values()),'blockers missing')
    ids={r['id'] for r in m['runs']}
    require(len(ids)==len(m['runs'])==8,'run coverage')
    require(len({a['id'] for a in m['artifacts']})==len(m['artifacts'])==10,'artifact coverage')
    require({a['kind'] for a in m['artifacts']}=={'apk','ipa','ios-tests','preview','startup','ota','build','wire','thumb','sequence'},'artifact kinds')
    require(all(a['run'] in ids for a in m['artifacts']),'unbound artifact')
def fetch(path,limit):
    req=urllib.request.Request('https://api.github.com/repos/'+REPO+path,headers={'Accept':'application/vnd.github+json','User-Agent':'G2-offline-rc-audit','X-GitHub-Api-Version':'2022-11-28'})
    # Do not forward the token on signed blob-store redirects.
    req.add_unredirected_header('Authorization','Bearer '+os.environ['GH_TOKEN'])
    with urllib.request.urlopen(req,timeout=120) as r:
        b=r.read(limit+1)
    require(len(b)<=limit,'response too large')
    return b
def api(path):return json.loads(fetch(path,4*1024*1024))
def check_source(m):
    # A final audit may add documents/tests but cannot silently qualify edited
    # companion/firmware source under old evidence.
    changed=subprocess.check_output(['git','diff','--name-only',m['sourceCommit'],'HEAD'],cwd=ROOT,text=True).splitlines()
    allowed={'README.md','HANDOFF.md','firmware/acceptance-state.json','firmware/offline-rc.json','firmware/BATCH_FIVE.md','qualification/audit-offline-rc.py','qualification/test-offline-rc.py','.github/workflows/batch-five-audit.yml','qualification/v4-thumb-log-evidence.json','qualification/test-stock-admission.py','qualification/stock-admission.py','firmware/test-full-panel-pair.py','.github/workflows/final-boundary-tests.yml','firmware/FINAL_BOUNDARIES.md','qualification/compare-stock-versions.py','qualification/stock-2.4.0.24-lock.json','.github/workflows/stock-compatibility-audit.yml','qualification/rebase-240-inventory.py','firmware/test-240-relocated-renderer.py','firmware/REBASE_240.md'}
    require(set(changed)<=allowed,'candidate source changed: '+str(set(changed)-allowed))
def json_member(z,name):
    matches=[n for n in z.namelist() if pathlib.PurePosixPath(n).name==name]
    require(len(matches)==1,'missing or duplicate '+name)
    require(z.getinfo(matches[0]).file_size<1024*1024,'oversized report')
    return json.loads(z.read(matches[0]))
def check_thumb(rows,a,p):
    # The old report was a bare array; its exact enclosing log included the
    # candidate hash and scope. Cross-check all values against that pinned log,
    # and bind the artifact to the successful run, as checked by main().
    log=read_json(ROOT/'qualification/v4-thumb-log-evidence.json')
    require(log['run']==a['run'] and log['artifact']==a['id'] and log['job']==145789576835,'thumb provenance')
    require(log['candidateSha256']==p['candidateSha256'] and log['flashAuthorized'] is False,'thumb log identity')
    require(isinstance(rows,list) and len(rows)==11 and rows==log['cases'],'thumb cases differ from original job log')
    require(all(x['exactHostMatch'] is True and x['instructions']>0 for x in rows),'thumb result')
def check_archive(a,data,m,p):
    require(sha(data)==a['zipSha256'],'artifact zip digest')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        require(len(z.namelist())==len(set(z.namelist())),'duplicate archive path')
        require(all(not pathlib.PurePosixPath(n).is_absolute() and '..' not in pathlib.PurePosixPath(n).parts for n in z.namelist()),'unsafe archive paths')
        kind=a['kind']
        if kind in ('apk','ipa'):
            names=[n for n in z.namelist() if pathlib.PurePosixPath(n).name==a['member']]
            require(len(names)==1,'app package missing')
            require(z.getinfo(names[0]).file_size<150*1024*1024,'app package size')
            b=z.read(names[0]);require(sha(b)==a['memberSha256'],'package SHA256')
            with zipfile.ZipFile(io.BytesIO(b)) as app:
                ns=app.namelist()
                require(any(n.endswith('/Amiri-Regular.ttf') for n in ns) and any(n.endswith('/OFL-Amiri.txt') for n in ns),'Arabic font/license missing')
                require(('AndroidManifest.xml' in ns) if kind=='apk' else any(n.startswith('Payload/') and n.endswith('.app/Info.plist') for n in ns),'package structure')
            return {'packageSha256':sha(b),'bytes':len(b),'kind':kind}
        if kind=='ios-tests':
            cases=failed=skipped=0
            for n in z.namelist():
                if pathlib.PurePosixPath(n).name.startswith('TEST-') and n.endswith('.xml'):
                    require(z.getinfo(n).file_size<8*1024*1024,'XML size')
                    t=ET.fromstring(z.read(n))
                    for c in t.iter('testcase'):
                        cases+=1;failed+=int(c.find('failure') is not None or c.find('error') is not None);skipped+=int(c.find('skipped') is not None)
            require(cases>0 and failed==0 and cases>skipped,'native test results')
            return {'cases':cases,'failed':failed,'skipped':skipped}
        if kind=='build':
            d=json_member(z,'dynamic-report.json')
            for k in ('revision','candidateSha256','stockSha256','rawPayloadSha256','bundleBytes','payloadBytes'):
                require(d[k]==p[k],'build identity '+k)
            require(d['flashAuthorized'] is False and d['fullBootVerified'] is False,'build scope')
        elif kind=='startup':
            d=json_member(z,'native-dynamic-report.json')
            require(d['candidateBundleSha256']==p['candidateSha256'] and d['fullBootVerified'] is False,'startup identity/scope')
            r=d['results']['arabic-candidate'];require(r['passed'] and r['held'] and r['loaded_sha256']==p['rawMainSha256'],'startup evidence')
            require(all(r[k]==0 for k in ('cfsr','hfsr','memory_violations','guard_accesses','observer_dropped')),'startup faults')
        elif kind=='ota':
            d=json_member(z,'ota-recovery-report.json');require(d['candidateSha256']==p['candidateSha256'],'OTA identity')
            require(d['physicalRecoveryVerified'] is False and d['flashAuthorized'] is False,'OTA scope')
            b=json_member(z,'boot-integrity-report.json')
            require(len(b['unchangedComponents'])==5 and b['resetVectorsUnchanged'] and b['physicalRecoveryVerified'] is False,'boot components')
            require(len(b['tornImageControls'])==4 and all(x['hostCRCRejects'] and x['bootloaderOutcome']=='unknown' for x in b['tornImageControls']),'torn controls')
        elif kind=='thumb':
            d=json_member(z,'thumb-render-report.json')
            check_thumb(d,a,p)
        else:
            names={'preview':'app-firmware-preview-report.json','wire':'wire-render-report.json','thumb':'thumb-render-report.json','sequence':'integrated-list-report.json'}
            d=json_member(z,names[kind]);require(d['candidateSha256']==p['candidateSha256'],'render identity')
            if kind=='preview':
                require(d['truncatedRejected'] and d['flashAuthorized'] is False and d['framebufferSha256']=='edcb5e6db561c8517fec6079050b7e99c66d581344414e253745aa7fcefd5efa','app packet scope')
            else:
                require(len(d['cases'])=={'wire':7,'thumb':11,'sequence':9}[kind],'case coverage')
        return {'kind':kind,'verified':True}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--require-production',action='store_true');ap.add_argument('--out',type=pathlib.Path)
    args=ap.parse_args()
    m=read_json(ROOT/'firmware/offline-rc.json');p=read_json(ROOT/'firmware/experiment-4-lock.json')
    validate_policy(m,p)
    if args.require_production:
        print('PRODUCTION_BLOCKED: '+', '.join(m['blocked']))
        return 2
    check_source(m)
    for r in m['runs']:
        actual=api('/actions/runs/'+str(r['id']))
        require(actual['head_sha']==r['head'] and actual['status']=='completed' and actual['conclusion']=='success','run not exact successful '+str(r['id']))
    results=[]
    for a in m['artifacts']:
        meta=api('/actions/artifacts/'+str(a['id']))
        require(meta['name']==a['name'] and not meta['expired'] and meta['digest']=='sha256:'+a['zipSha256'],'artifact metadata')
        require(meta['workflow_run']['id']==a['run'],'artifact run binding')
        detail=check_archive(a,fetch('/actions/artifacts/'+str(a['id'])+'/zip',150*1024*1024),m,p)
        results.append({'id':a['id'],'zipSha256':a['zipSha256'],**detail})
        print('VERIFIED',a['name'],flush=True)
    report={'scope':'offline evidence and package audit only','firmwareSha256':m['firmwareSha256'],'runs':m['runs'],'artifacts':results,'productionReleaseAuthorized':False,'physicalFlashAuthorized':False,'blocked':m['blocked']}
    if args.out:args.out.write_text(json.dumps(report,indent=2)+'\n')
    print('OFFLINE_RC_AUDIT_PASS; PRODUCTION_BLOCKED')
    return 0
if __name__=='__main__':raise SystemExit(main())
