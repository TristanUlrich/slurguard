"""Comparative benchmark, Python side. Same contract as run_js.mjs.

    bench/.venv/bin/python bench/run_py.py input.json output.json
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'legacy'))

input_path, output_path = sys.argv[1], sys.argv[2]
texts = json.load(open(input_path, encoding='utf-8'))

filters = {}

from better_profanity import profanity as bp
bp.load_censor_words()
filters['better_profanity'] = lambda batch: [bool(bp.contains_profanity(t)) for t in batch]

# alt-profanity-check: a trained model (linear SVM) that returns 0 or 1 per text.
from profanity_check import predict
filters['alt-profanity-check'] = lambda batch: [bool(x) for x in predict(list(batch))]

sys.path.insert(0, os.path.join(HERE, '..', 'python'))
import slurguard
_sg = slurguard.create_guard('standard')
filters['slurguard Python (standard)'] = lambda batch: [_sg.check(t)['verdict'] != 'allow' for t in batch]

import words
filters['SIXFINGERS (legacy, Python)'] = lambda batch: [words.check(t) is not None for t in batch]

res = {'texts': len(texts), 'filters': {}, 'ms': {}}
only = os.environ.get('FILTERS')
for name, f in filters.items():
    if only and only not in name:
        continue
    t0 = time.perf_counter()
    verdicts = []
    for i in range(0, len(texts), 5000):
        verdicts.extend(1 if v else 0 for v in f(texts[i:i + 5000]))
    res['ms'][name] = round((time.perf_counter() - t0) * 1000, 1)
    res['filters'][name] = verdicts
    sys.stderr.write('%s: %s ms\n' % (name, res['ms'][name]))
json.dump(res, open(output_path, 'w', encoding='utf-8'))
