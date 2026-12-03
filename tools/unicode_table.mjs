// Freezes, in data/sources/unicode.json, every Unicode property the engines use, as this Node
// version knows them. Both engines read this table instead of asking their own runtime, so that
// JavaScript and Python give the same verdict whatever Unicode version each one ships (Python 3.9
// knows Unicode 13, Node 22 knows Unicode 16: a letter added since then was read by one, not the
// other).
//
//   node tools/unicode_table.mjs
//
// What is frozen, for every code point:
//   map      what the character becomes once compatibility forms are undone, lowercased and
//            decomposed (NFKC, lowercase, NFD), when that differs from the character itself;
//   L N M Cf code point ranges of letters, numbers, marks and format (invisible) characters;
//   digits   the start of each run of ten decimal digits, so ٣ or ३ read as 3;
//   scripts  the ranges of the scripts the engines name (Latin, Cyrillic, Greek, Armenian, Cherokee).
import { writeFileSync } from 'node:fs';

const MAX = 0x10FFFF;
const ranges = (test) => {
  const out = [];
  let start = -1;
  for (let cp = 0; cp <= MAX + 1; cp++) {
    const ok = cp <= MAX && !(cp >= 0xD800 && cp <= 0xDFFF) && test(String.fromCodePoint(cp));
    if (ok && start < 0) start = cp;
    if (!ok && start >= 0) { out.push([start, cp - 1]); start = -1; }
  }
  return out;
};

const map = {};
for (let cp = 0; cp <= MAX; cp++) {
  if (cp >= 0xD800 && cp <= 0xDFFF) continue;
  const ch = String.fromCodePoint(cp);
  const m = ch.normalize('NFKC').toLowerCase().normalize('NFD');
  if (m !== ch) map[ch] = m;
}

const capitalI = [];
for (let cp = 0x80; cp <= MAX; cp++) {
  if (cp >= 0xD800 && cp <= 0xDFFF) continue;
  if (String.fromCodePoint(cp).normalize('NFKC') === 'I') capitalI.push(String.fromCodePoint(cp));
}

// decimal digits come in runs of ten, 0 to 9
const nd = ranges((c) => /\p{Nd}/u.test(c));
const digits = [];
for (const [a, b] of nd) for (let z = a; z + 9 <= b; z += 10) digits.push(z);

const table = {
  what: 'Unicode properties used by slurguard, frozen from Node ' + process.versions.node +
    ' (ICU ' + process.versions.icu + ', Unicode ' + process.versions.unicode + ') by tools/unicode_table.mjs.',
  unicode: process.versions.unicode,
  map,
  L: ranges((c) => /\p{L}/u.test(c)),
  N: ranges((c) => /\p{N}/u.test(c)),
  M: ranges((c) => /\p{M}/u.test(c)),
  Cf: ranges((c) => /\p{Cf}/u.test(c)),
  Cc: ranges((c) => /\p{Cc}/u.test(c)),
  // compatibility forms (fullwidth, mathematical, circled letters...): a styled letter
  K: ranges((c) => c.normalize('NFKC') !== c),
  // scripts written without spaces between words
  nospace: ranges((c) => /[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Thai}\p{Script=Lao}\p{Script=Khmer}\p{Script=Myanmar}]/u.test(c)),
  // characters whose compatibility form is the capital I, drawn like a small l (Ⅰ, Ｉ, 𝐈)
  capitalI,
  digits,
  scripts: {
    latin: ranges((c) => /\p{Script=Latin}/u.test(c)),
    cyrillic: ranges((c) => /\p{Script=Cyrillic}/u.test(c)),
    greek: ranges((c) => /\p{Script=Greek}/u.test(c)),
    armenian: ranges((c) => /\p{Script=Armenian}/u.test(c)),
    cherokee: ranges((c) => /\p{Script=Cherokee}/u.test(c)),
  },
};
writeFileSync(new URL('../data/sources/unicode.json', import.meta.url), JSON.stringify(table));
console.log('Unicode', table.unicode + ':', Object.keys(map).length, 'mapped characters,',
  table.L.length, 'letter ranges,', digits.length, 'digit runs');
