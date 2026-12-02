"""The false-positive finder: for each entry in the list, finds the real words, names and
places that contain it, and derives exceptions from them.

    python3 tools/find_false_positives.py   # writes data/exceptions-proposed.json,
                                            # data/collisions-names.json and docs/false-positives.md

It only PROPOSES. What really goes in is decided by a human in data/exceptions.json
("accepted" and "rejected", with the reason).

It NEVER learns from the names used for measuring (US census, INSEE, cities above 15,000
inhabitants, sigpwned): otherwise the benchmark would just prove itself right. Its sources
are separate:
  - the 1934 Webster dictionary (/usr/share/dict/web2, public domain), 235,976 words;
  - GeoNames cities of 500 to 15,000 inhabitants (CC BY 4.0), usual name and ASCII name;
  - Wikidata family names in their original script (CC0);
  - Wikidata first names (CC0).

Rules for proposing an exception (a whole word that contains the entry):
  - the entry must be an "anywhere" entry ("word" entries do not need any: a word that
    contains them does not trigger them);
  - a word that STARTS with the entry followed by an ordinary suffix (s, er, ish, y...) is a
    derived form of the slur, never an exception;
  - from the dictionary, only words where the entry is not at the start are taken;
  - a word identical to the entry is never an exception.
Every proposed exception is written to the report, to be reviewed by a human.
"""
import csv
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'python'))
import slurguard
from slurguard import _bare_term, _fold_runs, _BASE

LEARNING = os.path.join(ROOT, 'bench', 'data', 'raw', 'learning')
SUFFIXES = {'', 's', 'es', 'er', 'ers', 'ish', 'y', 'ie', 'ies', 'a', 'o', 'z', 'dom', 'hood', 'ry', 'ism'}


def clean_lines(path):
    """The lines of a Wikidata CSV, without the header or the error trace of a timeout."""
    out = []
    with open(path, encoding='utf-8', errors='replace') as f:
        next(f, None)
        for line in f:
            line = line.strip().strip('"')
            if not line or line.startswith('\tat ') or 'Exception' in line or 'java.' in line:
                continue
            out.append(line)
    return out


def corpora():
    yield 'dictionary', [w.strip() for w in open('/usr/share/dict/web2', encoding='utf-8') if w.strip()]
    cities = []
    with open(os.path.join(LEARNING, 'cities500.txt'), encoding='utf-8') as f:
        for line in f:
            x = line.split('\t')
            if int(x[14] or 0) < 15000:              # the large cities are used for measuring
                cities.extend(v for v in (x[1], x[2]) if v)
    yield 'small cities', sorted(set(cities))
    yield 'Wikidata surnames', sorted(set(clean_lines(os.path.join(LEARNING, 'wd-noms-0.csv'))))
    yield 'Wikidata first names', sorted(set(clean_lines(os.path.join(LEARNING, 'wikidata-prenoms.csv'))))


def source_ids():
    """Built data carries opaque ids (tools/build_data.py): map them back to the ids of the sources,
    so that a decision names the entry the way data/exceptions.json does."""
    import hashlib
    ids = []
    for name in ('wiktionary.json', 'dsojevic.json'):
        path = os.path.join(ROOT, 'data', 'sources', name)
        if os.path.exists(path):
            ids += [(e['id'], e.get('lang')) for e in json.load(open(path, encoding='utf-8'))['entries']]
    sf = json.load(open(os.path.join(ROOT, 'data', 'sources', 'sixfingers.json'), encoding='utf-8'))
    ids += [(x['id'], x.get('lang', '')) for k in ('banned', 'script', 'codes') for x in sf.get(k, [])]
    ids += [(x['id'], 'ru') for x in sf.get('script', [])] + [(x['id'], x.get('lang', 'de')) for x in sf.get('codes', [])]
    out = {}
    for i, lang in ids:
        out['%s.%s.%s' % (i.split('.')[0], lang or 'mul', hashlib.sha1(i.encode('utf-8')).hexdigest()[:10])] = i
    return out


def word_around(text, a, b):
    """The whole word of the text that contains the span [a, b)."""
    while a > 0 and text[a - 1].isalnum():
        a -= 1
    while b < len(text) and text[b].isalnum():
        b += 1
    return text[a:b]


