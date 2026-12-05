const test = require('node:test');
const assert = require('node:assert/strict');
const {
  containsRtl,
  paragraphDirection,
  shapeArabic,
  stripDirectionMarks,
  toVisualOrder,
  withParagraphDirection,
} = require('../.test-build/app/graphics/rtl-text.js');

const hex = (text) => [...text].map((c) => c.codePointAt(0).toString(16).padStart(4, '0'));

test('text without right-to-left characters is unchanged', () => {
  for (const text of ['hello world', 'a (b) [c] 123', '']) {
    assert.equal(containsRtl(text), false);
    assert.equal(shapeArabic(text), text);
    assert.equal(toVisualOrder(text), text);
  }
});

test('Persian letters take their joined forms', () => {
  // سلام: seen initial, lam-alef final ligature, meem isolated (alef does not join forward).
  assert.deepEqual(hex(shapeArabic('سلام')), ['feb3', 'fefc', 'fee1']);
  // کتاب: keheh initial, teh medial, alef final, beh isolated.
  assert.deepEqual(hex(shapeArabic('کتاب')), ['fb90', 'fe98', 'fe8e', 'fe8f']);
  // پیچ: peh initial, Farsi yeh medial, tcheh final.
  assert.deepEqual(hex(shapeArabic('پیچ')), ['fb58', 'fbff', 'fb7b']);
  // گ alone, and ژ after a joining letter.
  assert.deepEqual(hex(shapeArabic('گ')), ['fb92']);
  assert.deepEqual(hex(shapeArabic('مژه')), ['fee3', 'fb8b', 'fee9']);
});

test('zero-width non-joiner stops joining', () => {
  // می‌روم: meem initial, yeh final (ZWNJ follows), ZWNJ, reh isolated, waw isolated, meem isolated.
  assert.deepEqual(hex(shapeArabic('می‌روم')), ['fee3', 'fbfd', '200c', 'fead', 'feed', 'fee1']);
});

test('marks do not break joining', () => {
  // بَب: beh initial, fatha, beh final.
  assert.deepEqual(hex(shapeArabic('بَب')), ['fe91', '064e', 'fe90']);
});

test('paragraph direction comes from the first strong character', () => {
  assert.equal(paragraphDirection('سلام hello'), 'rtl');
  assert.equal(paragraphDirection('hello سلام'), 'ltr');
  assert.equal(paragraphDirection('123 سلام'), 'rtl');
  assert.equal(paragraphDirection('...'), 'ltr');
});

test('a right-to-left line is reversed for drawing', () => {
  assert.equal(toVisualOrder('ابج'), 'جبا');
  assert.equal(toVisualOrder('ابج دهو'), 'وهد جبا');
});

test('Latin words and numbers inside Persian stay left to right', () => {
  // Logical: "من" + " " + "Telegram" + " " + "دارم"; visual puts the last Persian word on the left.
  assert.equal(toVisualOrder('من Telegram دارم'), 'مراد Telegram نم');
  assert.equal(toVisualOrder('ساعت 10:30 است'), 'تسا 10:30 تعاس');
  assert.equal(toVisualOrder('ساعت ۱۰:۳۰ است'), 'تسا ۱۰:۳۰ تعاس');
});

test('Persian inside an English line is reversed in place', () => {
  assert.equal(toVisualOrder('hi ابج there'), 'hi جبا there');
});

test('brackets are mirrored in right-to-left runs', () => {
  assert.equal(toVisualOrder('اب (جد)'), '(دج) با');
});

test('trailing spaces go to the visual end of the base direction', () => {
  assert.equal(toVisualOrder('ابج '), ' جبا');
  assert.equal(toVisualOrder('hi ابج '), 'hi جبا ');
});

test('a byte order mark is not a right-to-left character', () => {
  const text = String.fromCodePoint(0xfeff) + 'Hello world (really).';
  assert.equal(containsRtl(text), false);
  assert.equal(paragraphDirection(text), 'ltr');
  assert.equal(toVisualOrder(text), text);
});

