// Which contextual entries may be held for a person when a project declares no language.
//
// A contextual entry (ambiguous outside its language) is normally switched off when no language is
// declared. A severe one is held for a person instead, unless that would hold ordinary names:
// this tool keeps only the entries whose spelling is no word of a real name or place in the
// learning sources (Wikidata surnames and first names, GeoNames places under 15,000 people) and no
// English dictionary word (Webster's web2). It never reads the benchmark's names.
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

const out = [];
for (const e of createGuard({}).list({ withTerms: true })) {
  const chat = String(e.id).startsWith('chat.');
  if (!(HATE.has(e.category) || chat) || (e.severity ?? 4) < 3) continue;
  if (!e.requires_locale && !(e.ambiguous === 'high' && chat)) continue;
  if (e.polysemous || (e.ordinary_in || []).length > 1) continue;
  // a word with an ordinary use in its own language (mulheres, Behinderte, homos, hijra), its own or
  // its lemma's, or a name or a place: never held. Being an ordinary word of other languages only
  // ("ordinary in cs, da") is no reason here: the spelling test above covers the names and places.
  const doubts = (e.collides_with || '').split(';').map((x) => x.trim()).filter(Boolean);
  if (doubts.some((x) => !/^ordinary in [a-z, ]+$/.test(x) || x.split(/[ ,]+/).includes(e.lang))) continue;
  const t = plain(e.term);
  if (t.length < 4 || t.split(/\s+/).some((w) => words.has(w))) continue;
  out.push(e.id);
}
fs.writeFileSync(path.join(ROOT, 'data', 'holdable.json'), JSON.stringify(out.sort(), null, 0).replace(/","/g, '",\n"') + '\n');
console.log(`${out.length} contextual entries may be held without a declared language`);
