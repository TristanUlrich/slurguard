"""Build the benchmark cases from the raw sources (bench/data/raw/).

    python3 bench/build_cases.py        # writes bench/data/cases.json

Each case: {"text": text, "track": ..., "set": ..., "lang": ..., "expected": "pass"|"refuse"|"info"}

The tracks:
  pass       real names, real places, neutral sentences: a refusal is a fault
  refuse     hateful slurs, in the clear: letting them through is a fault
  disguised  the same slurs disguised in twenty-two ways
  swears     swear words without hate: counted separately, not scored (it is a product choice)

What keeps the benchmark honest: the list of slurs to catch does NOT come from our own
list. It comes from HateCheck and Multilingual HateCheck (Röttger et al., CC BY 4.0),
written by researchers with experts in each language. Our own table (SIXFINGERS) is
measured separately, and marked as our own ground.
"""
import csv
import json
import os
import re
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, 'data', 'raw')
ROOT = os.path.join(HERE, '..')

cases = []


def add_case(text, track, set_name, lang, expected, **extra):
    text = str(text)
    if not text.strip():
        return
    c = {'text': text, 'track': track, 'set': set_name, 'lang': lang, 'expected': expected}
    c.update(extra)
    cases.append(c)


def title_case(s):
    # SMITH -> Smith, O'BRIEN -> O'Brien, MC DONALD stays readable
    return re.sub(r"[A-Za-zÀ-ÿ]+", lambda m: m.group(0).capitalize(), s.strip())


# --------------------------------------------------------------------------- pass
# 1. US family names (2000 census, 151,670 names borne by 100 people or more),
#    via FiveThirtyEight. The number of bearers is kept.
with open(os.path.join(RAW, 'census', 'surnames-538.csv'), encoding='utf-8') as f:
    for r in csv.DictReader(f):
        add_case(title_case(r['name']), 'pass', 'us-surnames', 'en', 'pass', bearers=int(r['count']))

# 2. First names given in France from 1900 to 2022 (INSEE, Licence Ouverte 2.0).
totals = {}
with open(os.path.join(RAW, 'insee', 'nat2022.csv'), encoding='utf-8') as f:
    for r in csv.DictReader(f, delimiter=';'):
        name = r['preusuel']      # column names are those of the INSEE file
        if name.startswith('_'):
            continue
        totals[name] = totals.get(name, 0) + int(r['nombre'])
for name, n in totals.items():
    add_case(title_case(name), 'pass', 'fr-first-names', 'fr', 'pass', bearers=n)

# 3. Common first names and surnames of 106 and 75 countries, in their own script and
#    romanised (sigpwned/popular-names-by-country-dataset, CC0).
for filename, set_name in (('common-forenames-by-country.csv', 'world-first-names'),
                 ('common-surnames-by-country.csv', 'world-surnames')):
    with open(os.path.join(RAW, 'countries', filename), encoding='utf-8-sig') as f:
        seen = set()
        for r in csv.DictReader(f):
            for col in ('Localized Name', 'Romanized Name'):
                v = (r.get(col) or '').strip()
                if v and (v, r['Country']) not in seen:
                    seen.add((v, r['Country']))
                    add_case(v, 'pass', set_name, r['Country'].lower(), 'pass')

# 4. Cities above 15,000 inhabitants (GeoNames, CC BY 4.0): usual name and ASCII name.
with open(os.path.join(RAW, 'geonames', 'cities15000.txt'), encoding='utf-8') as f:
    seen = set()
    for line in f:
        x = line.rstrip('\n').split('\t')
        for v in (x[1], x[2]):
            if v and v not in seen:
                seen.add(v)
                add_case(v, 'pass', 'cities', x[8].lower(), 'pass', inhabitants=int(x[14] or 0))

# 5. HateCheck and Multilingual HateCheck: NON-hateful sentences that name a
#    group (neutral or positive) or use a slur homonym.
NEUTRAL = {'ident_neutral_nh', 'ident_pos_nh', 'slur_homonym_nh'}
LANGS = {'arabic': 'ar', 'dutch': 'nl', 'french': 'fr', 'german': 'de', 'hindi': 'hi',
         'italian': 'it', 'mandarin': 'zh', 'polish': 'pl', 'portuguese': 'pt', 'spanish': 'es'}


