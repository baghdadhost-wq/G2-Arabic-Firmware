const test = require('node:test');
const assert = require('node:assert/strict');
const { wrapText } = require('../.test-build/app/graphics/textwrap.js');

// Monospace: every character is one unit wide, so widths count characters.
const mono = {
  measureText: (text) => [...text].length,
  getGlyph: () => ({ dwidthX: 1 }),
};

test('breakLongWords keeps words that fit on a line whole', () => {
  const text = 'Spotify plays on whichever of your devices is open';
  const expected = ['Spotify plays on', 'whichever of your', 'devices is open'];
  assert.deepEqual(wrapText(mono, text, 18), expected);
  assert.deepEqual(wrapText(mono, text, 18, { breakLongWords: true }), expected);
});

test('breakLongWords splits a word wider than a line, starting it on the current line', () => {
  assert.deepEqual(
    wrapText(mono, 'see abcdefghijklmnop end', 8, { breakLongWords: true }),
    ['see abcd', 'efghijkl', 'mnop end'],
  );
});

test('a word wider than a line is split when nothing else fits', () => {
  assert.deepEqual(wrapText(mono, 'abcdefghij', 4), ['abcd', 'efgh', 'ij']);
  assert.deepEqual(wrapText(mono, 'abcdefghij', 4, { breakLongWords: true }), ['abcd', 'efgh', 'ij']);
});

test('wrapping still breaks after slashes and hyphens', () => {
  assert.deepEqual(
    wrapText(mono, 'URI: http://127.0.0.1:43823/spotify-callback', 20, { breakLongWords: true }),
    ['URI: http://', '127.0.0.1:43823/', 'spotify-callback'],
  );
});

test('Arabic combining marks stay with their base at forced line breaks', () => {
  assert.deepEqual(wrapText(mono, 'بَب', 1), ['بَ', 'ب']);
  assert.deepEqual(wrapText(mono, 'بَّت', 2), ['بَّ', 'ت']);
  assert.deepEqual(wrapText(mono, 'بَب', 1, { breakLongWords: true }), ['بَ', 'ب']);
});
test('zero-advance Arabic marks stay with their base', () => {
  const font = { measureText: s => [...s].filter(c => !/\p{M}/u.test(c)).length,
    getGlyph: cp => ({dwidthX: /\p{M}/u.test(String.fromCodePoint(cp)) ? 0 : 1}) };
  assert.deepEqual(wrapText(font, 'بَتِم', 2), ['بَتِ', 'م']);
});

const { isCombiningMark } = require('../.test-build/app/graphics/textwrap.js');
test('Unicode 16 mark table has 2501 codepoints and preserves non-Arabic marks', () => {
  let count = 0;
  for (let cp = 0; cp <= 0x10ffff; cp++) {
    const mark = isCombiningMark(cp);
    if (mark) count++;
    if (process.versions.unicode === '16.0') assert.equal(mark, /\p{M}/u.test(String.fromCodePoint(cp)), cp.toString(16));
  }
  assert.equal(count, 2501);
  for (const text of ['ب\u08e3', 'ש\u05b8', 'का', 'A\u{1d165}', 'A\u{e0100}']) {
    assert.deepEqual(wrapText(mono, text + 'B', 1), [text, 'B']);
  }
  for (const cp of [0, 0x61, 0x640, 0x1f600, -1, NaN, Infinity]) assert.equal(isCombiningMark(cp), false);
});

const {truncateText,truncateLeft}=require('../.test-build/app/graphics/textwrap.js');
test('truncation does not detach Arabic combining marks or split surrogate pairs',()=>{
  assert.equal(truncateText(mono,'بَتِمك',5),'بَ...');
  assert.equal(truncateLeft(mono,'بَتِم',4),'...م');
  assert.equal(truncateText(mono,'بَّتِم',4),'بَّ...');
  assert.equal(truncateLeft(mono,'بَتِمَ',5),'...مَ');
  assert.equal(truncateText(mono,'A😀BCDE',5),'A😀...');
  assert.equal(truncateLeft(mono,'ABCD😀E',5),'...😀E');
  assert.equal(truncateText(mono,'abcdef',5),'ab...');
  assert.equal(truncateLeft(mono,'abcdef',5),'...ef');
});

test('opt-in contextual wrapping uses actual shaped widths rather than isolated glyphs',()=>{
  const font={getGlyph:()=>({dwidthX:5}),usesContextualWrap:s=>s.includes('ل'),
    measureText:s=>[...s.replace(/لا/g,'X')].length*5};
  assert.deepEqual(wrapText(font,'لا لا',15),['لا لا']);
  assert.deepEqual(wrapText(font,'لالا',10),['لالا']);
  assert.deepEqual(wrapText(font,'لالالا',5),['لا','لا','لا']);
  assert.deepEqual(wrapText(font,'abcd',10),['ab','cd']);
});

test('contextual wrapping avoids isolated glyph rasterization and redundant prefixes',()=>{
 let measured=0;
 const font={usesContextualWrap:()=>true,getGlyph:()=>{throw Error('isolated glyph not needed');},measureText:s=>{measured++;return [...s].length;}};
 const input=Array(200).fill('سلام').join(' ');
 const result=wrapText(font,input,10);
 assert.equal(result.join(' '),input);
 assert.ok(result.every(s=>[...s].length<=10));
 assert.ok(measured<=400, 'too many shaping calls '+measured);
});
