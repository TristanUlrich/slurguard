"""Writes data/real-words.json: the real words that disguise readings turn into an entry.

Letters that run together on screen (rn for m, cl for d, vv for w) and a phrase glued into one
word are read to catch a disguised slur. Some real words fall on an entry that way: "click" and
"clicking" read "dick" and "dicking", "cling" reads "ding", "doubled" is the phrase "double D"
glued, "entities" holds "titties" with its doubled letters squeezed. A real word typed as it is spelled is no disguise: it becomes an exception of the entry it
falls on, and the engine does not read it so (measured on Civil Comments, 17 December 2026: 58
innocent comments of 24,907 held by these words alone).

    python3 tools/build_data.py && python3 tools/real_words.py bench/data/raw/learning && python3 tools/build_data.py

A real word: one of the 50,000 commonest words of a language in FrequencyWords (OpenSubtitles 2018,
CC BY-SA 4.0), or of Webster's Second International (1934, public domain, /usr/share/dict/web2),
written in letters a to z. A phrase glued is only compared with the words of Webster's."""
import glob, json, os, re, sys

L = sys.argv[1]
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lists, webster = {}, set()
for f in glob.glob(os.path.join(L, 'freq', '*_50k.txt')):
    code = os.path.basename(f).split('_')[0]
    lists[code] = {w for w in (line.split(' ')[0].strip().lower() for line in open(f, encoding='utf-8')) if re.fullmatch(r'[a-z]{3,24}', w)}
WEB2 = '/usr/share/dict/web2'
if os.path.exists(WEB2):
    webster = {w for w in (x.strip() for x in open(WEB2, encoding='utf-8')) if re.fullmatch(r'[a-z]{3,24}', w)}
    lists['en'] = lists.get('en', set()) | webster
every = set().union(*lists.values())


def run_together(w):
    """As the engine reads it (js/src/engine.mjs, letters-run-together)."""
    out, k = '', 0
    while k < len(w):
        two = w[k:k + 2]
        one = {'rn': 'm', 'cl': 'd', 'vv': 'w'}.get(two)
        if one:
            out += one
            k += 2
        else:
            out += w[k]
            k += 1
    return out


entries = []
for f in [os.path.join(root, 'js/data/core.json')] + glob.glob(os.path.join(root, 'js/data/packs/*.json')):
    d = json.load(open(f, encoding='utf-8'))
    entries += d['entries'] if isinstance(d, dict) else d
by_bare = {}
for e in entries:
    by_bare.setdefault(e['_k'][0], []).append(e)

out = {}
for w in sorted(every):
    if not re.search('rn|cl|vv', w):
        continue
    r = run_together(w)
    if len(r) < 4 or r == w:
        continue
    if any(x.get('match') != 'phrase' for x in by_bare.get(w, [])):
        continue     # a word of the vocabulary itself
    for e in by_bare.get(r, []):
        out.setdefault(e['id'], set()).add(w)
# Doubled letters squeezed: an entry searched inside words is also sought with its doubles made single
# (titties as tities, for "tittties" or "tities"). A real word that holds the squeezed form but not the
# entry itself (entities, quantities, utilities) is no disguise either.
vocabulary = {e['_k'][0] for e in entries} | {e['_k'][1] for e in entries}
for e in entries:
    b, f = e['_k'][0], e['_k'][1]
    if e.get('match') != 'anywhere' or e.get('nofold') or f == b or len(f) < 4 or not re.fullmatch('[a-z]+', b):
        continue
    for w in every:
        if f in w and b not in w and w not in vocabulary:
            out.setdefault(e['id'], set()).add(w)
# A phrase glued is excused only when it holds no word of the vocabulary (sonofabitch holds bitch,
# smartass ass, damnit damn: those glued are the insult itself), and only when written in plain letters
# a to z (bố nó glued without its accents, bono, is how the insult is typed in Vietnamese)
words_of = {}
for e in entries:
    if e.get('match') in ('word', 'anywhere') and not e.get('polysemous') and len(e['_k'][0]) >= 3:
        words_of.setdefault(str(e.get('lang') or 'en'), set()).add(e['_k'][0])
for e in entries:
    b, lang = e['_k'][0], str(e.get('lang') or 'en')
    # a phrase glued: a word of Webster's only (the subtitles list the insults typed glued too: faenmeg)
    if e.get('match') != 'phrase' or b not in webster:
        continue
    if any(ch.isalpha() and not ('a' <= ch.lower() <= 'z') for ch in e['term']):
        continue
    if any(w in b for w in words_of.get(lang, ())):
        continue
    out.setdefault(e['id'], set()).add(b)
# A whole-word entry glued to a word people put in front or behind (thebitch, dogboy) is read too: an
# English word that is spelled so is no disguise ("thefts" is not "the fts", "uranus" not "ur anus")
core = json.load(open(os.path.join(root, 'js/data/core.json'), encoding='utf-8'))
english = lists.get('en', set())
for e in entries:
    b = e['_k'][0]
    if e.get('match') != 'word' or len(b) < 3 or not re.fullmatch('[a-z]+', b):
        continue
    for h in [''] + core['glue']:
        for t in [''] + core['glue_end']:
            w = h + b + t
            if (h or t) and w in english and w not in vocabulary:
                out.setdefault(e['id'], set()).add(w)
json.dump({'what': 'real words that the letters-run-together reading, or a phrase glued, turns into the entry '
                   '(FrequencyWords, Webster): exceptions of that entry',
           'entries': {k: sorted(v) for k, v in sorted(out.items())}},
          open(os.path.join(root, 'data/real-words.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(out), 'entries,', sum(len(v) for v in out.values()), 'words')