test('a wrapped line keeps the direction of its paragraph', () => {
  // A line of a left-to-right paragraph that starts with a Persian word would be right-to-left on its own.
  const persianFirst = 'ابج and more';
  assert.equal(paragraphDirection(persianFirst), 'rtl');
  const ltrLine = withParagraphDirection(persianFirst, 'ltr');
  assert.equal(paragraphDirection(ltrLine), 'ltr');
  assert.equal(stripDirectionMarks(toVisualOrder(ltrLine)), 'جبا and more');
  // A line of a right-to-left paragraph that starts with a Latin word would be left-to-right on its own.
  const latinFirst = 'Telegram دارم';
  assert.equal(paragraphDirection(latinFirst), 'ltr');
  const rtlLine = withParagraphDirection(latinFirst, 'rtl');
  assert.equal(paragraphDirection(rtlLine), 'rtl');
  assert.equal(stripDirectionMarks(toVisualOrder(rtlLine)), 'مراد Telegram');
  // A line of Latin only still follows a right-to-left paragraph, so its full stop goes to the left.
  assert.equal(stripDirectionMarks(toVisualOrder(withParagraphDirection('Telegram.', 'rtl'))), '.Telegram');
});

test('lines that need no direction mark are left alone', () => {
  assert.equal(withParagraphDirection('plain text', 'ltr'), 'plain text');
  assert.equal(withParagraphDirection('', 'rtl'), '');
  assert.equal(stripDirectionMarks('plain text'), 'plain text');
});

test('Arabic visual clusters keep fatha and shadda after their base', () => {
  assert.deepEqual(hex(toVisualOrder(shapeArabic('بَب'))), ['fe90','fe91','064e']);
  assert.deepEqual(hex(toVisualOrder(shapeArabic('ب\u064e\u0651ت'))), ['fe96','fe91','064e','0651']);
  assert.deepEqual(hex(toVisualOrder(shapeArabic('سَلَام'))), ['fee1','fefc','064e','feb3','064e']);
});
test('Arabic and Western digits retain reading order', () => {
  assert.equal(toVisualOrder(shapeArabic('ابج 123')), '123 \ufe9e\ufe91\ufe8d');
  assert.equal(toVisualOrder(shapeArabic('ابج ١٢٣')), '١٢٣ \ufe9e\ufe91\ufe8d');
});
test('long Arabic scripts avoid variadic argument limits', () => {
  const text = 'ب'.repeat(150000);
  const shaped = shapeArabic(text);
  assert.equal(shaped.length, text.length);
  const visual = toVisualOrder(shaped);
  assert.equal(visual.length, text.length);
  assert.equal(visual.codePointAt(0), 0xfe90);
  assert.equal(visual.codePointAt(visual.length - 1), 0xfe91);
});

test('extended Arabic combining marks preserve joining and visual clusters', () => {
  for (const [input, shaped, visual] of [
    ['ب\u08e3ت', '\ufe91\u08e3\ufe96', '\ufe96\ufe91\u08e3'],
    ['ب\u08e6ب', '\ufe91\u08e6\ufe90', '\ufe90\ufe91\u08e6'],
    ['س\u08d4\u064eم', '\ufeb3\u08d4\u064e\ufee2', '\ufee2\ufeb3\u08d4\u064e'],
    ['ل\u08e3ا', '\ufefb\u08e3', '\ufefb\u08e3'],
  ]) {
    assert.equal(shapeArabic(input), shaped);
    assert.equal(toVisualOrder(shaped), visual);
  }
  assert.equal(shapeArabic('ب\u08e2ب'), '\ufe8f\u08e2\ufe8f');
});
test('Hebrew dagesh, shin dot and rafe stay on their original bases', () => {
  assert.equal(toVisualOrder('ש\u05bc\u05c1ל'), 'לש\u05bc\u05c1');
  assert.equal(toVisualOrder('ב\u05bfת'), 'תב\u05bf');
  assert.equal(paragraphDirection('\u05bfABC'), 'ltr');
});