def main():
    # the widest preset, without personal data: those are not words of the list
    guard = slurguard.create_guard('kids', categories={'personal-data': 'allow'})
    entries = {e['id']: e for e in guard.list(with_terms=True)}
    proposed = defaultdict(dict)         # id -> {word: source}
    collisions = defaultdict(dict)       # id -> {name identical to the entry: source}
    refused = defaultdict(list)          # id -> [(text, source)]
    total = 0
    for source, texts in corpora():
        n = 0
        for t in texts:
            r = guard.explain(t)
            if r['verdict'] == 'allow':
                continue
            n += 1
            for m in r['matches']:
                e = entries.get(m['id'])
                if e is None:
                    continue
                refused[m['id']].append((t, source))
                word = word_around(t, m['start'], m['end'])
                b = _bare_term(word, _BASE)
                be = _bare_term(e['term'], _BASE)
                if b and b == be and source != 'dictionary':
                    collisions[m['id']].setdefault(t, source)      # a real name that IS the entry
                if e.get('match', 'anywhere') != 'anywhere':
                    continue
                if not b or b == be:
                    continue
                fb, fe = _fold_runs({'s': b, 'at': []})['s'], _fold_runs({'s': be, 'at': []})['s']
                if b.startswith(be) or fb.startswith(fe):
                    rest = b[len(be):] if b.startswith(be) else fb[len(fe):]
                    if source == 'dictionary' or (rest and rest in SUFFIXES):
                        continue                 # a derived form of the slur, not a name
                proposed[m['id']].setdefault(b, source)
        total += len(texts)
        print('%-18s %7d texts, %5d refused or held before exceptions' % (source, len(texts), n))

    back = source_ids()
    proposed = {back.get(k, k): v for k, v in proposed.items()}
    collisions = defaultdict(dict, {back.get(k, k): v for k, v in collisions.items()})
    json.dump({k: sorted(v) for k, v in sorted(proposed.items())},
              open(os.path.join(ROOT, 'data', 'exceptions-proposed.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    # a collision found once is kept: an entry that has become ambiguous is no longer seen
    # afterwards, and rewriting the list without it would reactivate it (defect found on 2 December 2026)
    collisions_path = os.path.join(ROOT, 'data', 'collisions-names.json')
    previous = json.load(open(collisions_path, encoding='utf-8')) if os.path.exists(collisions_path) else {}
    for k, v in previous.items():
        for x in v:
            collisions[k].setdefault(x, 'previous run')
    json.dump({k: sorted(v) for k, v in sorted(collisions.items())},
              open(collisions_path, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    L = ['# The false-positive finder', '',
         'Produced by `tools/find_false_positives.py`. Learning sources, never the benchmark ones: '
         '1934 Webster dictionary, GeoNames small cities, Wikidata surnames and first names. '
         '%d texts run through the `kids` preset (the widest).' % total, '',
         '## Proposed exceptions (to review)', '',
         'An exception is a whole word that contains an "anywhere" entry without being a slur. '
         'It only excuses that word written in full, never the slur on its own.', '',
         '| entry | exceptions | sources |', '|---|---|---|']
    for i, words in sorted(proposed.items()):
        L.append('| `%s` | %s | %s |' % (i, ', '.join(sorted(words)), ', '.join(sorted(set(words.values())))))
    L += ['', '## What each entry catches in these sources', '',
          'Entries of type "word" receive no exception: when they catch a real name, '
          'the name IS the word (Coon, Dyke). These are the collisions that the presets settle.', '',
          '| entry | type | texts caught | examples |', '|---|---|---|---|']
    for i, lst in sorted(refused.items(), key=lambda kv: -len(kv[1])):
        e = entries.get(i, {})
        ex = ', '.join(sorted({t for t, _ in lst})[:8])
        L.append('| `%s` | %s | %d | %s |' % (i, e.get('match', ''), len(lst), ex))
    open(os.path.join(ROOT, 'docs', 'false-positives.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print(sum(len(v) for v in proposed.values()), 'exceptions proposed for', len(proposed), 'entries;',
          len(collisions), 'entries identical to a real name')


if __name__ == '__main__':
    main()
