"""Writes data/name-words.json: the contextual words (requires_locale) that are, written as they are, a
person's name or a place in the learning sources. Such a word wakes only where the project declares
its language, never on a guess from the words of a message (engine: guessLocale, name_word).

    python3 tools/build_data.py && python3 tools/name_words.py bench/data/raw/learning && python3 tools/build_data.py

Learning sources: Wikidata surnames and first names (CC0), GeoNames places of 15,000 people or more
(CC BY 4.0). A phrase of several words is never a name here: it matches only as a whole."""
import glob, json, os, sys, unicodedata

key = lambda s: unicodedata.normalize('NFC', s).strip().lower()
L = sys.argv[1]
names = set()
# such a word stays asleep on a guess only when it is written with a capital, as a name is (Robert);
# written in small letters (ficken, chier: surnames too, somewhere) it is the word
for f in ['wd-noms-0.csv', 'wd-noms-250000.csv', 'wd-noms-500000.csv', 'wikidata-noms.csv', 'wikidata-prenoms.csv']:
    p = os.path.join(L, f)
    if os.path.exists(p):
        for line in open(p, encoding='utf-8'):
            names.add(key(line.split(',')[0]))
for line in open(os.path.join(L, 'cities500.txt'), encoding='utf-8'):
    c = line.split('\t')
    # a known place only (15,000 people or more): a hamlet named Ficken is no reason to keep a swear asleep
    if len(c) > 14 and c[14].strip().isdigit() and int(c[14]) >= 15000:
        names.add(key(c[1])); names.add(key(c[2]))
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = set()
for f in [os.path.join(root, 'js/data/core.json')] + glob.glob(os.path.join(root, 'js/data/packs/*.json')):
    d = json.load(open(f, encoding='utf-8'))
    for e in (d['entries'] if isinstance(d, dict) else d):
        t = key(str(e.get('term', '')))
        if (e.get('requires_locale') or e.get('ambiguous')) and ' ' not in t and t in names:
            out.add(t)
json.dump({'what': 'contextual words that are a real name or a place in the learning sources, written as they are',
           'words': sorted(out)}, open(os.path.join(root, 'data/name-words.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(out), 'name words')
