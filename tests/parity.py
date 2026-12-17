"""Compare JavaScript and Python verdicts on a list of texts, preset by preset, and with a few
declared languages.

    node tests/parity.mjs texts.json js.json && python3 tests/parity.py texts.json js.json
"""
import json
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'python'))
from slurguard import create_guard, PRESETS

texts = json.load(open(sys.argv[1], encoding='utf-8'))
js = json.load(open(sys.argv[2], encoding='utf-8'))
DECLARED = [('de', 'name'), ('es', 'name'), ('en', 'text'), ('fr', 'text'), ('ar', 'name'), ('hr', 'text'), ('hi', 'name')]
settings = [(p, p) for p in PRESETS] + [('standard+%s+%s' % (l, mode), {'locale': l, 'mode': mode}) for l, mode in DECLARED]
mismatches = 0
for p, options in settings:
    g = create_guard(options)
    for t, expected in zip(texts, js[p]):
        r = g.check(t)
        py = [r['verdict'], r['evasive'], ','.join(r['reasons']),
              ' '.join('|'.join([m['id'], m['pass'], t[m['start']:m['end']]]) for m in r['matches']),
              r['code'], g.fingerprint(t) if p == 'standard' else '']
        if py != expected:
            mismatches += 1
            if mismatches <= 15:
                print(p, repr(t), '\n  js', expected, '\n  py', py)
print('texts', len(texts), 'settings', len(settings), 'mismatches', mismatches)
sys.exit(1 if mismatches else 0)
