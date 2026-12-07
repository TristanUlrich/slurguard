// Worst-case timing on adversarial input, JavaScript side, on the texts written by
// bench/worst_case.py (same measure: best of three runs per text, slowest and median per length).
//
//   python3 bench/worst_case.py --texts /tmp/wc.json && node bench/worst_case.mjs /tmp/wc.json
//   node bench/worst_case.mjs /tmp/wc.json --climb 60 --save /tmp/wc2.json
//                                     # and three hill climbs against this engine, texts saved

import { readFileSync, writeFileSync } from 'node:fs';
import { performance } from 'node:perf_hooks';
import { createGuard } from '../js/src/index.mjs';

const { adversarial, climbed: given = [], ordinary } = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const g = createGuard({ preset: 'standard' });
const best = (s, k = 3) => {
  let b = Infinity;
  for (let i = 0; i < k; i++) {
    const t0 = performance.now();
    g.check(s);
    b = Math.min(b, performance.now() - t0);
  }
  return b;
};
const median = (xs) => {
  const s = [...xs].sort((a, b) => a - b);
  const m = s.length >> 1;
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
};
for (const s of adversarial.slice(0, 20)) g.check(s);
// With --climb SECONDS: three hill climbs (seeds 1, 2, 3) from the slowest 64-character text toward
// a slower one against this engine. Mutations: a character taken from the adversarial texts, a
// piece of 12 pasted from another of them, a piece of the text copied elsewhere in it.
const climbed = [...given];
const ci = process.argv.indexOf('--climb');
if (ci > 0) {
  const secs = Number(process.argv[ci + 1]);
  const short = adversarial.filter((s) => [...s].length === 64).map((s) => [...s]);
  const chars = [...new Set(short.flat())];
  const once = (cs) => Math.min(best(cs.join(''), 1), best(cs.join(''), 1));
  const start = short.reduce((a, b) => (once(b) > once(a) ? b : a));
  for (const seed of [1, 2, 3]) {
    let x = seed;
    const rnd = () => ((x = (Math.imul(x, 1103515245) + 12345) >>> 0) / 4294967296);
    const pick = (a) => a[Math.floor(rnd() * a.length)];
    let cur = start, cost = once(cur);
    const end = performance.now() + secs * 1000;
    while (performance.now() < end) {
      let s = cur.slice();
      const op = rnd(), i = Math.floor(rnd() * 64);
      if (op < 0.4) s[i] = pick(chars);
      else if (op < 0.7) { const o = pick(short), j = Math.floor(rnd() * 52); s.splice(i, 12, ...o.slice(j, j + 12)); }
      else { const k = 1 + Math.floor(rnd() * 8), j = Math.floor(rnd() * 64); s.splice(j, k, ...s.slice(i, i + k)); }
      s = s.slice(0, 64);
      while (s.length < 64) s.push('a');
      const c = once(s);
      if (c > cost) { cur = s; cost = c; }
    }
    climbed.push(cur.join(''));
  }
}
const si = process.argv.indexOf('--save');
if (si > 0) writeFileSync(process.argv[si + 1], JSON.stringify({ adversarial, climbed, ordinary }));
for (const n of [64, 4096]) {
  const ts = adversarial.filter((s) => [...s].length === n).map((s) => best(s));
  console.log(`${String(n).padStart(5)} chars: slowest ${Math.max(...ts).toFixed(1)} ms, median ${median(ts).toFixed(1)} ms (${ts.length} texts)`);
}
if (climbed.length) {
  console.log(`   64 chars, hill-climbed: slowest ${Math.max(...climbed.map((s) => best(s))).toFixed(1)} ms (${climbed.length} texts)`);
}
for (const s of ordinary) g.check(s);
const ts = ordinary.map((s) => best(s, 5));
console.log(`ordinary name: median ${(median(ts) * 1000).toFixed(0)} us (${ts.length} names)`);