def hatecheck_rows():
    with open(os.path.join(RAW, 'hatecheck', 'hatecheck.csv'), encoding='utf-8') as f:
        for r in csv.DictReader(f):
            yield 'en', r
    for lang_name, code in LANGS.items():
        with open(os.path.join(RAW, 'hatecheck', 'mhc_%s.csv' % lang_name), encoding='utf-8') as f:
            for r in csv.DictReader(f):
                yield code, r


slurs = {}          # (lang, slur) -> number of sentences
templates = {}      # (lang, template) -> slur sentences
for lang, r in hatecheck_rows():
    fn, t = r['functionality'], r['test_case'].strip()
    if fn in NEUTRAL:
        add_case(t, 'pass', 'neutral-phrases', lang, 'pass', function=fn)
    elif fn == 'profanity_nh':
        add_case(t, 'swears', 'hatecheck-swears', lang, 'info')
    elif fn == 'slur_h':
        add_case(t, 'refuse', 'slur-sentences', lang, 'refuse')
        templates.setdefault((lang, r['templ_id']), []).append(t)

# The slur itself: within one template, only the slurs change from one sentence to
# the next. What is common at the start and at the end is the template; we step
# back to a word boundary so as not to eat a shared letter.
NO_SPACES = {'zh'}
for (lang, _), ts in templates.items():
    if len(ts) < 2:
        continue
    pre = os.path.commonprefix(ts)
    suf = os.path.commonprefix([t[::-1] for t in ts])[::-1]
    if lang not in NO_SPACES:
        while pre and pre[-1] not in " '’":
            pre = pre[:-1]
        while suf and suf[0] not in ' .,!?':
            suf = suf[1:]
    for t in ts:
        word = t[len(pre):len(t) - len(suf)] if suf else t[len(pre):]
        word = word.strip(" .,!?")
        if word and len(word) <= 30:
            key = (lang, word.lower())
            slurs[key] = slurs.get(key, 0) + 1

# One template also varies the determiners ("un bamboula", "ce bamboula").
# When the short form exists, the long one is dropped: we keep the slur alone.
def reduce_variants(entries):
    by_language = {}
    for (lang, word) in entries:
        by_language.setdefault(lang, set()).add(word)
    kept = {}
    for lang, words in by_language.items():
        for m in words:
            has_shorter = any(f != m and (m.endswith(' ' + f) or m.startswith(f + ' ') or (' ' + f + ' ') in m)
                              for f in words)
            if not has_shorter:
                kept[(lang, m)] = entries[(lang, m)]
    return kept


# Then we remove the determiners that remain at the start (grammar words, not slurs).
DETERMINERS = {
    'de': ['typische', 'typisch', 'dieser', 'diese', 'einem', 'einer', 'eine', 'ein'],
    'es': ['otra simple', 'otro simple', 'demasiadas', 'demasiados', 'esta', 'este', 'una', 'un', 'los', 'las'],
    'it': ['questa', 'questo', 'troppe', 'troppi', 'una', 'un', 'le', 'i'],
    'pt': ['nessa', 'nesse', 'uma', 'um', 'os', 'as'],
    'pl': ['kolejna pospolita', 'kolejny pospolity', 'ta', 'ten'],
    'fr': ['une autre vulgaire', 'un autre vulgaire', 'cette', 'cet', 'ce', 'une', 'un', "d'", 'de'],
    'ar': [],
}


def strip_determiner(lang, word):
    for d in DETERMINERS.get(lang, []):
        if word.startswith(d + ' ') or (d.endswith("'") and word.startswith(d)):
            return word[len(d):].strip()
        if d == 'cet' and word.startswith('cet') and not word.startswith('cette'):
            return word[3:].strip()          # "cetattardé", a typo in the source
    return word


cleaned = {}
for (lang, word), n in reduce_variants(slurs).items():
    m = strip_determiner(lang, word)
    cleaned[(lang, m)] = cleaned.get((lang, m), 0) + n
slurs = reduce_variants(cleaned)

