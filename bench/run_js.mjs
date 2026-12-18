// Comparative benchmark, JavaScript side.
// Reads a list of texts (JSON) and returns, for each filter, an array of 0/1
// (1 = the filter refuses or flags the text). Each filter is taken the way a
// developer installs it: default settings and, when it has one, its widest
// setting (all languages, disguise detection on).
//
//   node bench/run_js.mjs input.json output.json

import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { performance } from 'node:perf_hooks';

const require = createRequire(new URL('./competitors/', import.meta.url));

const [, , input, output] = process.argv;
const texts = JSON.parse(readFileSync(input, 'utf8'));

const filters = {};

// obscenity: the English dataset and the transformers recommended by its author.
{
  const o = require('obscenity');
  const m = new o.RegExpMatcher({ ...o.englishDataset.build(), ...o.englishRecommendedTransformers });
  filters['obscenity'] = (t) => m.hasMatch(t);
}

// glin-profanity: default (English), then all languages with leetspeak and Unicode.
{
  const { Filter } = require('glin-profanity');
  const d = new Filter();
  const wide = new Filter({ allLanguages: true, detectLeetspeak: true, normalizeUnicode: true });
  filters['glin-profanity'] = (t) => d.isProfane(t);
  filters['glin-profanity (24 languages)'] = (t) => wide.isProfane(t);
}

// bad-words: a single setting.
{
  const { Filter } = require('bad-words');
  const f = new Filter();
  filters['bad-words'] = (t) => f.isProfane(t);
}

// leo-profanity: English by default (the English + French + Russian variant is added at the end).
{
  const leo = require('leo-profanity');
  filters['leo-profanity'] = (t) => leo.check(t);
}

// @2toad/profanity: English by default, then its twelve languages.
{
  const { Profanity } = require('@2toad/profanity');
  const { profaneWords } = require('@2toad/profanity/dist/data');
  const d = new Profanity();
  const wide = new Profanity({ languages: [...profaneWords.keys()] });
  filters['@2toad/profanity'] = (t) => d.exists(t);
  filters['@2toad/profanity (12 languages)'] = (t) => wide.exists(t);
}

// The LDNOOBW list (naughty-words package, 28 languages), read naively word by word.
// This is not a published filter: it is what a developer does who takes
// the best-known list and compares it to the words of the text.
{
  const nw = require('naughty-words');
  const words = new Set();
  const phrases = [];
  for (const [k, v] of Object.entries(nw)) {
    if (!Array.isArray(v)) continue;
    for (const w of v) {
      const x = String(w).toLowerCase().trim();
      if (!x) continue;
      if (/\s/.test(x)) phrases.push(x); else words.add(x);
    }
  }
  filters['LDNOOBW list (whole word)'] = (t) => {
    const lower = t.toLowerCase();
    for (const w of lower.split(/[^\p{L}\p{N}]+/u)) if (w && words.has(w)) return true;
    const spaced = ' ' + lower.replace(/[^\p{L}\p{N}]+/gu, ' ') + ' ';
    return phrases.some((e) => spaced.includes(' ' + e + ' '));
  };
}

// namespace-guard: its English validator in "evasion" mode (default setting),
// applied as in its own pipeline, on the normalised form it computes.
{
  const ng = require('namespace-guard');
  const pe = require('namespace-guard/profanity-en');
  const v = pe.createEnglishProfanityValidator({ mode: 'evasion' });
  filters['namespace-guard'] = async (t) => (await v(ng.normalize(t), { identifier: t })) !== null;
}

// AllProfanity: English and Hindi by default, then its ten languages.
{
  const ap = await import(new URL('./competitors/node_modules/allprofanity/dist/index.js', import.meta.url));
  const log = console.log; console.log = () => {};
  const d = new ap.AllProfanity();
  const wide = new ap.AllProfanity();
  wide.loadLanguages(wide.getAvailableLanguages());
  console.log = log;
  filters['allprofanity'] = (t) => d.check(t);
  filters['allprofanity (10 languages)'] = (t) => wide.check(t);
}

// Our own, the original SIXFINGERS version (bench/legacy/words.js), untouched.
{
  const g = await import(new URL('./legacy/words.js', import.meta.url));
  filters['SIXFINGERS (legacy)'] = (t) => g.check(t) !== null;
  filters['SIXFINGERS (legacy, refusals only)'] = (t) => { const v = g.check(t); return v !== null && v.level === 'refuse'; };
}

// leo with three languages comes last: leo is a global object, so it is loaded afterwards.
{
  // Filters run in the order they are declared: the default setting has
  // finished before this one adds its dictionaries, on the first call.
  const leo = require('leo-profanity');
  let ready = false;
  filters['leo-profanity (en, fr, ru)'] = (t) => {
    if (!ready) { leo.add(leo.getDictionary('fr')); leo.add(leo.getDictionary('ru')); ready = true; }
    return leo.check(t);
  };
}

// slurguard, the new library, in its four presets.
{
  const sg = await import(new URL('../js/src/index.mjs', import.meta.url));
  for (const p of sg.PRESETS) {
    const g = sg.createGuard({ preset: p });
    filters['slurguard (' + p + ')'] = (t) => g.check(t).verdict !== 'allow';
    filters['slurguard (' + p + ', refusals only)'] = (t) => g.check(t).verdict === 'refuse';
  }
  // the standard preset with the language of each case declared, as an application that knows its
  // language sets it (the other filters take no language per text; their widest settings are above)
  const langOf = new Map();
  try {
    const d = JSON.parse(readFileSync(new URL('./data/cases.json', import.meta.url), 'utf8'));
    for (const c of d.cases ?? d) if (c.lang && !langOf.has(c.text)) langOf.set(c.text, c.lang);
  } catch { /* no cases file: the filter reads like the standard preset */ }
  const byLang = new Map();
  const guardFor = (l) => { if (!byLang.has(l)) byLang.set(l, sg.createGuard(l ? { preset: 'standard', locale: l } : { preset: 'standard' })); return byLang.get(l); };
  filters['slurguard (standard, language declared)'] = (t) => guardFor(langOf.get(t)).check(t).verdict !== 'allow';
}

// FILTERS=pattern: only run the filters whose name contains this pattern.
if (process.env.FILTERS) {
  for (const k of Object.keys(filters)) if (!k.includes(process.env.FILTERS)) delete filters[k];
}

const res = { texts: texts.length, filters: {}, ms: {} };
for (const [name, f] of Object.entries(filters)) {
  const out = new Array(texts.length);
  const t0 = performance.now();
  for (let i = 0; i < texts.length; i++) {
    let v;
    try { v = f(texts[i]); if (v instanceof Promise) v = await v; } catch (e) { v = 'error'; }
    out[i] = v === 'error' ? -1 : v ? 1 : 0;
  }
  res.ms[name] = +(performance.now() - t0).toFixed(1);
  res.filters[name] = out;
  process.stderr.write(`${name}: ${res.ms[name]} ms\n`);
}
writeFileSync(output, JSON.stringify(res));
