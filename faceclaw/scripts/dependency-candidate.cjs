'use strict';
const fs=require('node:fs'),path=require('node:path'),{spawnSync}=require('node:child_process');
const {validateAudit}=require('./dependency-audit.cjs');
const root=path.resolve(__dirname,'..'),out=path.resolve(process.argv[2]||'audit-candidate');
const names=['source-map-js','cross-spawn'],allowed=new Set(names.map(n=>'node_modules/'+n));
const lock=path.join(root,'package-lock.json'),manifest=path.join(root,'package.json');
const original=fs.readFileSync(lock,'utf8'),originalManifest=fs.readFileSync(manifest,'utf8');
const before=JSON.parse(original),report={schema:1,revision:process.env.GITHUB_SHA||null,scope:'candidate only; no commit or release',changes:[]};
fs.mkdirSync(out,{recursive:true});
function npm(args){const r=spawnSync('npm',args,{cwd:root,encoding:'utf8',timeout:120000,maxBuffer:16*1024*1024});if(r.error)throw r.error;return r;}
try{
 const baseline=npm(['audit','--package-lock-only','--ignore-scripts','--json','--audit-level=low']);
 const baselineAudit=validateAudit(baseline.stdout,baseline.status);
 if(!names.some(n=>Object.hasOwn(baselineAudit.vulnerabilities,n))){
  const prod=npm(['audit','--package-lock-only','--ignore-scripts','--json','--audit-level=low','--omit=dev']);
  const prodAudit=validateAudit(prod.stdout,prod.status);
  if(names.some(n=>Object.hasOwn(prodAudit.vulnerabilities,n)))throw Error('inconsistent target advisory report');
  fs.writeFileSync(path.join(out,'all.json'),JSON.stringify(baselineAudit,null,2)+'\n');
  fs.writeFileSync(path.join(out,'production.json'),JSON.stringify(prodAudit,null,2)+'\n');
  fs.copyFileSync(lock,path.join(out,'package-lock.json'));report.status='already_remediated';
 }else{
 const update=npm(['update',...names,'--package-lock-only','--ignore-scripts','--no-audit','--no-fund']);
 if(update.status!==0)throw Error('targeted npm update failed: '+String(update.stderr).slice(0,300));
 const resolved=JSON.parse(fs.readFileSync(lock,'utf8'));
 if(fs.readFileSync(manifest,'utf8')!==originalManifest)throw Error('unexpected manifest mutation');
 // npm may normalize optional-package metadata unrelated to this update. Keep
 // the original tree and copy only the two registry-resolved entries, refusing
 // dependency-graph changes. Validate the reconstructed tree with npm ci.
 const after=JSON.parse(original);
 const graphFields=['dependencies','optionalDependencies','peerDependencies','peerDependenciesMeta','bundleDependencies','bundledDependencies','dev','devOptional','optional','peer','inBundle','link'];
 report.ignoredResolverChanges=[...new Set([...Object.keys(before.packages),...Object.keys(resolved.packages)])].filter(k=>!allowed.has(k)&&JSON.stringify(before.packages[k])!==JSON.stringify(resolved.packages[k]));
 for(const k of allowed){
  const a=before.packages[k],b=resolved.packages[k];
  if(!a||!b||a.version===b.version)throw Error('missing targeted version change: '+k);
  for(const field of graphFields)if(JSON.stringify(a[field])!==JSON.stringify(b[field]))throw Error('target dependency graph changed: '+k+' '+field);
  if(typeof b.integrity!=='string'||!b.integrity.startsWith('sha512-')||typeof b.resolved!=='string'||!b.resolved.startsWith('https://registry.npmjs.org/'))throw Error('untrusted resolved metadata: '+k);
  after.packages[k]=b;report.changes.push({path:k,before:a.version,after:b});
 }
 fs.writeFileSync(lock,JSON.stringify(after,null,2)+'\n');
 const install=npm(['ci','--ignore-scripts','--no-audit','--no-fund']);
 if(install.status!==0)throw Error('candidate npm ci failed: '+String(install.stderr).slice(0,300));
 if(fs.readFileSync(lock,'utf8')!==JSON.stringify(after,null,2)+'\n')throw Error('npm ci mutated reconstructed lock');
 report.install='passed (ignore-scripts)';
 const patched=(version,major,minor,patch)=>{const m=/^(\d+)\.(\d+)\.(\d+)$/.exec(version||'');return !!m&&Number(m[1])===major&&(Number(m[2])>minor||Number(m[2])===minor&&Number(m[3])>=patch)};
 if(!patched(after.packages['node_modules/source-map-js'].version,1,2,2)||!patched(after.packages['node_modules/cross-spawn'].version,7,1,1))throw Error('patched versions not resolved');
 for(const scope of ['all','production']){
  const args=['audit','--package-lock-only','--ignore-scripts','--json','--audit-level=low'];if(scope==='production')args.push('--omit=dev');
  const r=npm(args),audit=validateAudit(r.stdout,r.status);
  fs.writeFileSync(path.join(out,scope+'.json'),JSON.stringify(audit,null,2)+'\n');
  if(names.some(n=>Object.hasOwn(audit.vulnerabilities,n)))throw Error('target advisory remains in '+scope);
 }
 fs.copyFileSync(lock,path.join(out,'package-lock.json'));report.status='candidate_ready';
 }
}catch(e){report.status='rejected';report.error=String(e.message).slice(0,500);process.exitCode=1}
finally{fs.writeFileSync(lock,original);fs.writeFileSync(manifest,originalManifest);fs.writeFileSync(path.join(out,'summary.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2))}
