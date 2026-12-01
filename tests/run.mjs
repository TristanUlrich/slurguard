// Runs tests/cases.json against the JavaScript engine. Output: each mismatch, then the total.
import { createGuard } from '../js/src/index.mjs';
import { readFileSync } from 'node:fs';
const table = JSON.parse(readFileSync(new URL('./cases.json', import.meta.url), 'utf8'));
let n = 0, bad = 0;
const fail = (g, what) => { bad++; if (bad <= 40) console.log('MISMATCH', g.name, what); };
for (const g of table.groups) {
  const guard = createGuard(g.options);
  for (const [op, arg] of g.ops) guard[op](arg);
  for (const c of g.cases) {
    n++;
    const v = guard.check(c.text).verdict;
    guard.explain(c.text);   // explain must never fail where check works
    if (v !== c.want) fail(g, `${JSON.stringify(c.text)} expected ${c.want}, got ${v}`);
  }
  for (const q of g.queries) {
    n++;
    let ok;
    if (q.op === 'find') ok = JSON.stringify(guard.find(q.arg).map((e) => e.id).sort()) === JSON.stringify(q.want_ids.slice().sort());
    else if (q.op === 'list_count') ok = guard.list(q.arg).length === q.want;
    else if (q.op === 'list_count_min') ok = guard.list(q.arg).length >= q.want;
    else if (q.op === 'list_has_terms') ok = guard.list(q.arg).some((e) => 'term' in e) === q.want;
    else if (q.op === 'censor') ok = guard.censor(q.arg) === q.want;
    else if (q.op === 'export_roundtrip') {
      const g2 = createGuard(guard.export());
      ok = q.arg.every((t) => g2.check(t).verdict === guard.check(t).verdict);
    }
    if (!ok) fail(g, `query ${q.op} ${JSON.stringify(q.arg)}`);
  }
}
console.log(`JavaScript: ${n - bad} of ${n} correct`);
process.exit(bad ? 1 : 0);
