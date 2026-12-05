'use strict';
// Fetch only immutable licensed font assets during build, never from the glasses/app.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const root=path.resolve(__dirname,'..','app/fonts/ttf');
const revision='39d11bc313031c9f68e21a297ce5e4a15cc5365e';
const assets=[
 {remote:'Amiri-Regular.ttf',local:'Amiri-Regular.ttf',size:431116,gitBlob:'14dfa0d6c80db50460d23daa306a7ac92e74676f'},
 {remote:'OFL.txt',local:'OFL-Amiri.txt',size:4389,gitBlob:'a6051797e5f1910347b586dc06d4c1130f00da28'}
];
function verify(bytes,asset){
 if(bytes.length!==asset.size)throw Error('incorrect asset size: '+asset.local);
 const hash=crypto.createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');
 if(hash!==asset.gitBlob)throw Error('incorrect pinned Git blob: '+asset.local);
}
async function readAsset(asset,verifyOnly){
 const dest=path.join(root,asset.local);
 if(fs.existsSync(dest)){verify(fs.readFileSync(dest),asset);return}
 if(verifyOnly)throw Error('missing verified asset: '+asset.local);
 const url='https://raw.githubusercontent.com/google/fonts/'+revision+'/ofl/amiri/'+asset.remote;
 const response=await fetch(url,{redirect:'error',signal:AbortSignal.timeout(45000)});
 if(!response.ok||!response.body)throw Error('font asset fetch failed: '+response.status);
 const chunks=[];let size=0;
 for await(const chunk of response.body){size+=chunk.length;if(size>asset.size)throw Error('oversized asset');chunks.push(chunk)}
 const bytes=Buffer.concat(chunks);verify(bytes,asset);
 fs.mkdirSync(root,{recursive:true});const temp=dest+'.tmp-'+process.pid;
 try{fs.writeFileSync(temp,bytes,{flag:'wx'});fs.renameSync(temp,dest)}finally{if(fs.existsSync(temp))fs.unlinkSync(temp)}
}
async function main(){
 for(const asset of assets){await readAsset(asset,process.argv.includes('--check'));console.log(asset.local+' verified, '+asset.size+' bytes, Git blob '+asset.gitBlob)}
}
if(require.main===module)main().catch(e=>{console.error(e.message);process.exitCode=1});
module.exports={verify,assets};
