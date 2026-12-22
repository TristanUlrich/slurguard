"""Writes data/sources/spellings.json: the street spellings of the four commonest English swear words.

    python3 tools/spellings.py bench/data/raw/learning

Why: "fvck", "fck", "fcuk", "fuxk", "phuck", "shiit", "shyt", "bytch", "biotch", "kvnt" were let through
(measured on the test suite of rustrict, an open filter in Rust, 18 December 2026): no list holds them
all, and leetspeak reads digits and symbols, not one letter typed for another. Each word is written
here as spelling rules (ph for f, v for u, a vowel left out, k, q, x or cc for ck...), and every form
the rules give is kept unless it is a real word somewhere: one of the 50,000 commonest words of another
language in FrequencyWords (English subtitles hold the street spellings themselves) (OpenSubtitles 2018, CC BY-SA 4.0), a word of Webster's Second (1934,
public domain), or a place of 15,000 people or more in GeoNames (CC BY 4.0). A form already in the
vocabulary keeps its own entry. Only whole words are read.
"""
import glob
import itertools
import json
import os
import re
import sys
import unicodedata

key = lambda s: unicodedata.normalize('NFC', s).strip().lower()
L = sys.argv[1]
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (word, category, severity, letters in order as choices, endings)
RULES = [
    ('fuck', 'profanity', 4,
     [['f', 'ph'], ['u', 'v', 'uu', ''], ['ck', 'k', 'kk', 'q', 'c', 'cc', 'x', 'xk', 'kc', 'cck', 'xx', 'qq']],
     ['', 'ing', 'in', 'er', 'ers', 'ed', 's', 'en']),
    ('shit', 'profanity', 2,
     [['sh'], ['i', 'ii', 'y', ''], ['t', 'tt']],
     ['', 'y', 's', 'ing', 'ed', 'head', 'hole']),
    ('bitch', 'insult', 2,
     [['b'], ['i', 'y', 'ii', 'ia', 'io'], ['tch', 'ch', 'tsh', 'tc', 'thc', 'tchh']],
     ['', 'es', 's', 'y', 'in', 'ing']),
    ('cunt', 'insult', 3,
     [['c', 'k'], ['u', 'v'], ['nt']],
     ['', 's', 'y']),
    # The gravest hate words of the core, one letter typed for another (21 December 2026): l for i
    # (nlgger), v for u (faggvt), y for i. Leetspeak already reads digits and symbols.
    ('nigger', 'racism', 4,
     [['n'], ['i', 'l', 'ii'], ['gg', 'ggg', 'qq'], ['er', 'ur', 'ar', 'uh']],
     ['', 's', 'z']),
    ('faggot', 'homophobia', 4,
     [['f', 'ph'], ['a'], ['gg', 'g', 'ggg'], ['o', 'u', 'v', 'i', 'e', 'ii'], ['t']],
     ['', 's', 'z']),
    ('kike', 'antisemitism', 4,
     [['k'], ['i', 'l', 'y'], ['k'], ['e']],
     ['', 's', 'z']),
]

# English subtitles hold the street spellings themselves (fking, fuk): for English only the dictionary
# says a word is innocent; the lists of the other languages do (kunt, Dutch "can")
real, webster = set(), set()
for f in glob.glob(os.path.join(L, 'freq', '*_50k.txt')):
    if not os.path.basename(f).startswith('en_'):
        real |= {key(line.split(' ')[0]) for line in open(f, encoding='utf-8')}
if os.path.exists('/usr/share/dict/web2'):
    webster = {key(w) for w in open('/usr/share/dict/web2', encoding='utf-8')}
    real |= webster
for line in open(os.path.join(L, 'cities500.txt'), encoding='utf-8'):
    c = line.split('\t')
    if len(c) > 14 and c[14].strip().isdigit() and int(c[14]) >= 15000:
        real.add(key(c[1]))
        real.add(key(c[2]))
vocabulary = set()
for f in [os.path.join(root, 'js/data/core.json')] + glob.glob(os.path.join(root, 'js/data/packs/*.json')):
    d = json.load(open(f, encoding='utf-8'))
    # an awake entry only (phuck and fuk are asleep in the dictionary, as words of other senses): not the
    # spellings of an earlier run
    vocabulary |= {key(str(e.get('term', ''))) for e in (d['entries'] if isinstance(d, dict) else d)
                   if not str(e['id']).startswith('spell.') and not e.get('polysemous') and not e.get('requires_locale')}

folded = {re.sub(r'(.)\1+', r'\1', v) for v in vocabulary}
out, dropped = [], []
for word, cat, sev, parts, ends in RULES:
    seen = set()
    for pick in itertools.product(*parts):
        for end in ends:
            w = ''.join(pick) + end
            if w in seen or len(w) < 3:
                continue
            seen.add(w)
            # a form with its vowel left out reads like an abbreviation (fks, fcs, fxed): only with a k
            # sound kept whole (fck, fking, fkin) and a spoken ending
            if pick[1] == '' and (pick[-1] not in ('ck', 'k', 'kk', 't') or end not in ('', 'ing', 'in', 'er', 'ed', 'y', 'head', 'hole')):
                continue
            # doubled letters are read as one in a word of the vocabulary (fuucking is fucking already)
            if w in vocabulary or re.sub(r'(.)\1+', r'\1', w) in folded:
                continue
            # a real word, or a real word with an ending (faxs, beaching: the lists hold few inflections)
            stems = {w[:-len(x)] + y for x in ('ing', 'in', 'ed', 'er', 'ers', 'es', 's', 'y', 'en') if w.endswith(x) for y in ('', 'e')}
            if w in real or stems & webster:
                dropped.append(w)
                continue
            out.append({'id': 'spell.en.%s' % w, 'term': w, 'lang': 'en', 'category': cat, 'severity': sev,
                        'match': 'word', 'meaning': 'a street spelling of "%s"' % (word + end if end else word)})
json.dump({'what': 'street spellings of the commonest English swear words, from spelling rules (tools/spellings.py); '
                   'a form that is a real word somewhere (FrequencyWords, Webster, GeoNames) is left out',
           'license': 'CC BY-SA 4.0, like the rest of the data',
           'source': 'slurguard (spelling rules, 18 December 2026)',
           'entries': out},
          open(os.path.join(root, 'data/sources/spellings.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(out), 'spellings,', len(dropped), 'left out as real words:', ' '.join(sorted(dropped)))
