// Runs tests/cases.json against the JavaScript engine. Output: each mismatch, then the total.
import { createGuard } from '../js/src/index.mjs';
import { readFileSync } from 'node:fs';
const table = JSON.parse(readFileSync(new URL('./cases.json', import.meta.url), 'utf8'));
let n = 0, bad = 0;
const fail = (g, what) => { bad++; if (bad <= 40) console.log('MISMATCH', g.name, what); };
for (const g of table.groups) {
  if (g.error) {
    n++;
    let threw = false;
    try { createGuard(g.options); } catch { threw = true; }
    if (!threw) fail(g, 'should refuse ' + JSON.stringify(g.options));
    continue;
  }
  const guard = createGuard(g.options);
  for (const [op, arg] of g.error_ops ?? []) {
    n++;
    let threw = false;
    try { guard[op](arg); } catch { threw = true; }
    if (!threw) fail(g, `${op} should refuse ${JSON.stringify(arg)}`);
  }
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
    else if (q.op === 'censor_suffix') ok = guard.censor(q.arg).endsWith(q.want) && guard.censor(q.arg).length === q.arg.length;
    else if (q.op === 'list_has_field') ok = [...guard.list({}), ...guard.find('raghead')].some((e) => q.arg in e) === q.want;
    else if (q.op === 'code') ok = guard.check(q.arg).code === q.want;
    else if (q.op === 'masked') ok = guard.check(q.arg).masked === q.want;
    else if (q.op === 'message') ok = guard.message(guard.check(q.arg[0]), q.arg[1], q.arg[2]) === q.want;
    else if (q.op === 'same_fingerprint') ok = q.arg.every((x) => guard.fingerprint(x) === guard.fingerprint(q.arg[0])) === q.want;
    else if (q.op === 'fields') { const r = guard.checkFields(q.arg); ok = r.verdict === q.want && (r.cross !== null) === q.want_cross; }
    // a Map is read like an object (Python: any mapping)
    else if (q.op === 'fields_map') { const r = guard.checkFields(new Map(Object.entries(q.arg))); ok = r.verdict === q.want && (r.cross !== null) === q.want_cross; }
    else if (q.op === 'hate_severity_min') ok = guard.list({}).filter((e) => q.arg.includes(e.category)).every((e) => (e.severity ?? 4) >= q.want);
    else if (q.op === 'fields_error') { try { guard.checkFields(q.arg); ok = false; } catch (e) { ok = e.code === q.want; } }
    else if (q.op === 'learn') { const r = guard.learn(q.arg); ok = r.allow.length === q.want[0] && r.add.length === q.want[1] && r.entries.length === q.want[2]; }
    else if (q.op === 'export_roundtrip') {
      const g2 = createGuard(guard.export());
      ok = q.arg.every((t) => g2.check(t).verdict === guard.check(t).verdict);
    }
    if (!ok) fail(g, `query ${q.op} ${JSON.stringify(q.arg)}`);
  }
}
// the version of the built-in data: twelve hexadecimal digits, the same as Python's (same file)
n++;
if (!/^[0-9a-f]{12}$/.test(createGuard().dataVersion ?? '')) { bad++; console.log('MISMATCH dataVersion', createGuard().dataVersion); }
console.log(`JavaScript: ${n - bad} of ${n} correct`);
process.exit(bad ? 1 : 0);
