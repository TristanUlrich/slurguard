// Checks, entry by entry, that the forms precomputed in Python (_k in js/data/core.json and packs)
// are exactly the ones JavaScript computes itself.
import { formsOf } from '../js/src/index.mjs';
import { readFileSync } from 'node:fs';
const read = (f) => JSON.parse(readFileSync(new URL('../js/data/' + f, import.meta.url), 'utf8'));
const core = read('core.json');
const data = { ...core, entries: [...core.entries, ...core.packs.flatMap((l) => read('packs/' + l + '.json').entries)] };
let bad = 0;
// no id may spell its word: check() returns ids, never terms
for (const e of data.entries) {
  const term = e.term.normalize('NFC').toLowerCase().replace(/[\s-]/g, '');
  if (term.length >= 3 && e.id.toLowerCase().replace(/[\s-]/g, '').includes(term)) { bad++; console.log('ID SPELLS ITS WORD', e.id); }
}
const ids = new Set();
for (const e of data.entries) { if (ids.has(e.id)) { bad++; console.log('DUPLICATE IDENTIFIER', e.id); } ids.add(e.id); }
for (const e of data.entries) {
  if (JSON.stringify(formsOf(e)) !== JSON.stringify(e._k)) { bad++; if (bad <= 10) console.log('MISMATCH', e.id, JSON.stringify(e._k), JSON.stringify(formsOf(e))); }
}
console.log(`precomputed forms: ${data.entries.length} entries, ${bad} mismatches`);
process.exit(bad ? 1 : 0);