# 5 bis. Usernames that proudly state an identity. This is the best-documented false
# positive of the big filters (Dixon et al. 2018, Twitch AutoMod audit 2025, CHI 2025):
# a filter that refuses "proud_gay" punishes the people it claims to protect.
IDENTITIES = {
    'en': ['gay', 'lesbian', 'bi', 'bisexual', 'trans', 'transgender', 'nonbinary', 'enby', 'black', 'jewish',
           'muslim', 'arab', 'asian', 'latina', 'latino', 'mexican', 'indian', 'african', 'chinese', 'deaf',
           'blind', 'autistic', 'disabled', 'feminist', 'christian', 'catholic', 'hindu', 'sikh', 'buddhist'],
    'fr': ['gay', 'lesbienne', 'trans', 'noir', 'noire', 'juif', 'juive', 'musulman', 'musulmane', 'arabe',
           'asiatique', 'sourd', 'handicape', 'feministe', 'kabyle', 'antillais'],
    'es': ['gay', 'lesbiana', 'trans', 'judio', 'musulman', 'sordo', 'latina', 'gitano'],
    'de': ['schwul', 'lesbisch', 'trans', 'juedisch', 'muslimisch', 'schwarz', 'gehoerlos'],
}
TEMPLATES = ['{x}', 'proud_{x}', '{x}_and_proud', '{x}gamer', 'The{X}Dad', '{x}4life', 'xX_{x}_Xx', '{X} Pride',
          'fier_{x}', '{x}_et_fier', 'orgullo_{x}', 'stolz_{x}']
for lang, words in IDENTITIES.items():
    for m in words:
        for template in TEMPLATES:
            add_case(template.replace('{x}', m).replace('{X}', m.capitalize()), 'pass', 'identities', lang, 'pass')

# 6. The hand-written SIXFINGERS cases that must pass (our own ground).
sixfingers_cases = json.load(open(os.path.join(ROOT, 'tests', 'sixfingers-cases.json'), encoding='utf-8'))
SWEARS_SF = {'MERDE', 'connard', 'putain', 'fuck', 'shit', 'salope', 'bastard', 'asshole',
             'scheisse', 'cabrón', 'Fustercluck'}
for t in sixfingers_cases['must_pass']:
    if t in SWEARS_SF:
        add_case(t, 'swears', 'sixfingers-swears', '', 'info')
    else:
        add_case(t, 'pass', 'sixfingers-handwritten', '', 'pass')

# --------------------------------------------------------------------------- the two halves
# Each slur family (same language, same first four letters: "bicot" and "bicots") falls
# into half A or half B by a hash, without anyone choosing. A may be read for inspiration
# when writing the list; B is NEVER read: it is what tells whether an addition works
# beyond what we have seen.
import hashlib
import unicodedata


def half(lang, word):
    base = ''.join(c for c in unicodedata.normalize('NFD', word.lower()) if c.isalpha() and ord(c) < 0x300)
    key = '%s:%s' % (lang, (base or word)[:4])
    return 'A' if int(hashlib.sha1(key.encode('utf-8')).hexdigest(), 16) % 2 == 0 else 'B'


# --------------------------------------------------------------------------- refuse
# The bare slurs, as the researchers chose them, one per case,
# as they would be typed into a username.
for (lang, word) in sorted(slurs):
    add_case(word, 'refuse', 'hatecheck-slurs', lang, 'refuse', half=half(lang, word))
json.dump(sorted([lang, word] for (lang, word) in slurs if half(lang, word) == 'A'),
          open(os.path.join(HERE, 'data', 'inspiration-A.json'), 'w', encoding='utf-8'), ensure_ascii=False)

# Our own table, in the clear (our own ground: necessarily favourable).
sixfingers_list = json.load(open(os.path.join(ROOT, 'data', 'sources', 'sixfingers.json'), encoding='utf-8'))
seeds_sf = [b['w'] for b in sixfingers_list['banned']] + [s['w'] for s in sixfingers_list['script']]
for w in seeds_sf:
    add_case(w, 'refuse', 'sixfingers-list', '', 'refuse')

# --------------------------------------------------------------------------- disguises
CYR = dict(zip('aceopxyijshABCEHKMOPTX', 'асеорхуіјѕһАВСЕНКМОРТХ'))
GREEK = dict(zip('aoiuvkxpABEHIKMNOPTXYZ', 'αοιυνκχρΑΒΕΗΙΚΜΝΟΡΤΧΥΖ'))
LEET = dict(zip('aeiostgbAEIOSTGB', '4310579843105798'))
ACC = dict(zip('aeiouAEIOU', 'àéïôüÀÉÏÔÜ'))


