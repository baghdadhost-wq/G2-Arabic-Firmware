const test=require('node:test');
const assert=require('node:assert/strict');
const {loader}=require('./helpers/load-typescript.cjs');
const {teleprompterLabel}=loader()('app/apps/teleprompter/teleprompter-labels.ts');
test('teleprompter controls translate only with Arabic UI and supported font',()=>{
 const f={path:'/fonts/Amiri-Regular.ttf'};
 assert.equal(teleprompterLabel('Paused',f,'ar'),'متوقف مؤقتا');
 assert.equal(teleprompterLabel('Restart from the top',f,'ar'),'البدء من الأعلى');
 assert.equal(teleprompterLabel('Paused',f,'en'),'Paused');
 assert.equal(teleprompterLabel('Paused',{},'ar'),'Paused');
 for(const s of ['script.txt','custom transcript','constructor','__proto__']) assert.equal(teleprompterLabel(s,f,'ar'),s);
});
