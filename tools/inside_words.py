"""Writes data/inside-words.json: strong words read inside other words, and the real words that excuse them.

A whole-word entry is caught alone or glued to a known word (thebitch, motherfucking), but not inside a
word nobody listed: "cyberfucked", "camslut", "assfukka", "clitfuck" went through. No list holds every
compound people make up, so the rule is turned around: a strong word that hides inside few real words is
sought anywhere, and every real word that holds it becomes an exception of the entry (the way "snigger"
and "Niger" excuse the slur).

Read anywhere: an entry matched as a whole word, in plain letters a to z, four letters or more, of
severity 3 or 4 in a hateful category, an insult or profanity, never in doubt (no other sense, no
collision, no language restriction). It is left a whole word when more than LIMIT real words hold it:
a word that common inside others ("anal" in analysis, "homo" in homogeneous) would only be noise.

A real word: one of the 50,000 commonest words of a language (FrequencyWords, OpenSubtitles 2018,
CC BY-SA 4.0), a word of Webster's Second International (1934, public domain), a place of GeoNames
cities500 (CC BY 4.0, every name and alternate name), a family name or first name of Wikidata (CC0),
written in letters a to z once accents are dropped. The words of the vocabulary are never exceptions.

    python3 tools/build_data.py && python3 tools/inside_words.py bench/data/raw/learning && python3 tools/build_data.py
"""
import csv, glob, json, os, re, sys, unicodedata

LIMIT = 40
PACK_MIN = int(os.environ.get('PACK_MIN', 6))      # a word of a language pack: this long at least, and severity 4
STRONG = {'racism', 'antisemitism', 'religious', 'homophobia', 'transphobia', 'ableism', 'misogyny',
          'extremism', 'incitement', 'hate', 'insult', 'profanity', 'sexual'}
L = sys.argv[1]
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def plain(s):
    s = unicodedata.normalize('NFKD', s.lower())
    return ''.join(ch for ch in s if not unicodedata.combining(ch))


real = set()
for f in glob.glob(os.path.join(L, 'freq', '*_50k.txt')):
    real |= {plain(line.split(' ')[0].strip()) for line in open(f, encoding='utf-8')}
if os.path.exists('/usr/share/dict/web2'):
    real |= {x.strip().lower() for x in open('/usr/share/dict/web2', encoding='utf-8')}
with open(os.path.join(L, 'cities500.txt'), encoding='utf-8') as f:
    for line in f:
        c = line.split('\t')
        for n in [c[1], c[2]] + c[3].split(','):
            real |= set(re.findall('[a-z]+', plain(n)))
for f in glob.glob(os.path.join(L, 'w*-noms*.csv')) + glob.glob(os.path.join(L, 'wikidata-prenoms.csv')):
    with open(f, encoding='utf-8') as fh:
        for row in csv.reader(fh):
            if row:
                real |= set(re.findall('[a-z]+', plain(row[0])))
real = {w for w in real if re.fullmatch('[a-z]{4,30}', w)}
# the commonest words of the subtitles hold the swear words themselves (motherfuckers, fucket): a word
# found only there is a real word when the strong word is not at its start or end, and what is left
# around it is no word of English (Webster) either
webster = {x.strip().lower() for x in open('/usr/share/dict/web2', encoding='utf-8')} if os.path.exists('/usr/share/dict/web2') else set()
proper = set()          # places and names: always real (Scunthorpe)
with open(os.path.join(L, 'cities500.txt'), encoding='utf-8') as f:
    for line in f:
        c = line.split('\t')
        for n in [c[1], c[2]] + c[3].split(','):
            proper |= set(re.findall('[a-z]+', plain(n)))
for f in glob.glob(os.path.join(L, 'w*-noms*.csv')) + glob.glob(os.path.join(L, 'wikidata-prenoms.csv')):
    with open(f, encoding='utf-8') as fh:
        for row in csv.reader(fh):
            if row:
                proper |= set(re.findall('[a-z]+', plain(row[0])))


def spoken_only(w, b):
    if w in webster or w in proper:
        return False
    if w.startswith(b) or w.endswith(b):
        return True
    a, _, z = w.partition(b)
    return (len(a) >= 3 and a in webster) or (len(z) >= 3 and z in webster)

entries = []
for f in [os.path.join(root, 'js/data/core.json')] + glob.glob(os.path.join(root, 'js/data/packs/*.json')):
    d = json.load(open(f, encoding='utf-8'))
    entries += d['entries'] if isinstance(d, dict) else d
