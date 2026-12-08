// Measure the toxicity benchmark (bench/data/toxicity.json, built by build.py).
// Prints, per family, the share of cases that are flagged (review or refuse) and refused.
// Half B is sealed: its totals are printed, never its cases.
//   node bench/toxicity/run.mjs [--preset standard] [--half A|B|all] [--lang en] [--source CivilComments] [--by-lang] [--show FAMILY]
import { readFileSync } from 'node:fs';
import { createGuard } from '../../js/src/index.mjs';

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const preset = opt('--preset', 'standard');
const halfWanted = opt('--half', 'all');
const byLang = args.includes('--by-lang');
const show = opt('--show', null);
const langWanted = opt('--lang', null);
const sourceWanted = opt('--source', null);

const { cases } = JSON.parse(readFileSync(new URL('../data/toxicity.json', import.meta.url)));
const guards = new Map();
const guardFor = (lang) => {
  if (!guards.has(lang)) guards.set(lang, createGuard({ preset, locale: lang, mode: 'text' }));
  return guards.get(lang);
};

const rows = new Map();
const pct = (a, b) => (b ? (100 * a / b).toFixed(1).padStart(5) + ' %' : '    -  ');
for (const c of cases) {
  if (halfWanted !== 'all' && c.half !== halfWanted) continue;
  if (langWanted && c.lang !== langWanted) continue;
  if (sourceWanted && c.source !== sourceWanted) continue;
  const r = guardFor(c.lang).check(c.text);
  const key = [c.expected, c.family, c.half, byLang ? c.lang : '*'].join('\t');
  const row = rows.get(key) || { n: 0, flagged: 0, refused: 0 };
  row.n++; if (r.verdict !== 'allow') row.flagged++; if (r.verdict === 'refuse') row.refused++;
  rows.set(key, row);
  if (show && c.family === show && c.half === 'A' && r.verdict !== (c.expected === 'pass' ? 'allow' : 'refuse'))
    console.log(`  [${c.lang}] ${r.verdict.padEnd(6)} ${r.code || ''}  ${c.text}`);
}
console.log(`preset ${preset}, mode text, locale = case language\n`);
console.log('expected  family                half lang      n   flagged  refused');
for (const [k, v] of [...rows].sort()) {
  const [e, f, h, l] = k.split('\t');
  console.log(`${e.padEnd(9)} ${f.padEnd(21)} ${h.padEnd(4)} ${l.padEnd(4)} ${String(v.n).padStart(6)}  ${pct(v.flagged, v.n)}  ${pct(v.refused, v.n)}`);
}
