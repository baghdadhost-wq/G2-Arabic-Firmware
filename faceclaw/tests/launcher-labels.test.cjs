const test=require('node:test');
const assert=require('node:assert/strict');
const {loader}=require('./helpers/load-typescript.cjs');
const {launcherDisplayLabel}=loader()('app/apps/launcher/launcher-labels.ts');
test('built-in launcher display uses locale without touching external names',()=>{
 const f={path:'/fonts/Amiri-Regular.ttf'};
 assert.equal(launcherDisplayLabel('teleprompter','Teleprompter',f,'ar'),'الملقن');
 assert.equal(launcherDisplayLabel('teleprompter','Teleprompter',f,'en'),'Teleprompter');
 assert.equal(launcherDisplayLabel('teleprompter','Teleprompter',{},'ar'),'Teleprompter');
 for(const id of ['evenhub:custom','custom','constructor']) assert.equal(launcherDisplayLabel(id,'My app',f,'ar'),'My app');
});
