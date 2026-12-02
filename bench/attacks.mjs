// Measures slurguard on the attack bench (bench/attacks.py), technique by technique.
// A seed counts only if slurguard already catches it written plainly: this measures the
// disguises, not the vocabulary. Never prints a text, only counts.
//
//   node bench/attacks.mjs [preset] [--locale] [--json out.json] [--misses technique]
//   node bench/attacks.mjs --rivals results/attacks.json     every filter of the benchmark, for the report
//
// --locale: each slur is checked with its own language declared, as a project in that
// language would. --misses: print the seed ids (not the texts) that get through.
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { createGuard } from '../js/src/index.mjs';

const args = process.argv.slice(2);
const preset = args.find((a) => !a.startsWith('--') && !args[args.indexOf(a) - 1]?.startsWith('--')) ?? 'standard';
const withLocale = args.includes('--locale');
const jsonOut = args.includes('--json') ? args[args.indexOf('--json') + 1] : null;
const missesOf = args.includes('--misses') ? args[args.indexOf('--misses') + 1] : null;

const cases = JSON.parse(readFileSync(new URL('./data/attacks.json', import.meta.url), 'utf8'));
const guards = new Map();
const guard = (lang) => {
  const k = withLocale && lang ? lang : '';
  if (!guards.has(k)) guards.set(k, createGuard(k ? { preset, locale: k } : { preset }));
  return guards.get(k);
};
const caught = (c) => guard(c.lang).check(c.text).verdict !== 'allow';

const plain = new Set(cases.filter((c) => c.technique === 'as typed' && caught(c)).map((c) => c.seed + '\u0000' + c.lang));
const seeds = new Set(cases.filter((c) => c.technique === 'as typed').map((c) => c.seed + '\u0000' + c.lang));
const by = new Map();
const t0 = performance.now();
for (const c of cases) {
  if (c.technique === 'as typed' || !plain.has(c.seed + '\u0000' + c.lang)) continue;
  const r = by.get(c.technique) ?? { n: 0, ok: 0, missed: [] };
  r.n++;
  if (caught(c)) r.ok++; else r.missed.push(c.seed);
  by.set(c.technique, r);
}
const ms = performance.now() - t0;
const rows = [...by.entries()].map(([t, r]) => ({ technique: t, n: r.n, caught: r.ok, rate: r.ok / r.n })).sort((a, b) => a.rate - b.rate);
const total = rows.reduce((s, r) => s + r.n, 0), ok = rows.reduce((s, r) => s + r.caught, 0);
console.log(`slurguard ${preset}${withLocale ? ', language declared' : ''}: ${plain.size} of ${seeds.size} slurs caught written plainly; on those, ${ok} of ${total} disguised texts caught (${(100 * ok / total).toFixed(1)} %), ${rows.length} techniques, ${(1000 * ms / total).toFixed(0)} µs per text`);
for (const r of rows) console.log(`${(100 * r.rate).toFixed(1).padStart(6)} %  ${String(r.caught).padStart(4)} / ${String(r.n).padEnd(4)} ${r.technique}`);
if (missesOf) console.log('missed seeds (sha1 prefixes):', (by.get(missesOf)?.missed ?? []).length);
if (jsonOut) writeFileSync(jsonOut, JSON.stringify({ preset, withLocale, plain: plain.size, seeds: seeds.size, rows }, null, 1));

// --rivals: the same measure for the other filters, each with its widest setting when it has one
// (the setting that catches the most disguises), and slurguard standard. Written as JSON for report.py.
if (args.includes('--rivals')) {
  const out = args[args.indexOf('--rivals') + 1];
  const require = createRequire(new URL('./competitors/', import.meta.url));
  const filters = {};
  const sg = createGuard({ preset: 'standard' });
  filters['slurguard'] = (t) => sg.check(t).verdict !== 'allow';
  { const o = require('obscenity'); const m = new o.RegExpMatcher({ ...o.englishDataset.build(), ...o.englishRecommendedTransformers }); filters['obscenity'] = (t) => m.hasMatch(t); }
  { const ng = require('namespace-guard'); const pe = require('namespace-guard/profanity-en'); const v = pe.createEnglishProfanityValidator({ mode: 'evasion' }); filters['namespace-guard'] = async (t) => (await v(ng.normalize(t), { identifier: t })) !== null; }
  { const { Filter } = require('glin-profanity'); const f = new Filter({ allLanguages: true, detectLeetspeak: true, normalizeUnicode: true }); filters['glin-profanity (24 languages)'] = (t) => f.isProfane(t); }
  { const { Profanity } = require('@2toad/profanity'); const { profaneWords } = require('@2toad/profanity/dist/data'); const p = new Profanity({ languages: [...profaneWords.keys()] }); filters['@2toad/profanity (12 languages)'] = (t) => p.exists(t); }
  { const ap = await import(new URL('./competitors/node_modules/allprofanity/dist/index.js', import.meta.url)); const log = console.log; console.log = () => {}; const a = new ap.AllProfanity(); a.loadLanguages(a.getAvailableLanguages()); console.log = log; filters['allprofanity (10 languages)'] = (t) => a.check(t); }
  { const { Filter } = require('bad-words'); const f = new Filter(); filters['bad-words'] = (t) => f.isProfane(t); }
  const result = {};
  for (const [name, f] of Object.entries(filters)) {
    const plainOk = new Set();
    for (const c of cases) if (c.technique === 'as typed' && await f(c.text)) plainOk.add(c.seed + '\u0000' + c.lang);
    const per = {};
    for (const c of cases) {
      if (c.technique === 'as typed' || !plainOk.has(c.seed + '\u0000' + c.lang)) continue;
      const r = (per[c.technique] ??= [0, 0]);
      r[1]++;
      if (await f(c.text)) r[0]++;
    }
    result[name] = { plain: plainOk.size, seeds: seeds.size, per };
    console.error(name, plainOk.size, 'seeds caught plainly');
  }
  writeFileSync(out, JSON.stringify(result));
}