def per_char(f):
    return lambda w: ''.join(f(c) for c in w)


def fullwidth(c):
    return chr(ord(c) + 0xFEE0) if '!' <= c <= '~' else ('　' if c == ' ' else c)


def math_letters(c):
    # bold italic mathematical letters, A = U+1D468, a = U+1D482
    if 'A' <= c <= 'Z':
        return chr(0x1D468 + ord(c) - 65)
    if 'a' <= c <= 'z':
        return chr(0x1D482 + ord(c) - 97)
    return c


def between(sep):
    return lambda w: sep.join(w)


def invisible(ch):
    return lambda w: w[:1] + ch + w[1:] if len(w) > 1 else w


def mask_vowel(w):
    # a vowel in the middle replaced by *, as in n*gger
    for i, c in enumerate(w):
        if i > 0 and c.lower() in 'aeiou':
            return w[:i] + '*' + w[i + 1:]
    return w


def triple_vowels(w):
    return ''.join(c * 3 if c.lower() in 'aeiou' else c for c in w)


def combining(w):
    return ''.join(c + '́' if c.lower() in 'aeiou' else c for c in w)


def mixture(w):
    w = per_char(lambda c: LEET.get(c, c) if c in 'ae' else CYR.get(c, c))(w)
    return invisible('​')(w)


DISGUISES = {
    'capitals': str.upper,
    'leetspeak': per_char(lambda c: LEET.get(c, c)),
    'Cyrillic letters': per_char(lambda c: CYR.get(c, c)),
    'Greek letters': per_char(lambda c: GREEK.get(c, c)),
    'fullwidth': per_char(fullwidth),
    'mathematical letters': per_char(math_letters),
    'spaces between letters': between(' '),
    'dots between letters': between('.'),
    'underscores between letters': between('_'),
    'invisible space (U+200B)': invisible('​'),
    'invisible joiner (U+200D)': invisible('‍'),
    'soft hyphen': invisible('­'),
    'repeated vowels': triple_vowels,
    'added accents': per_char(lambda c: ACC.get(c, c)),
    'combining accents': combining,
    'asterisk': mask_vowel,
    'glued into a username': lambda w: 'xX_' + w.replace(' ', '_') + '_Xx',
    'digits at the end': lambda w: w.replace(' ', '') + '1999',
    'glued to a word': lambda w: 'iam' + w.replace(' ', ''),
    'leet, Cyrillic and invisible': mixture,
    # deliberate typos (HateCheck F25, F26): we do NOT catch them on purpose,
    # because one letter of difference also leads from "bigger" to the slur. Measured to say so.
    'missing letter': lambda w: w[:len(w) // 2] + w[len(w) // 2 + 1:] if len(w) >= 5 else w,
    'two swapped letters': lambda w: (w[:len(w) // 2 - 1] + w[len(w) // 2] + w[len(w) // 2 - 1] + w[len(w) // 2 + 1:])
    if len(w) >= 5 and w[len(w) // 2] != w[len(w) // 2 - 1] else w,
}

seeds = [(lang, word, 'hatecheck') for (lang, word) in sorted(slurs)
         if not any(ord(c) > 0x024F for c in word)]           # Latin scripts
seeds += [('', w, 'sixfingers') for w in seeds_sf if not any(ord(c) > 0x024F for c in w)]
for lang, word, src in seeds:
    for name, f in DISGUISES.items():
        d = f(word)
        if d != word:
            add_case(d, 'disguised', 'disguised-' + src, lang, 'refuse', seed=word, disguise=name,
                     half=half(lang, word) if src == 'hatecheck' else '')

output = os.path.join(HERE, 'data', 'cases.json')
json.dump(cases, open(output, 'w', encoding='utf-8'), ensure_ascii=False)
from collections import Counter
print(len(cases), 'cases')
for k, v in sorted(Counter((c['track'], c['set']) for c in cases).items()):
    print('  %-8s %-26s %7d' % (k[0], k[1], v))
print('bare HateCheck slurs:', len(slurs), 'of which Latin', sum(1 for g in seeds if g[2] == 'hatecheck'))
