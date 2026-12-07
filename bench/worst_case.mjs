// Worst-case timing on adversarial input, JavaScript side, on the texts written by
// bench/worst_case.py (same measure: best of three runs per text, slowest and median per length).
//
//   python3 bench/worst_case.py --texts /tmp/wc.json && node bench/worst_case.mjs /tmp/wc.json

import { readFileSync } from 'node:fs';
import { performance } from 'node:perf_hooks';
import { createGuard } from '../js/src/index.mjs';

const { adversarial, climbed = [], ordinary } = JSON.parse(readFileSync(process.argv[2], 'utf8'));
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
