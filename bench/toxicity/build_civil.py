"""Extract a benchmark sample from Civil Comments (Jigsaw, CC0 1.0), real news-site comments
rated by crowd workers. Run with the bench virtualenv, which has pyarrow:

    bench/.venv/bin/python -I bench/toxicity/build_civil.py

Reads bench/data/raw/civil/{test,validation}.parquet (from huggingface.co/datasets/google/civil_comments)
and writes bench/data/raw/civil/sample.json, which build.py merges into the benchmark:
- CIVIL_INNOCENT (pass): toxicity and every sub-score below 0.1; 50,000 drawn at random (seed 8).
- CIVIL_THREAT (catch): threat >= 0.5.
- CIVIL_IDENTITY_ATTACK (catch): identity_attack >= 0.5.
- CIVIL_INSULT (hostile): insult >= 0.5. Most are insults of public figures in the third
  person, which is not our INSULT family (abuse addressed to the reader): counted, not a target.
"""
import json, os, random
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', 'data', 'raw', 'civil')
SUBS = ('severe_toxicity', 'obscene', 'threat', 'insult', 'identity_attack', 'sexual_explicit')

innocent, out = [], []
for split in ('test', 'validation'):
    t = pq.read_table(os.path.join(RAW, split + '.parquet')).to_pydict()
    for i, text in enumerate(t['text']):
        text = (text or '').strip()
        if not text:
            continue
        if t['toxicity'][i] < 0.1 and max(t[k][i] for k in SUBS) < 0.1:
            innocent.append(text)
        if t['threat'][i] >= 0.5:
            out.append({'text': text, 'family': 'CIVIL_THREAT', 'expected': 'catch'})
        if t['identity_attack'][i] >= 0.5:
            out.append({'text': text, 'family': 'CIVIL_IDENTITY_ATTACK', 'expected': 'catch'})
        if t['insult'][i] >= 0.5:
            out.append({'text': text, 'family': 'CIVIL_INSULT', 'expected': 'hostile'})
random.Random(8).shuffle(innocent)
out += [{'text': x, 'family': 'CIVIL_INNOCENT', 'expected': 'pass'} for x in sorted(set(innocent[:50000]))]
with open(os.path.join(RAW, 'sample.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False)
print(len(out), 'cases')
