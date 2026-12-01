#!/usr/bin/env node
// slurguard on the command line.
//
//   slurguard check "some name" [--why] [--preset strict] [--config rules.json]
//   slurguard find "n1gg3r"            which entries a word triggers, disguised or not
//   slurguard list [--category racism] [--lang fr] [--terms]
//   slurguard audit names.txt          which of your real users' names would be refused or held
//   slurguard export > rules.json      the settings, to edit and pass back with --config
//
// Exit code: 0 when everything passes, 1 when something is refused or held, 2 on misuse.

import { readFileSync } from 'node:fs';
import { createGuard, PRESETS } from './index.mjs';

const args = process.argv.slice(2);
const flag = (name) => { const k = args.indexOf(name); if (k === -1) return undefined; const v = args[k + 1]; args.splice(k, 2); return v; };
const bool = (name) => { const k = args.indexOf(name); if (k === -1) return false; args.splice(k, 1); return true; };

const config = flag('--config');
const preset = flag('--preset');
const category = flag('--category');
const lang = flag('--lang');
const why = bool('--why');
const terms = bool('--terms');
const [cmd, ...rest] = args;

const options = config ? JSON.parse(readFileSync(config, 'utf8')) : {};
if (preset) options.preset = preset;
let guard;
try { guard = createGuard(options); } catch (e) { console.error(e.message, `(presets: ${PRESETS.join(', ')})`); process.exit(2); }

const show = (o) => console.log(JSON.stringify(o, null, 2));
switch (cmd) {
  case 'check': {
    let worst = 0;
    for (const t of rest) {
      const r = why ? guard.explain(t) : guard.check(t);
      if (r.verdict !== 'allow') worst = 1;
      if (why) show({ text: t, ...r });
      else console.log(`${r.verdict.padEnd(7)} ${t}${r.matches.length ? '  (' + [...new Set(r.matches.map((m) => m.id))].join(', ') + ')' : ''}`);
    }
    process.exit(worst);
  }
  case 'find':
    show(guard.find(rest.join(' ')).map(({ term, ...e }) => (terms ? { term, ...e } : e)));
    break;
  case 'list':
    show(guard.list({ category, lang, withTerms: terms }));
    break;
  case 'audit': {
    const names = readFileSync(rest[0], 'utf8').split(/\r?\n/).filter((x) => x.trim());
    const out = guard.audit(names);
    for (const o of out) console.log(`${o.verdict.padEnd(7)} ${o.text}  (${o.ids.join(', ')})`);
    console.error(`${out.length} of ${names.length} names would be refused or held`);
    process.exit(out.length ? 1 : 0);
  }
  case 'export':
    show(guard.export());
    break;
  default:
    console.error('usage: slurguard check|find|list|audit|export  (see the top of js/src/cli.mjs)\n' +
      'Note: `list --terms` and `find --terms` print slurs and hate symbols; they exist for moderation only.');
    process.exit(2);
}
