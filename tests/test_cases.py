"""Runs tests/cases.json against the Python engine. Output: each mismatch, then the total."""
import json
import os
import re
import sys
import types
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'python'))
from slurguard import Guard, SlurguardError

table = json.load(open(os.path.join(HERE, 'cases.json'), encoding='utf-8'))
n = bad = 0
for g in table['groups']:
    if g.get('error'):
        n += 1
        try:
            Guard(g['options'])
            bad += 1
            print('MISMATCH', g['name'], 'should refuse', g['options'])
        except ValueError:
            pass
        continue
    guard = Guard(g['options'])
    for op, arg in g.get('error_ops', []):
        n += 1
        try:
            getattr(guard, op)(arg)
            bad += 1
            print('MISMATCH', g['name'], op, 'should refuse', arg)
        except (ValueError, TypeError):
            pass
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
        elif op == 'censor_suffix':
            out = guard.censor(arg)
            ok = out.endswith(q['want']) and len(out) == len(arg)
        elif op == 'list_has_field':
            ok = any(arg in e for e in guard.list() + guard.find('raghead')) == q['want']
        elif op == 'censor':
            ok = guard.censor(arg) == q['want']
        elif op == 'code':
            ok = guard.check(arg)['code'] == q['want']
        elif op == 'masked':
            ok = guard.check(arg).get('masked') == q['want']
        elif op == 'message':
            ok = guard.message(guard.check(arg[0]), arg[1], arg[2]) == q['want']
        elif op == 'same_fingerprint':
            ok = all(guard.fingerprint(x) == guard.fingerprint(arg[0]) for x in arg) == q['want']
        elif op == 'fields':
            r = guard.check_fields(arg)
            ok = r['verdict'] == q['want'] and (r['cross'] is not None) == q['want_cross']
        elif op == 'fields_map':
            # any mapping is read (a JavaScript Map in the other engine)
            r = guard.check_fields(types.MappingProxyType(arg))
            ok = r['verdict'] == q['want'] and (r['cross'] is not None) == q['want_cross']
        elif op == 'hate_severity_min':
            ok = all(e.get('severity', 4) >= q['want'] for e in guard.list() if e['category'] in arg)
        elif op == 'fields_error':
            try:
                guard.check_fields(arg)
                ok = False
            except SlurguardError as e:
                ok = e.code == q['want']
        elif op == 'learn':
            r = guard.learn(arg)
            ok = [len(r['allow']), len(r['add']), len(r['entries'])] == q['want']
        elif op == 'export_roundtrip':
            g2 = Guard(guard.export())
            ok = all(g2.check(t)['verdict'] == guard.check(t)['verdict'] for t in arg)
        if not ok:
            bad += 1
            print('MISMATCH', g['name'], 'query', op, arg)
# the version of the built-in data: twelve hexadecimal digits, the same as JavaScript's (same file)
n += 1
if not re.fullmatch('[0-9a-f]{12}', Guard().data_version or ''):
    bad += 1
    print('MISMATCH data_version', Guard().data_version)
print('Python: %d of %d correct' % (n - bad, n))
sys.exit(1 if bad else 0)
