const test=require('node:test');const assert=require('node:assert/strict');
const {arabicAppLabel}=require('../.test-build/app/graphics/arabic-app-labels.js');
const {modeCommand}=require('../.test-build/app/apps/calculator/calculator-commands.js');
const p=require('../.test-build/app/apps/teleprompter/reader-preferences.js');
const {encodeArabicPreview}=require('../.test-build/app/graphics/arabic-firmware-preview.js');
const font={path:'/fonts/Amiri-Regular.ttf'};
test('fixed UI translations, English and fallback fonts',()=>{
  assert.equal(arabicAppLabel('Timers',font,'ar'),'المؤقتات');
  assert.equal(arabicAppLabel('Calculator',font,'ar'),'الحاسبة');
  assert.equal(arabicAppLabel('Timers',font,'en'),'Timers');
  assert.equal(arabicAppLabel('Timers',{},'ar'),'Timers');
  assert.equal(arabicAppLabel('user name',font,'ar'),'user name');
});
test('Arabic mode aliases match whole command only',()=>{
  assert.equal(modeCommand('حل المسألة'),'solve');
  assert.equal(modeCommand('اشرح الحل'),'explain');
  assert.equal(modeCommand('ارسم المنحنى'),'graph');
  assert.equal(modeCommand('اريد ان ارسم المنحنى'),null);
  assert.equal(modeCommand('solve it'),'solve');
});
test('reader defaults, cycles and anchor limits',()=>{
  assert.equal(p.scrollLines('bad'),2);assert.equal(p.nextScroll('2'),'4');assert.equal(p.nextScroll('4'),'1');
  assert.equal(p.nextAnchor('third'),'middle');assert.equal(p.nextAnchor('middle'),'top');
  assert.equal(p.readingAnchor(10,'third'),3);assert.equal(p.readingAnchor(10,'middle'),5);assert.equal(p.readingAnchor(1,'middle'),0);
});
test('offline firmware preview framing and bounded text',()=>{
  const b=encodeArabicPreview([{text:'ب',right:120,baseline:40}],1);
  assert.deepEqual([...b],[2,0,3,0,9,0,1,9,0,11,0,120,0,40,0,2,0xd8,0xa8]);
  for(const s of ['😀','ب\nت','ب'.repeat(65),''])assert.throws(()=>encodeArabicPreview([{text:s,right:120,baseline:40}]));
});
