const test = require('node:test');
const assert = require('node:assert/strict');
const {prepareArabicUiText,chooseArabicUiSize} = require('../.test-build/app/graphics/arabic-ui-policy.js');
test('ordinary Arabic UI strings are joined and reordered exactly once', () => {
  const visual = '\ufee1\ufefc\ufeb3';
  assert.equal(prepareArabicUiText('سلام'), visual);
  assert.equal(prepareArabicUiText(visual), visual);
  assert.equal(prepareArabicUiText('سلام\nABC 123'), visual+'\nABC 123');
});
test('mixed Arabic and Latin and digits retain run ordering', () => {
  assert.equal(prepareArabicUiText('سلام 123'), '123 \ufee1\ufefc\ufeb3');
  assert.equal(prepareArabicUiText('ABC سلام'), 'ABC \ufee1\ufefc\ufeb3');
  assert.equal(prepareArabicUiText('بَب'), '\ufe90\ufe91\u064e');
});
test('already-shaped text, Hebrew and English do not get reversed', () => {
  for(const s of ['hello (123)', 'שלום', '\ufeb3\ufefc\ufee1', 'س\ufee1', '', '١٢٣']) assert.equal(prepareArabicUiText(s),s);
});
test('default Amiri size probes actual layout limits and fails safely', () => {
  const tried=[];
  assert.equal(chooseArabicUiSize(16,n=>{tried.push(n);return n===12}),12);
  assert.deepEqual(tried,[16,15,14,13,12]);
  assert.equal(chooseArabicUiSize(12,()=>false),null);
  assert.equal(chooseArabicUiSize(100,n=>n===16),16);
});

test('logical Arabic detection rejects already-shaped visual runs and Latin',()=>{
 const {isLogicalArabicLine}=require('../.test-build/app/graphics/arabic-ui-policy.js');
 assert.equal(isLogicalArabicLine('سلام 123'),true);
 assert.equal(isLogicalArabicLine('ABC'),false);
 assert.equal(isLogicalArabicLine('\ufee1\ufefc\ufeb3'),false);
});
