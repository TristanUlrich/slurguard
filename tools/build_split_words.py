"""Ordinary words that are a piece of an entry, for the "split-word" reading in text mode.

In a message, two neighbouring words are also read glued together, to catch a slur cut by a
space. Two ordinary words often glue into an entry ("in dogs", "white skin", "hot not"): that
reading is not tried when both pieces are ordinary words of the entry's language. This tool
writes the ordinary words of three letters or more that are a piece of an entry (the start or
the end of its bare form); tools/build_data.py adds the closed list of shorter function words
and leaves out any piece that is itself an active slur of that language.

    python3 tools/build_data.py            # first: this tool reads the built entries
    python3 tools/build_split_words.py     # writes data/sources/split-words.json
    python3 tools/build_data.py            # again, to use it

An ordinary word here: a Wiktionary word of that language with a sense that is not offensive,
or an inflection of one (dogs), written in lower case (no proper names, no abbreviations such
as "Jun"), letters only once accents are removed. It reads the vocabulary list that
tools/build_wiktionary.py caches (bench/data/raw/kaikki/pass2-vocabulary.tsv.gz).
Source: Wiktionary (CC BY-SA 4.0), extracted by Kaikki.org / wiktextract (Tatu Ylonen).
"""
import gzip
import json
import os
import re
import sys
import unicodedata
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
VOCABULARY = os.environ.get('VOCABULARY') or os.path.join(ROOT, 'bench', 'data', 'raw', 'kaikki', 'pass2-vocabulary.tsv.gz')
DATA = os.path.join(ROOT, 'js', 'data')
OUT = os.path.join(ROOT, 'data', 'sources', 'split-words.json')
LETTERS = re.compile('[a-z]+')


def main():
    if not os.path.exists(VOCABULARY):
        sys.exit('missing %s: run tools/build_wiktionary.py once (it caches the vocabulary there)' % VOCABULARY)
    core = json.load(open(os.path.join(DATA, 'core.json'), encoding='utf-8'))
    entries = list(core['entries'])
    for lang in core['packs']:
        entries += json.load(open(os.path.join(DATA, 'packs', lang + '.json'), encoding='utf-8'))['entries']
    need = defaultdict(set)
    for e in entries:
        b = e['_k'][0]
        if e.get('match') not in ('anywhere', 'word') or not 3 <= len(b) <= 24 or not LETTERS.fullmatch(b):
            continue
        for k in range(1, len(b)):
            for piece in (b[:k], b[k:]):
                if len(piece) >= 3:
                    need[e.get('lang') or 'en'].add(piece)
    found = defaultdict(set)
    with gzip.open(VOCABULARY, 'rt', encoding='utf-8') as f:
        for line in f:
            code, word, kind = line.rstrip('\n').split('\t')
            if code not in need or kind == 'name' or word != word.lower():
                continue
            k = ''.join(c for c in unicodedata.normalize('NFD', word) if not unicodedata.combining(c))
            if len(k) >= 3 and k in need[code] and LETTERS.fullmatch(k):
                found[code].add(k)
    out = {
        'what': 'Ordinary words (three letters or more) that are the start or the end of an entry, by language. '
                'Written by tools/build_split_words.py; read by tools/build_data.py for the split-word reading.',
        'source': 'Wiktionary (CC BY-SA 4.0), extracted by Kaikki.org / wiktextract',
        'words': {lang: sorted(ws) for lang, ws in sorted(found.items())},
    }
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=0, sort_keys=False)
        f.write('\n')
    print(sum(len(v) for v in found.values()), 'words in', len(found), 'languages ->', OUT)


if __name__ == '__main__':
    main()
