"use strict";
// Run using Node with Unicode 16.0; prints the inclusive range pairs.
if (process.versions.unicode !== '16.0') throw Error('Expected Unicode 16.0');
const ranges = [];
for (let cp = 0; cp <= 0x10ffff; cp++) {
  if (!/\p{M}/u.test(String.fromCodePoint(cp))) continue;
  const last = ranges[ranges.length - 1];
  if (last && last[1] === cp - 1) last[1] = cp;
  else ranges.push([cp, cp]);
}
for (const [start, end] of ranges) console.log(`  [0x${start.toString(16)}, 0x${end.toString(16)}],`);