vocabulary = {e['_k'][0] for e in entries} | {e['_k'][1] for e in entries}

# the core vocabulary, and only the longest, strongest words of the packs: the language packs hold words of compounding languages (German, Dutch,
# Swedish) that sit inside ordinary compounds (Transmenschen, discapacitados), measured 18 December 2026
core_ids = {e['id'] for e in json.load(open(os.path.join(root, 'js/data/core.json'), encoding='utf-8'))['entries']}
cand = {}
for e in entries:
    if e['id'] not in core_ids and (len(e['_k'][0]) < PACK_MIN or (e.get('severity') or 0) < 4):
        continue
    b = e['_k'][0]
    if e.get('match') != 'word' or not re.fullmatch('[a-z]{4,}', b) or (e.get('severity') or 0) < 3:
        continue
    if e.get('category') not in STRONG:
        continue
    if any(e.get(k) for k in ('ambiguous', 'polysemous', 'requires_locale', 'ordinary_in', 'name_word',
                              'collides_with', 'held', 'names_only', 'accents_needed')):
        continue
    cand.setdefault(b, []).append(e['id'])
# Webster's lists stems, not their endings: its words with the regular English endings are real too
# (jig, jigging; tinker, tinkered), the final consonant doubled or the final e dropped as English does
def endings(w):
    out = set()
    for t in ('s', 'es', 'ed', 'ing', 'er', 'ers', 'ings'):
        out.add(w + t)
        if w.endswith('e') and t[0] in 'ei':
            out.add(w[:-1] + t)
        if len(w) >= 3 and w[-1] in 'bdgklmnprtz' and w[-2] in 'aeiou' and w[-3] not in 'aeiou' and t[0] in 'ei':
            out.add(w + w[-1] + t)
    return out


inflected = set()
for w in webster:
    if re.fullmatch('[a-z]{3,}', w):
        inflected |= endings(w)
for w in list(inflected):
    for p in ('re', 'un'):
        if p + w[:len(w)] and (p + w[:-3] in webster or p + w[:-2] in webster or p + w[:-1] in webster):
            inflected.add(p + w)
real |= {w for w in inflected if len(w) <= 30}
webster |= inflected
# each real word looks up its pieces once (a scan of every word per entry takes hours)
holders = {b: set() for b in cand}
longest = max(map(len, cand)) if cand else 0
for w in real:
    if w in vocabulary:
        continue
    n = len(w)
    for i in range(n - 3):
        for j in range(i + 4, min(n, i + longest) + 1):
            if w[i:j] in holders and w != w[i:j] and not spoken_only(w, w[i:j]):
                holders[w[i:j]].add(w)
# ...and the words two common English words make glued together (saltwater, smartwatch hold twat): a
# strong word that forms across that seam in many pairs stays a whole word
en = [line.split(' ')[0].strip().lower() for line in open(os.path.join(L, 'freq', 'en_50k.txt'), encoding='utf-8')]
common = [w for w in en[300:20000] if re.fullmatch('[a-z]{3,}', w)]
ends_with, starts_with = {}, {}
for w in common:
    for k in range(1, 4):
        ends_with.setdefault(w[-k:], 0)
        ends_with[w[-k:]] += 1
        starts_with.setdefault(w[:k + 1], 0)
for w in common:
    for k in range(2, 8):
        if len(w) >= k:
            starts_with[w[:k]] = starts_with.get(w[:k], 0) + 1
seams = {}
for b in cand:
    seams[b] = sum(ends_with.get(b[:k], 0) * starts_with.get(b[k:], 0)
                   for k in range(1, len(b) - 1) if k <= 3 and len(b) - k >= 2)
out, crowded = {}, []
for b, ids in cand.items():
    if len(holders[b]) + seams[b] > LIMIT:
        crowded.append((b, len(holders[b]) + seams[b]))
        continue
    for i in ids:
        out[i] = sorted(holders[b])
json.dump({'what': 'entries read inside other words, and the real words that hold them (FrequencyWords, Webster, '
                   'GeoNames, Wikidata): exceptions of that entry',
           'limit': LIMIT, 'entries': dict(sorted(out.items()))},
          open(os.path.join(root, 'data/inside-words.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(out), 'entries read inside words,', sum(len(v) for v in out.values()), 'real words excused;',
      len(crowded), 'left whole words:', ' '.join('%s(%d)' % x for x in sorted(crowded, key=lambda x: -x[1])[:40]))
