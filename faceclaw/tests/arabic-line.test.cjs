const test=require('node:test');
const assert=require('node:assert/strict');
const {loader}=require('./helpers/load-typescript.cjs');
const {decodeArabicLine}=loader()('app/graphics/arabic-line.ts');
test('logical raster packet validates dimensions and signed top offset',()=>{
  const b=Uint8Array.of(255,255,2,0,2,0,0,64,128,255);
  const line=decodeArabicLine(b);
  assert.equal(line.top,-1);assert.equal(line.width,2);assert.equal(line.height,2);
  assert.deepEqual([...line.coverage],[0,64,128,255]);
  b[9]=0;assert.equal(line.coverage[3],255);
  for(const invalid of [new Uint8Array(),Uint8Array.of(0,0,0,0,1,0),Uint8Array.of(0,0,1,0,1,0),Uint8Array.of(1,0,1,0,1,0,255),Uint8Array.of(0,0,1,8,1,0,0)]) assert.equal(decodeArabicLine(invalid),null);
});
