"""Compare JavaScript and Python verdicts on a list of texts, preset by preset.

    node tests/parity.mjs texts.json js.json && python3 tests/parity.py texts.json js.json
"""
import json
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'python'))
from slurguard import create_guard, PRESETS

texts = json.load(open(sys.argv[1], encoding='utf-8'))
js = json.load(open(sys.argv[2], encoding='utf-8'))
mismatches = 0
for p in PRESETS:
    g = create_guard(p)
    for t, expected in zip(texts, js[p]):
        r = g.check(t)
        py = [r['verdict'], r['evasive'], ','.join(r['reasons']),
              ' '.join('|'.join([m['id'], m['pass'], t[m['start']:m['end']]]) for m in r['matches']),
              r['code'], g.fingerprint(t) if p == 'standard' else '']
        if py != expected:
            mismatches += 1
            if mismatches <= 15:
                print(p, repr(t), '\n  js', expected, '\n  py', py)
print('texts', len(texts), 'presets', len(PRESETS), 'mismatches', mismatches)
sys.exit(1 if mismatches else 0)
