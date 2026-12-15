"""Writes data/own-common.json: the dictionary slurs that also have an ordinary sense in their own
language (or are spelled like a form of an ordinary word there) and are among the 10,000 commonest
words of that language, read under another code of its family (Serbo-Croatian as Croatian, Serbian
or Bosnian, Bokmal and Nynorsk as Norwegian, an Arabic dialect as Arabic). Such a word is ordinary
there: a project that declares the language lets it through, and a guess from the words of a
message never wakes it (Norwegian "fant", a slur for the Romani, is first the past of "finne", to
find, the 212th word in Norwegian subtitles; Croatian "Židovi" is also "walls", zidovi).

    python3 tools/build_data.py && python3 tools/own_common.py bench/data/raw/learning && python3 tools/build_data.py

A word that is a slur first (its first sense in Wiktionary is the offensive one: sranje, dritt) is
not one of them: data/primary-senses.json. Learning source: FrequencyWords (OpenSubtitles 2018,
CC BY-SA 4.0), the 50,000 commonest words of each language."""
import glob, hashlib, json, os, sys, unicodedata

# the codes a project declares for the language a dictionary files under another one (as in the engine)
FAMILIES = [['sh', 'hr', 'sr', 'bs'], ['no', 'nb', 'nn'], ['fa', 'pes', 'prs'], ['zh', 'cmn'], ['ms', 'zsm'],
            ['ar', 'arz', 'apc', 'ajp', 'ary', 'acm', 'afb', 'aeb', 'ayl', 'arq', 'acw', 'acx', 'acy', 'adf',
             'aec', 'apd', 'ars', 'abv', 'acq', 'auz', 'avl', 'ayh', 'ayn', 'ayp', 'pga', 'shu', 'ssh', 'abh', 'aao']]
FAMILY = {l: f for f in FAMILIES for l in f}
TOP = 10000

key = lambda s: unicodedata.normalize('NFC', s).strip().lower()
L = sys.argv[1]
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# the built data names a dictionary entry by a digest of its source id (tools/build_data.py, opaque)
opaque = lambda i: '%s.%s.%s' % (i.split('.')[0], i.split('.')[1], hashlib.sha1(i.encode('utf-8')).hexdigest()[:10])
primary = {opaque(i) for i in json.load(open(os.path.join(root, 'data/primary-senses.json'), encoding='utf-8'))}
common = {}
for f in glob.glob(os.path.join(L, 'freq', '*_50k.txt')):
    code = os.path.basename(f).split('_')[0]
    words = [line.split(' ')[0] for line in open(f, encoding='utf-8')][:TOP]
    common[code] = {key(w) for w in words if w.strip()}

out = {}
for f in [os.path.join(root, 'js/data/core.json')] + glob.glob(os.path.join(root, 'js/data/packs/*.json')):
    d = json.load(open(f, encoding='utf-8'))
    for e in (d['entries'] if isinstance(d, dict) else d):
        lang, coll = str(e.get('lang') or ''), str(e.get('collides_with') or '')
        if not lang or not e.get('ambiguous') or e['id'] in primary or e.get('form_of') in primary:
            continue
        own = coll.startswith(('an ordinary sense too', 'also has an ordinary sense')) or (lang + ':of:') in coll
        if not own:
            continue
        t = key(str(e.get('term', '')))
        # the words are read without their accents too: Židove (Jews) is zidove (walls) typed plainly
        bare = ''.join(ch for ch in unicodedata.normalize('NFD', t) if not unicodedata.combining(ch))
        # only where a family reads it under another code: a word of its own language's list was already
        # judged by its dictionary (measured: the same rule on every language cost 9 slur sentences)
        hit = sorted(c for c in FAMILY.get(lang, []) if c != lang and (t in common.get(c, ()) or bare in common.get(c, ())))
        if hit:
            out[e['id']] = sorted(set(hit) | {lang})
json.dump({'what': 'slurs with an ordinary sense in their own language, among its 10,000 commonest words '
                   '(FrequencyWords): ordinary there', 'entries': dict(sorted(out.items()))},
          open(os.path.join(root, 'data/own-common.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
by = {}
for i in out:
    by[i.split('.')[1]] = by.get(i.split('.')[1], 0) + 1
print(len(out), 'entries', sorted(by.items(), key=lambda x: -x[1]))
