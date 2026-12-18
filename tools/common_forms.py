"""Find the dictionary entries "slur first" that are also a form of one of the commonest words.

    python3 tools/common_forms.py bench/data/raw/learning
    # writes data/common-forms.json (about 15 minutes: one pass over the Wiktionary dump)

Why: an entry whose offensive sense comes first in Wiktionary (data/primary-senses.json) stays awake
once its language is declared, even when its ordinary sense lives on another record. "cans" (breasts)
is first of all the plural of "can", the 34th word of English subtitles: "cans of beer" was masked.
An entry is listed when a sense of the same word, in the same language, is a plain form of a lemma
among the 1,000 commonest words of that language (FrequencyWords, OpenSubtitles 2018, CC BY-SA 4.0),
when no record of that lemma has an offensive sense (or the vocabulary holds it mostly innocent: can,
ball), when the form is no diminutive (mujerzuela, rarito), and when the word itself is among the 50,000
commonest, and when it is a mild word that hates no group (severity 2 or less). build_data.py then
makes it polysemous, like an ordinary word.
"""
import gzip
import json
import os
import sys
import unicodedata
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from build_wiktionary import SRC, offensive_sense  # noqa: E402

TOP_LEMMA = 1000
key = lambda s: unicodedata.normalize('NFC', s).strip().lower()
L = sys.argv[1]
rank = {}
for f in os.listdir(os.path.join(L, 'freq')):
    code = f.split('_')[0]
    r = {}
    for i, line in enumerate(open(os.path.join(L, 'freq', f), encoding='utf-8')):
        w = key(line.split(' ')[0])
        if w and w not in r:
            r[w] = i + 1
    rank[code] = r
primary = set(json.load(open(os.path.join(ROOT, 'data', 'primary-senses.json'), encoding='utf-8')))
entries = json.load(open(os.path.join(ROOT, 'data', 'sources', 'wiktionary.json'), encoding='utf-8'))['entries']
# only a mild word that hates no group (severity 2 or less): chienne, a female dog, is first a slur on women
HATE = {'racism', 'antisemitism', 'religious', 'homophobia', 'transphobia', 'ableism', 'misogyny',
        'extremism', 'incitement', 'hate'}     # the hateful categories of the engines (HATE_CODE)
want = {(e['lang'], e['term']): e['id'] for e in entries
        if e['id'] in primary and ' ' not in e['term'] and e.get('severity', 4) <= 2 and e['category'] not in HATE and e['lang'] in rank and key(e['term']) in rank[e['lang']]}
words = {w for _, w in want}
top = {(c, w) for c, r in rank.items() for w, n in r.items() if n <= TOP_LEMMA}
top_words = {w for _, w in top}

lemmas = defaultdict(set)     # entry id -> lemmas of the plain forms on its other records
foul = set()                  # (lang, lemma) with an offensive sense somewhere
with gzip.open(SRC, 'rt', encoding='utf-8') as f:
    for line in f:
        i = line.find('"word": ')
        if i < 0:
            continue
        try:
            w = json.loads(line[i + 8:line.find('", ', i) + 1])
        except ValueError:
            w = None
        if w is not None and w not in words and key(w) not in top_words:
            continue
        d = json.loads(line)
        code, word = d.get('lang_code', ''), d.get('word', '')
        senses = d.get('senses') or []
        if (code, key(word)) in top and any(offensive_sense(x)[0] for x in senses):
            foul.add((code, key(word)))
        k = (code, word)
        if k not in want:
            continue
        for x in senses:
            # a diminutive or an augmentative is where the contempt lives (mujerzuela, rarito)
            if offensive_sense(x)[0] or {'diminutive', 'augmentative', 'endearing'} & set(x.get('tags') or ()):
                continue
            for r in x.get('form_of') or []:
                m = key(str(r.get('word', '')))
                if (code, m) in top and m != key(word):
                    lemmas[want[k]].add((code, m))
# a lemma whose offensive sense the vocabulary already judges a minor one (can, ball: polysemous,
# not a slur first) does not make its forms offensive
innocent = {(e['lang'], key(e['term'])) for e in entries if e['id'] not in primary
            and (e.get('polysemous') or 'also has an ordinary sense' in e.get('collides_with', ''))}
found = sorted(i for i, ms in lemmas.items() if any(m not in foul or m in innocent for m in ms))
with open(os.path.join(ROOT, 'data', 'common-forms.json'), 'w', encoding='utf-8') as out:
    json.dump(found, out, ensure_ascii=False, indent=0)
    out.write('\n')
print(len(found), 'entries of', len(want), 'are also a form of a common, innocent word:',
      ', '.join(sorted({w for (l, w), i in want.items() if i in found})[:80]))
