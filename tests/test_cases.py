"""Runs tests/cases.json against the Python engine. Output: each mismatch, then the total."""
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'python'))
from slurguard import Guard

table = json.load(open(os.path.join(HERE, 'cases.json'), encoding='utf-8'))
n = bad = 0
for g in table['groups']:
    guard = Guard(g['options'])
    for op, arg in g['ops']:
        getattr(guard, op)(arg)
    for c in g['cases']:
        n += 1
        v = guard.check(c['text'])['verdict']
        guard.explain(c['text'])     # explain must never fail where check works
        if v != c['want']:
            bad += 1
            print('MISMATCH', g['name'], repr(c['text']), 'expected', c['want'], 'got', v)
    for q in g['queries']:
        n += 1
        op, arg = q['op'], q['arg']
        if op == 'find':
            ok = sorted(e['id'] for e in guard.find(arg)) == sorted(q['want_ids'])
        elif op == 'list_count':
            ok = len(guard.list(**arg)) == q['want']
        elif op == 'list_count_min':
            ok = len(guard.list(**arg)) >= q['want']
        elif op == 'list_has_terms':
            ok = any('term' in e for e in guard.list(**arg)) == q['want']
        elif op == 'censor':
            ok = guard.censor(arg) == q['want']
        elif op == 'export_roundtrip':
            g2 = Guard(guard.export())
            ok = all(g2.check(t)['verdict'] == guard.check(t)['verdict'] for t in arg)
        if not ok:
            bad += 1
            print('MISMATCH', g['name'], 'query', op, arg)
print('Python: %d of %d correct' % (n - bad, n))
sys.exit(1 if bad else 0)
