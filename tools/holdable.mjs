// Which contextual entries may be held for a person when a project declares no language.
//
// A contextual entry (ambiguous outside its language) is normally switched off when no language is
// declared. A severe one is held for a person instead, unless that would hold ordinary names:
// this tool keeps only the entries whose spelling is no word of a real name or place in the
// learning sources (Wikidata surnames and first names, GeoNames places under 15,000 people) and no
// English dictionary word (Webster's web2), and sorts group words from person words (below). It
// never reads the benchmark's names. The frequency lists live in bench/data/raw/learning/freq
// (bench/fetch.sh fetches them).
//
//   node tools/holdable.mjs      writes data/holdable.json (ids as built), then rebuild the data
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const LEARN = path.join(ROOT, 'bench', 'data', 'raw', 'learning');
const { createGuard } = await import(path.join(ROOT, 'js', 'src', 'index.mjs'));
const HATE = new Set(['racism', 'antisemitism', 'religious', 'homophobia', 'transphobia', 'ableism', 'misogyny']);
const plain = (s) => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();

const words = new Set();
const addName = (n) => { for (const w of plain(n).split(/[^\p{L}\p{N}]+/u)) if (w) words.add(w); };
for (const f of ['wd-noms-0.csv', 'wd-noms-250000.csv', 'wikidata-noms.csv', 'wikidata-prenoms.csv'])
  for (const l of fs.readFileSync(path.join(LEARN, f), 'utf8').split('\n')) addName(l.split(',')[0]);
for (const l of fs.readFileSync(path.join(LEARN, 'cities500.txt'), 'utf8').split('\n')) {
  const c = l.split('\t');
  if (c.length > 14 && +c[14] < 15000) { addName(c[1]); addName(c[2]); }
}
for (const w of fs.readFileSync('/usr/share/dict/web2', 'utf8').split('\n')) if (w) words.add(plain(w));
const FREQ = path.join(LEARN, 'freq');
const FREQUENT = 500;
// Wiktionary codes whose frequency lists go by other names: Serbo-Croatian is Croatian, Serbian
// and Bosnian; Bokmål and Nynorsk are Norwegian.
const ALIAS = { sh: ['hr', 'sr', 'bs'], nb: ['no'], nn: ['no'] };
const PERSON = new Set(['misogyny', 'insult', 'profanity', 'sexual']);
const rank = {};
if (fs.existsSync(FREQ)) for (const f of fs.readdirSync(FREQ)) {
  const m = new Map();
  fs.readFileSync(path.join(FREQ, f), 'utf8').split('\n').forEach((l, i) => { const w = plain(l.split(' ')[0] || ''); if (w && !m.has(w)) m.set(w, i + 1); });
  rank[f.split('_')[0]] = m;
}

const out = [];
for (const e of createGuard({}).list({ withTerms: true })) {
  const chat = String(e.id).startsWith('chat.');
  if (!(HATE.has(e.category) || chat) || (e.severity ?? 4) < 3) continue;
  if (!e.requires_locale && !(e.ambiguous === 'high' && chat)) continue;
  if (e.polysemous || (e.ordinary_in || []).length > 1) continue;
  // Two kinds of contextual slur. A word for a group (disabled, gay, trans, Black, Jewish people)
  // has the group itself as its ordinary sense (Behinderte, homos, transgenders): people use it of
  // themselves, so it is held only when the dictionary knows no ordinary use of it in its own
  // language. A word for a person (zorra, teef, troie) has an unrelated ordinary sense (a vixen, a
  // dog, a city) that nobody picks as a username, so it is held unless it is a frequent word of
  // its language. Frequent: among the 500 commonest words of the OpenSubtitles frequency lists
  // (FrequencyWords, hermitdave, CC BY-SA 4.0), where a list exists.
  const doubts = (e.collides_with || '').split(';').map((x) => x.trim()).filter(Boolean);
  const lists = (ALIAS[e.lang] ?? [e.lang]).map((l) => rank[l]).filter(Boolean);
  // a single word only: an expression (đĩ ngựa) is no ordinary text because one of its words is
  const one = plain(e.term);
  if (!/\s/.test(one) && lists.some((r) => (r.get(one) ?? Infinity) <= FREQUENT)) continue;
  // either kind: a word the dictionary knows as a real name or a proper name is never held
  if (doubts.some((x) => /real name|proper name/.test(x))) continue;
  const group = !PERSON.has(e.category);
  if (group && doubts.some((x) => !/^ordinary in [a-z, ]+$/.test(x) || x.split(/[ ,]+/).includes(e.lang))) continue;
  const t = plain(e.term);
  if (t.length < 4 || t.split(/\s+/).some((w) => words.has(w))) continue;
  out.push(e.id);
}
fs.writeFileSync(path.join(ROOT, 'data', 'holdable.json'), JSON.stringify(out.sort(), null, 0).replace(/","/g, '",\n"') + '\n');
console.log(`${out.length} contextual entries may be held without a declared language`);
