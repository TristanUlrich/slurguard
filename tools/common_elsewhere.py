"""Writes data/common-elsewhere.json: entries spelled like one of the commonest words of another language.

A message whose language the project declares is read in that language. A word of another language's
list that is spelled, accents aside, like one of the TOP commonest words of the declared language is
that word: Polish "żeby" (so that) is no Hindi "zeby", Dutch "lach" (laugh) no Russian slur. Such an entry
becomes ordinary in that language (the engine's ordinary_in): declared there, it lets the word through;
everywhere else nothing changes.

Left out: a language that has an entry of its own spelled the same (its own sense is the offensive
one), the languages of the entry's family (FAMILIES, as in the engine), and a word listed in two
languages or more, or in English: an insult shared across languages (puta, idiota) or borrowed by the
subtitles of every language (fuck).

    python3 tools/build_data.py && python3 tools/common_elsewhere.py bench/data/raw/learning && python3 tools/build_data.py

Learning source: FrequencyWords (OpenSubtitles 2018, CC BY-SA 4.0)."""
import glob, json, os, sys, unicodedata

TOP = 2000
FAMILIES = [['sh', 'hr', 'sr', 'bs'], ['no', 'nb', 'nn'], ['fa', 'pes', 'prs'], ['zh', 'cmn'], ['ms', 'zsm', 'id']]
FAMILY = {l: set(f) for f in FAMILIES for l in f}
L = sys.argv[1]
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fold(s):
    s = unicodedata.normalize('NFKD', unicodedata.normalize('NFC', s).lower().replace('ł', 'l').replace('ø', 'o').replace('đ', 'd'))
    return ''.join(ch for ch in s if not unicodedata.combining(ch)).strip()


common = {}
for f in glob.glob(os.path.join(L, 'freq', '*_50k.txt')):
    code = os.path.basename(f).split('_')[0]
    if code == 'zh':
        continue
    words = []
    for line in open(f, encoding='utf-8'):
        w = line.split(' ')[0].strip()
        if w:
            words.append(w)
        if len(words) >= TOP:
            break
    common[code] = {fold(w) for w in words if len(fold(w)) >= 3}

entries = []
for f in [os.path.join(root, 'js/data/core.json')] + glob.glob(os.path.join(root, 'js/data/packs/*.json')):
    d = json.load(open(f, encoding='utf-8'))
    entries += d['entries'] if isinstance(d, dict) else d
own = {}
for e in entries:
    own.setdefault(fold(str(e.get('term', ''))), set()).add(str(e.get('lang') or ''))

out = {}
for e in entries:
    if e.get('match') not in ('word', 'anywhere') or ' ' in str(e.get('term', '')):
        continue
    t, lang = fold(str(e.get('term', ''))), str(e.get('lang') or '')
    # a word in the lists of two languages or more, or of English, is offensive across languages (puta,
    # idiota, bastard; fuck and shit are borrowed by the subtitles of every language): never ordinary
    if len(t) < 3 or len(own.get(t, ())) >= 2 or 'en' in own.get(t, ()):
        continue
    for code, words in common.items():
        if code == lang or code in FAMILY.get(lang, ()) or t not in words:
            continue
        if code in own.get(t, ()) or FAMILY.get(code, set()) & own.get(t, set()):
            continue
        if code in (e.get('ordinary_in') or []):
            continue
        out.setdefault(e['id'], []).append(code)
json.dump({'what': 'entries spelled like one of the %d commonest words of another language: ordinary there '
                   '(FrequencyWords)' % TOP, 'entries': {k: sorted(v) for k, v in sorted(out.items())}},
          open(os.path.join(root, 'data/common-elsewhere.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(out), 'entries,', sum(len(v) for v in out.values()), 'languages where they are ordinary')
