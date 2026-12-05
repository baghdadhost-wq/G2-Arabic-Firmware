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

for(const platform of ['isIOS','isAndroid']) test('TtfFont native line and fallback on '+platform,()=>{
  const graphics=require('../.test-build/app/graphics/image.js');
  let nativeCalls=0, glyphCalls=0;
  const inputs=[];
  const {TtfFont}=loader({global:{[platform]:true}},{
    './bdffont':{allocateFontFingerprintId:()=>1},
    './image':graphics,
    '../util/array-util':{toUint8Array:x=>x},
    '../native/font-renderer':{fontRenderer:{
      getFontMetrics:()=> '10 4 0',
      renderUiLine:(_path,text)=>{nativeCalls++;inputs.push(text);return Uint8Array.of(255,255,2,0,2,0,0,64,128,255)},
      renderGlyphCell:()=>{glyphCalls++;return Uint8Array.of(64,0,0,0,0,0,1,0,1,0,255)},
      measureTextExact:()=>2,
    }},
  })('app/graphics/ttf-font.ts');
  const font=TtfFont.load('/fonts/Amiri-Regular.ttf',12);
  assert.ok(font);
  assert.equal(font.measureText('سلام'),2);
  const image=new graphics.GrayImage(64,64);
  font.drawText(image,4,8,'سلام',255);
  assert.equal(nativeCalls,1);
  assert.deepEqual(inputs,['سلام']);
  const d=image.draws[0];
  assert.equal(d.kind,'image');assert.equal(d.x,4);assert.equal(d.y,7);
  assert.equal(d.source.width,2);assert.equal(d.source.pixels[0],0);
  assert.ok(d.source.pixels[3]>0);
  font.drawText(image,4,24,'\ufee1\ufefc\ufeb3',255);
  assert.equal(nativeCalls,1);assert.ok(glyphCalls>0);
});

test('vertical transparent padding crops without changing baseline or width',()=>{
 const {visibleArabicRows}=loader()('app/graphics/arabic-line.ts');
 const image={top:-3,width:2,height:4,coverage:Uint8Array.of(0,8,0,64,128,0,8,0)};
 assert.deepEqual({...visibleArabicRows(image)},{top:-2,first:1,height:2});
 assert.equal(visibleArabicRows({...image,coverage:new Uint8Array(8)}),null);
 assert.deepEqual({...visibleArabicRows({top:-1,width:1,height:1,coverage:Uint8Array.of(9)})},{top:-1,first:0,height:1});
});
