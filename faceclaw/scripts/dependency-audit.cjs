'use strict';
const fs=require('node:fs'),path=require('node:path'),{spawnSync}=require('node:child_process');
const levels=['info','low','moderate','high','critical'];
function validateAudit(raw,status) {
 const value=JSON.parse(raw);
 if(value.error||value.auditReportVersion!==2||!value.metadata||!value.vulnerabilities||Array.isArray(value.vulnerabilities)||typeof value.vulnerabilities!=='object')throw Error('npm audit report missing or invalid');
 const counts=value.metadata.vulnerabilities;
 if(!counts||![...levels,'total'].every(k=>Number.isSafeInteger(counts[k])&&counts[k]>=0))throw Error('invalid severity counts');
 if(levels.reduce((n,k)=>n+counts[k],0)!==counts.total||Object.keys(value.vulnerabilities).length!==counts.total)throw Error('inconsistent severity totals');
 if(status!==0&&status!==1||status===0&&counts.total>0||status===1&&counts.total===0)throw Error('unexpected audit exit status');
 return value;
}
function main(){
 const root=path.resolve(__dirname,'..'),out=path.resolve(process.argv[2]||'audit-reports');
 fs.mkdirSync(out,{recursive:true});
 const summary={schema:1,revision:process.env.GITHUB_SHA||null,scope:'npm lockfiles only; omit=dev is not proof of runtime reachability',reports:[]};
 for(const [name,dir] of [['app','.'],['evenhub','evenhub-extensions'],['stats','stats-server']]){
  for(const scope of ['all','production']){
   const args=['audit','--package-lock-only','--ignore-scripts','--json','--audit-level=low'];
   if(scope==='production')args.push('--omit=dev');
   const result=spawnSync('npm',args,{cwd:path.join(root,dir),encoding:'utf8',timeout:120000,maxBuffer:16*1024*1024,env:{...process.env,NPM_CONFIG_AUDIT_LEVEL:'low'}});
   const file=name+'-'+scope+'.json';
   try{
    if(result.error)throw result.error;
    const report=validateAudit(result.stdout,result.status);
    fs.writeFileSync(path.join(out,file),JSON.stringify(report,null,2)+'\n');
    summary.reports.push({name,scope,file,status:'collected',counts:report.metadata.vulnerabilities});
   }catch(e){
    summary.reports.push({name,scope,status:'unavailable',error:String(e.message).slice(0,250)});process.exitCode=1;
   }
  }
 }
 fs.writeFileSync(path.join(out,'summary.json'),JSON.stringify(summary,null,2)+'\n');
 console.log(JSON.stringify(summary,null,2));
}
module.exports={validateAudit};
if(require.main===module)main();
