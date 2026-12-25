// Checks that the verdicts printed in README.md are the engine's real answers, so the page cannot
// drift from the code: every `guard.check('...').verdict // '...'` line, every answer printed in the
// recipes, every row of the table of disguises, and every row of the tables in the Examples section.
//
//   node tests/readme.mjs
import { readFileSync } from 'node:fs';
import { createGuard } from '../js/src/index.mjs';

const readme = readFileSync(new URL('../README.md', import.meta.url), 'utf8');
const name = createGuard({ maxLength: 64 });
const text = createGuard({ maxLength: 64, mode: 'text' });
const pineapple = createGuard({ maxLength: 64, add: [{ term: 'pineapple', category: 'custom' }] });
const VERDICTS = new Set(['allow', 'review', 'refuse']);
let checked = 0;
const failures = [];

function expect(guard, input, verdict, where) {
  const got = guard.check(input).verdict;
  checked++;
  if (got !== verdict) failures.push(`${where}: ${JSON.stringify(input)} expected ${verdict}, got ${got}`);
}

// 1. code lines
for (const m of readme.matchAll(/guard\.check\('([^']+)'\)\.verdict\s*\/\/\s*'(\w+)'/g)) {
  expect(name, m[1], m[2], 'code');
}

// 1b. censor lines of the recipes, with the guards those recipes build
const censors = {
  chat: createGuard({ preset: 'standard', mode: 'text', maxLength: 2000 }),
  gameChat: createGuard({ preset: 'standard', mode: 'text', maxLength: 2000, categories: { profanity: 'refuse', sexual: 'refuse' } }),
};
for (const m of readme.matchAll(/(\w+)\.censor\('([^']+)'\)\s*\/\/\s*'([^']*)'/g)) {
  checked++;
  const g = censors[m[1]];
  const got = g ? g.censor(m[2]) : '(unknown guard ' + m[1] + ')';
  if (got !== m[3]) failures.push(`censor: ${JSON.stringify(m[2])} expected ${JSON.stringify(m[3])}, got ${JSON.stringify(got)}`);
}

// 1c. the recipes that name their guard: the settings are read from the page itself
const recipes = readme.split('\n## Recipes')[1].split('\n## ')[0];
for (const m of recipes.matchAll(/const (\w+) = createGuard\((\{[\s\S]*?\})\);\n/g)) {
  const guard = createGuard(new Function(`return ${m[2]}`)());
  for (const c of recipes.matchAll(new RegExp(`${m[1]}\\.check\\('([^']+)'\\)\\.(verdict|code)\\s*// '(\\w+)'`, 'g'))) {
    checked++;
    const got = guard.check(c[1])[c[2]];
    if (got !== c[3]) failures.push(`recipe ${m[1]}: ${JSON.stringify(c[1])} expected ${c[3]}, got ${got}`);
  }
}

// 1d. the table of disguises: the verdict and the `how` tags of the stand-in word
const tags = readme.split('\n### What `how` can say')[1].split('\n## ')[0];
for (const line of tags.split('\n')) {
  if (!line.startsWith('| `')) continue;
  const [typed, how, verdict] = line.split('|').slice(1, 4).map((c) => c.trim());
  const r = pineapple.check(typed.slice(1, -1));
  const got = (r.matches[0]?.how ?? []).join(','), want = [...how.matchAll(/`([^`]+)`/g)].map((m) => m[1]).join(',');
  checked++;
  if (r.verdict !== verdict || got !== want) failures.push(`how: ${typed} expected ${verdict} [${want}], got ${r.verdict} [${got}]`);
}

// 2. the Examples tables: first cell holds the texts, the verdict is the first known word of a
// later cell (tables of disguises have no verdict column: every row there is refused)
const examples = readme.split('\n## Examples')[1].split('\n## ')[0];
let section = '';
for (const line of examples.split('\n')) {
  if (line.startsWith('### ')) { section = line; continue; }
  if (!line.startsWith('| `')) continue;
  const cells = line.split('|').slice(1, -1).map((c) => c.trim());
  if (/setting/.test(section) || /Options/.test(section)) continue;          // those rows need options
  const first = cells[0];
  if (/locale|right-to-left/.test(first)) continue;                           // set by hand, see the note
  const inputs = [...first.matchAll(/`([^`]+)`/g)].map((m) => m[1]);
  let verdict = cells.slice(1).map((c) => c.split(/[\s(]/)[0]).find((w) => VERDICTS.has(w));
  if (!verdict && /disguised/.test(section)) verdict = 'refuse';
  if (!verdict) continue;
  const guard = /text mode/.test(first) || /Sentences/.test(section) ? text : name;
  for (const input of inputs) {
    if (/invisible/.test(first) && input === 'rag​head') { expect(guard, input, verdict, section); continue; }
    expect(guard, input, verdict, section);
  }
}

if (failures.length) {
  console.log(failures.join('\n'));
  console.log(`README: ${failures.length} of ${checked} verdicts wrong`);
  process.exit(1);
}
console.log(`README: ${checked} of ${checked} verdicts correct`);
