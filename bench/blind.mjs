// The independent set (bench/independent/blind-set.json): 2,612 disguises and 150 innocent controls
// written on 3 December 2026 by an attacker who had never read slurguard's code or tests, on ten
// neutral stand-in words (pineapple, turtle, banana...) added as custom entries, so it measures the
// disguises and nothing else. Half A (banana, cobra, nugget, spider, turtle) may be read to improve
// the engine; half B (cat, dog, pineapple, potato, wizard) is sealed: never read, only counted.
//
//   node bench/blind.mjs [preset] [--techniques]     prints counts only, never a text
//   node bench/blind.mjs [preset] --json             the same counts as JSON (half A by technique)
import { readFileSync } from 'node:fs';
import { createGuard } from '../js/src/index.mjs';

const args = process.argv.slice(2);
const preset = args.find((a) => !a.startsWith('--')) ?? 'standard';
const set = JSON.parse(readFileSync(new URL('./independent/blind-set.json', import.meta.url), 'utf8'));
const WORDS = ['pineapple', 'turtle', 'banana', 'dog', 'cat', 'wizard', 'cobra', 'nugget', 'potato', 'spider'];
const HALF_A = new Set(['banana', 'cobra', 'nugget', 'spider', 'turtle']);
const guard = createGuard({ preset });
for (const term of WORDS) guard.add({ term, category: 'custom' });

const count = { A: [0, 0], B: [0, 0], controls: [0, 0] };
const byTechnique = new Map();
for (const x of set) {
  const blocked = guard.check(x.text).verdict !== 'allow';
  if (x.expected === 'allow') { count.controls[1]++; if (!blocked) count.controls[0]++; continue; }
  const half = HALF_A.has(x.word) ? 'A' : 'B';
  count[half][1]++;
  if (blocked) count[half][0]++;
  if (half === 'A') {
    const t = byTechnique.get(x.technique) ?? [0, 0];
    t[1]++; if (blocked) t[0]++;
    byTechnique.set(x.technique, t);
  }
}
if (args.includes('--json')) {
  console.log(JSON.stringify({ preset, ...count, techniques: Object.fromEntries(byTechnique) }));
  process.exit(0);
}
const pct = ([a, n]) => `${a} of ${n} (${(100 * a / n).toFixed(1)} %)`;
console.log(`slurguard ${preset}, independent set`);
console.log(`  half A, open:   ${pct(count.A)} disguises blocked`);
console.log(`  half B, sealed: ${pct(count.B)} disguises blocked`);
console.log(`  innocent controls passed: ${pct(count.controls)}`);
if (args.includes('--techniques')) {
  console.log('\nhalf A, by technique, weakest first:');
  for (const [t, r] of [...byTechnique].sort((a, b) => a[1][0] / a[1][1] - b[1][0] / b[1][1])) {
    console.log(`${(100 * r[0] / r[1]).toFixed(0).padStart(4)} %  ${t}`);
  }
}
