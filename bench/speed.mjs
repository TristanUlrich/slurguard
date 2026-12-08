// Everyday speed of the JavaScript engine, on real data: how long the first guard takes, and how
// long one check takes on real names, on disguised slurs and on short chat lines. Each figure is
// a distribution (median, 90th and 99th percentile), not one number. Run it on an idle machine.
//
//   python3 bench/build_cases.py     # once, writes bench/data/cases.json
//   node bench/speed.mjs             # and python3 bench/speed.py for the Python side

import { readFileSync } from 'node:fs';
import { performance } from 'node:perf_hooks';
import os from 'node:os';

const t0 = performance.now();
const { createGuard } = await import('../js/src/index.mjs');
const g = createGuard({ preset: 'standard', maxLength: 64 });
const first = performance.now() - t0;
const t1 = performance.now();
createGuard({ preset: 'strict', maxLength: 64 });
const second = performance.now() - t1;
const memory = Math.round(process.memoryUsage().rss / 1e6);   // before the benchmark data is read

const cases = JSON.parse(readFileSync(new URL('./data/cases.json', import.meta.url), 'utf8'));
// every 40th case of each set, so the sample is the same on every machine
const pick = (pred) => cases.filter(pred).filter((_, i) => i % 40 === 0).map((c) => c.text);
const sets = {
  'real names and places': pick((c) => c.track === 'pass' && c.set !== 'neutral-phrases' && c.set !== 'identities'),
  'disguised slurs': pick((c) => c.track === 'disguised'),
  'short chat lines (text mode)': pick((c) => c.set === 'neutral-phrases'),
};
const q = (xs, p) => xs[Math.min(xs.length - 1, Math.floor(p * xs.length))];
const us = (ms) => (ms * 1000 < 1000 ? `${Math.round(ms * 1000)} µs` : `${(ms).toFixed(1)} ms`);
console.log(`node ${process.version}, ${os.cpus()[0].model}, load ${os.loadavg()[0].toFixed(1)}`);
console.log(`first guard, import included: ${Math.round(first)} ms; a second guard: ${second.toFixed(1)} ms`);
for (const [name, texts] of Object.entries(sets)) {
  const mode = name.includes('chat') ? 'text' : 'name';
  for (const s of texts) g.check(s, { mode });                 // warm-up
  const times = [];
  for (let round = 0; round < 3; round++) for (const s of texts) {
    const a = performance.now(); g.check(s, { mode }); times.push(performance.now() - a);
  }
  times.sort((a, b) => a - b);
  console.log(`${name} (${texts.length}): median ${us(q(times, 0.5))}, 90 % ${us(q(times, 0.9))}, 99 % ${us(q(times, 0.99))}`);
}
console.log(`memory with two guards, every language loaded: ${memory} MB`);
