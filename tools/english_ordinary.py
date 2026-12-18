"""Find the entries of other languages that are also a common, plain English word.

    python3 tools/build_data.py && python3 tools/english_ordinary.py bench/data/raw/learning && python3 tools/build_data.py
    # writes data/english-ordinary.json (about 15 minutes: one pass over the Wiktionary dump)

Why: German "Packs" (rabble), Spanish "fifa" and "islamos" were read in English comments: "six packs
of beer", "the FIFA world cup". A Wiktionary entry of another language already knows the languages
where it is ordinary (ordinary_in), but the words read in the Wiktionaries of nine languages and the
hand-written ones do not. An entry is listed when its word is among the 50,000 commonest words of
English (FrequencyWords, OpenSubtitles 2018, CC BY-SA 4.0), when every English Wiktionary record of
that word (as written, capitalised or in capitals) has a sense and none of them is offensive, and
when English has no entry of the same word in the vocabulary (retard, negro: English insults too).
A form ("packs", plural of pack) counts as ordinary unless it is the form of an English entry or of a
word whose English record is offensive (retards, negros).
build_data.py then makes English one of the languages where the entry is ordinary: a project that
declares English lets it through.
"""
import gzip
import glob
import hashlib
import json
import os
import sys
import unicodedata
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from build_wiktionary import SRC, offensive_sense  # noqa: E402

key = lambda s: unicodedata.normalize('NFC', s).strip().lower()
L = sys.argv[1]
common = {key(line.split(' ')[0]) for line in open(os.path.join(L, 'freq', 'en_50k.txt'), encoding='utf-8')}
opaque = lambda i: '%s.%s.%s' % (i.split('.')[0], i.split('.')[1], hashlib.sha1(i.encode('utf-8')).hexdigest()[:10])
primary = {opaque(i) for i in json.load(open(os.path.join(ROOT, 'data', 'primary-senses.json'), encoding='utf-8'))}
primary |= set(json.load(open(os.path.join(ROOT, 'data', 'primary-senses.json'), encoding='utf-8')))

built = []
for f in [os.path.join(ROOT, 'js', 'data', 'core.json')] + glob.glob(os.path.join(ROOT, 'js', 'data', 'packs', '*.json')):
    d = json.load(open(f, encoding='utf-8'))
    built += d['entries'] if isinstance(d, dict) else d
english = {key(str(e['term'])) for e in built if e.get('lang') == 'en'}
want = defaultdict(list)     # word -> ids
for e in built:
    t = key(str(e.get('term', '')))
    if e.get('lang') == 'en' or 'en' in (e.get('ordinary_in') or []) or not t or ' ' in t:
        continue
    if e['id'] in primary or e.get('form_of') in primary or t in english or t not in common:
        continue
    want[t].append(e['id'])
spellings = {v: t for t in want for v in (t, t.capitalize(), t.upper())}
# the English records of every word of the vocabulary are read too: a form is offensive when its lemma
# is (retards, plural of retard; negros, of negro: Wiktionary marks the lemma, not the form)
terms = {key(str(e.get('term', ''))) for e in built}
lemma_of = {v: t for t in terms for v in (t, t.capitalize(), t.upper())}
foul = set()       # vocabulary words with an offensive sense in an English record
forms = []         # (word, lemmas) of the senses that are forms

seen = defaultdict(lambda: [0, 0])     # word -> ordinary senses, offensive senses (English records only)
with gzip.open(SRC, 'rt', encoding='utf-8') as f:
    for line in f:
        i = line.find('"word": ')
        if i < 0:
            continue
        try:
            w = json.loads(line[i + 8:line.find('", ', i) + 1])
        except ValueError:
            w = None
        if w is not None and w not in spellings and w not in lemma_of:
            continue
        d = json.loads(line)
        if d.get('lang_code') != 'en':
            continue
        if d.get('word') in lemma_of and any(offensive_sense(x)[0] for x in d.get('senses') or []):
            foul.add(lemma_of[d['word']])
        if d.get('word') not in spellings:
            continue
        t = spellings[d['word']]
        c = seen[t]
        for x in d.get('senses') or []:
            lemmas = [key(str(r.get('word', ''))) for r in (x.get('form_of') or []) + (x.get('alt_of') or [])]
            if offensive_sense(x)[0] or any(m in english for m in lemmas):
                c[1] += 1
            elif x.get('glosses'):
                c[0] += 1
                if lemmas:
                    forms.append((t, lemmas))
for t, lemmas in forms:
    if any(m in foul for m in lemmas):
        seen[t][1] += 1
found = {i: ['en'] for t, (o, s) in seen.items() if o and not s for i in want[t]}
with open(os.path.join(ROOT, 'data', 'english-ordinary.json'), 'w', encoding='utf-8') as out:
    json.dump({'what': 'entries of other languages that are a common English word with no offensive sense '
                       'in English (FrequencyWords, Wiktionary): ordinary in English',
               'entries': dict(sorted(found.items()))}, out, ensure_ascii=False, indent=0)
    out.write('\n')
print(len(found), 'entries of', len(want), 'candidates are a plain English word')
