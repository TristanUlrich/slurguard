#!/usr/bin/env node
// slurguard on the command line. Run `slurguard --help`.
//
// Exit code: 0 when everything passes, 1 when something is refused or held, 2 on misuse.
// Never call it from a server with a file path that came from a user: it reads the files it is given.

import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { createGuard, PRESETS, SlurguardError } from './index.mjs';

const HELP = `slurguard: keeps slurs out of usernames and short public text.

usage:
  slurguard check NAME...          the verdict for each name (or one per line on standard input)
  slurguard find WORD              the entries a word triggers, disguised or not
  slurguard list                   the entries in force (no words unless --terms)
  slurguard audit FILE             which names in a file (one per line) would be refused or held
  slurguard learn FILE             suggestions from moderators' decisions (JSON lines:
                                   {"text": "...", "decision": "allow" | "review" | "refuse"})
  slurguard export                 the settings, to edit and pass back with --config

options:
  --preset NAME     relaxed, standard (default), strict or kids
  --config FILE     settings saved with export
  --text            judge sentences (word by word) instead of names
  --json            one JSON object per line
  --why             with check: every match, with its listed term (for logs only you read)
  --category NAME   with list
  --lang CODE       with list
  --terms           with list and find: include the words themselves (moderation only)
  --help, --version

Note: --terms and --why print slurs and hate symbols; they exist for moderation only.`;

const fail = (msg) => { console.error('slurguard: ' + msg + '\nRun slurguard --help.'); process.exit(2); };
const args = process.argv.slice(2);
const KNOWN = new Set(['--preset', '--config', '--category', '--lang', '--text', '--json', '--why', '--terms', '--help', '--version', '-h']);
for (const a of args) if (a.startsWith('-') && a !== '-' && !KNOWN.has(a)) fail(`unknown option "${a}"`);
const flag = (name) => {
  const k = args.indexOf(name);
  if (k === -1) return undefined;
  const v = args[k + 1];
  if (v === undefined || v.startsWith('--')) fail(`${name} needs a value`);
  args.splice(k, 2);
  return v;
};
const bool = (name) => { const k = args.indexOf(name); if (k === -1) return false; args.splice(k, 1); return true; };

if (bool('--help') || bool('-h')) { console.log(HELP); process.exit(0); }
if (bool('--version')) {
  console.log(createRequire(import.meta.url)('../package.json').version);
  process.exit(0);
}
const config = flag('--config');
const preset = flag('--preset');
const category = flag('--category');
const lang = flag('--lang');
const text = bool('--text');
const json = bool('--json');
const why = bool('--why');
const terms = bool('--terms');
const [cmd, ...rest] = args;

const readText = (path) => { try { return readFileSync(path, 'utf8'); } catch (e) { fail(`cannot read "${path}" (${e.code ?? e.message})`); } };
let options = {};
if (config) { try { options = JSON.parse(readText(config)); } catch (e) { fail(`"${config}" is not valid JSON (${e.message})`); } }
if (preset) options.preset = preset;
let guard;
try { guard = createGuard(options); } catch (e) {
  if (e instanceof SlurguardError) fail(e.message.replace(/^slurguard: /, '') + ` (presets: ${PRESETS.join(', ')})`);
  throw e;
}
const mode = text ? 'text' : 'name';
const show = (o) => console.log(JSON.stringify(o, null, json ? 0 : 2));
const stdinLines = () => { try { return readFileSync(0, 'utf8').split(/\r?\n/).filter((x) => x.trim()); } catch { return []; } };

switch (cmd) {
  case 'check': {
    const items = rest.length ? rest : (process.stdin.isTTY ? [] : stdinLines());
    if (!items.length) fail('check needs a name, or names on standard input');
    let worst = 0;
    for (const t of items) {
      const r = why ? guard.explain(t, { mode }) : guard.check(t, { mode });
      if (r.verdict !== 'allow') worst = 1;
      if (json || why) show({ text: t, ...r });
      else console.log(`${r.verdict.padEnd(7)} ${t}${r.code ? '  (' + r.code + ')' : ''}`);
    }
    process.exit(worst);
  }
  case 'find':
    if (!rest.length) fail('find needs a word');
    show(guard.find(rest.join(' ')).map(({ term, ...e }) => (terms ? { term, ...e } : e)));
    break;
  case 'list':
    show(guard.list({ category, lang, withTerms: terms }));
    break;
  case 'audit': {
    if (!rest[0]) fail('audit needs a file, one name per line');
    const names = readText(rest[0]).split(/\r?\n/).filter((x) => x.trim());
    const out = guard.audit(names, { mode });
    for (const o of out) json ? show(o) : console.log(`${o.verdict.padEnd(7)} ${o.text}  (${o.ids.join(', ')})`);
    console.error(`${out.length} of ${names.length} names would be refused or held`);
    process.exit(out.length ? 1 : 0);
  }
  case 'learn': {
    if (!rest[0]) fail('learn needs a file of decisions, one JSON object per line');
    const decisions = [];
    readText(rest[0]).split(/\r?\n/).forEach((line, k) => {
      if (!line.trim()) return;
      try { decisions.push(JSON.parse(line)); } catch { fail(`line ${k + 1} of "${rest[0]}" is not JSON`); }
    });
    show(guard.learn(decisions));
    break;
  }
  case 'export':
    show(guard.export());
    break;
  default:
    fail(cmd ? `unknown command "${cmd}"` : 'a command is needed');
}
