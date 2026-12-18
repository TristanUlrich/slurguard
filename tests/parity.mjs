// Writes, for each text and each preset (and a few declared languages), the full JavaScript verdict:
// verdict, identifiers, passes and the matched piece of text. tests/parity.py compares.
import { createGuard, PRESETS } from '../js/src/index.mjs';
import { readFileSync, writeFileSync } from 'node:fs';
const [, , input, output] = process.argv;
const texts = JSON.parse(readFileSync(input, 'utf8'));
// ...and with a declared language, in a name and in a message: many readings depend on it
const DECLARED = [['de', 'name'], ['es', 'name'], ['en', 'text'], ['fr', 'text'], ['ar', 'name'], ['hr', 'text'], ['hi', 'name']];
const out = {};
const settings = [...PRESETS.map((p) => [p, { preset: p }]), ...DECLARED.map(([l, mode]) => [`standard+${l}+${mode}`, { locale: l, mode }])];
for (const [p, options] of settings) {
  const g = createGuard(options);
  out[p] = texts.map((t) => {
    const r = g.check(t);
    return [r.verdict, r.evasive, r.reasons.join(','), r.matches.map((m) => [m.id, m.pass, t.slice(m.start, m.end)].join('|')).join(' '),
      r.code, p === 'standard' ? g.fingerprint(t) : ''];
  });
}
writeFileSync(output, JSON.stringify(out));
