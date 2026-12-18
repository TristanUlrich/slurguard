"""Build the vocabulary of ALL living languages from the full Wiktionary
(Kaikki.org extraction, wiktextract), in two passes:

  1. harvest: every sense tagged as offensive (ethnic slur, offensive, derogatory, vulgar...)
     or filed under a slur or vulgarity category, with its language; plus each one's inflected
     forms (from its own noun or adjective table: "Huren" from "Hure"), its simplified Chinese
     spelling (soft redirects), and, in Arabic, the word with the glued article (al-);
  2. check against ALL the ordinary vocabulary of all languages:
     - an identical ordinary word (other sense, other language) makes the entry ambiguous
       (held for review, never refused in the standard preset) and records the language
       where it is ordinary; an inflected form is also ambiguous when it is a form of another
       word ("tunten", a Tunte or "they tune");
     - ordinary words that CONTAIN the entry become its exceptions; if there are too many,
       the entry is only searched as a whole word.

    python3 tools/build_wiktionary.py   # writes data/sources/wiktionary.json and docs/vocabulary.md

Only the word and our classification are kept, never the text of the definitions.
Source: Wiktionary (CC BY-SA 4.0), extracted by Kaikki.org / wiktextract (Tatu Ylonen).
"""
import gzip
import json
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
SRC = os.environ.get('KAIKKI') or os.path.join(ROOT, 'bench', 'data', 'raw', 'kaikki', 'raw-wiktextract-data.jsonl.gz')
sys.path.insert(0, os.path.join(ROOT, 'python'))
from slurguard import _bare_term, _BASE

TAGS_INJ = {'offensive', 'derogatory', 'pejorative', 'vulgar', 'slur', 'ethnic', 'disparaging', 'insult',
            'contemptuous', 'humorous-derogatory', 'swear-word', 'profanity', 'taboo', 'obscene'}
CATS_INJ = re.compile(r' (ethnic slurs|religious slurs|anti-LGBTQ slurs|offensive terms|derogatory terms|'
                      r'vulgarities|swear words|ableist slurs|misogynistic slurs)$')
DEAD = re.compile(r'^(Old|Middle|Proto-|Ancient|Classical|Late |Early |Medieval|Ecclesiastical|Vulgar Latin)|'
                    r'^(Latin|Sanskrit|Pali|Gothic|Old Norse|Translingual)$')
# A gloss is often just the English slur it translates ("faggot, poof", "a transexual person"):
# the English slur names the target as surely as a description does.
TARGETS = [
    ('antisemitism', r'\bjews?\b|jewish|judaism|zionist|\bkikes?\b|\byids?\b'),
    ('religious', r'\bmuslim|islam|christian|catholic|protestant|hindu|sikh|buddhist|mormon'),
    ('transphobia', r'transgender|transs?exual|trans (?:woman|man|person)|transvestite|cross-?dress|intersex|'
                    r'hermaphrodit|\btrann(?:y|ies)\b|\bshemales?\b'),
    ('homophobia', r'homosexual|\bgay\b|lesbian|bisexual|effeminate|sodomite|same-sex|\bfaggots?\b|\bfags?\b|'
                   r'\bpoofs?\b|\bpoofters?\b|\bqueers?\b|\bdykes?\b'),
    ('ableism', r'disabl|intellectual disab|mentally (?:ill|disab|retard)|\bretard|cripple|down syndrome|'
                r'mental(?:ly)? handicap|\bdeaf\b|autis|\bspastics?\b|\bmongoloids?\b'),
    ('misogyny', r'\b(?:a )?(?:wom[ae]n|female|girl)s?\b.*(?:promiscu|contempt|derog)|prostitute|promiscuous woman|slut|whore'),
    ('racism', r'\bblack (?:person|people|man|woman|men|women)|\bnegro|person of colou?r|native american|aborigin|'
               r'\broma\b|romani|gypsy|gypsies|white (?:person|people)|mixed-race|mulatto|'
               r'\bniggers?\b|\bwetbacks?\b|\bragheads?\b|\btowelheads?\b|\bgooks?\b|\bspics?\b|\bwogs?\b'),
]
# Nationalities, countries and "race" name a group only when Wiktionary also says the word is an
# ethnic slur: alone they made racism of "rat race", of a political insult against a president's
# supporters, of an anime fans' word (critique of 3 December 2026, 3-vocabulaire.md).
NATIONS = re.compile(r'african|asian|chinese|japanese|korean|vietnam|mexican|hispanic|latin[oa]|\barab|\bindians?\b|'
                     r'pakistan|indigenous|irish|italian|\bpol(?:e|ish)\b|german|caucasian|\bslav|\bturk|foreigner|'
                     r'immigrant|\bethnic|filipin|thai\b|malay|persian|kurd|albanian|serb|croat|ukrain|russian|'
                     r'armenian|greek|portugues|brazil|somali|nigeria|ethiopia|caribbean|jamaica|haiti|inuit|eskimo')
EXPLICIT = {'ethnic slurs', 'religious slurs', 'anti-LGBTQ slurs', 'ableist slurs', 'misogynistic slurs'}
SEXUAL = re.compile(r'penis|vagina|vulva|genital|sexual|intercourse|masturbat|breast|\banus|testic|semen|'
                    r'orgasm|erection|fellatio|cunnilingus|pubic|copulat|fornicat|\bsex\b|buttocks', re.I)
MAX_EXCEPTIONS = 40


MARKERS = ('offensive', 'derogatory', 'pejorative', 'vulgar', 'slur', 'ethnic', 'disparaging', 'insult',
           'contemptuous', 'swear', 'profanity', 'taboo', 'obscene')


def open_entries(only_marked=False):
    """The entries one by one. In the first pass, a line without any slur tag is not even
    decoded (only one percent carry one): that is what makes the read fast. Soft redirects
    (a simplified Chinese spelling pointing to its traditional page) are kept too."""
    n = 0
    with gzip.open(SRC, 'rt', encoding='utf-8') as f:
        for line in f:
            n += 1
            if n % 200000 == 0:
                print('  ', 'pass 1' if only_marked else 'pass 2', n, 'lines', flush=True)
            if only_marked and not any(m in line for m in MARKERS) and '"soft-redirect"' not in line:
                continue
            try:
                yield json.loads(line)
            except ValueError:
                continue


def offensive_sense(s):
    tags = set(s.get('tags') or [])
    cats = [c if isinstance(c, str) else c.get('name', '') for c in (s.get('categories') or [])]
    kinds = [m.group(1) for c in cats for m in [CATS_INJ.search(c)] if m]
    return bool(tags & TAGS_INJ or kinds), tags, kinds


def is_reference(s):
    return bool(s.get('form_of') or s.get('alt_of') or {'form-of', 'alt-of', 'misspelling'} & set(s.get('tags') or []))


def key(w):
    """The form to compare: Latin if the word has one, otherwise its letters in their own script
    (without this, عبد, the start of thousands of Arabic first names, was never compared to anything)."""
    b = _bare_term(w, _BASE) if len(w) < 40 else ''
    if b and all(unicodedata.name(ch, '').startswith('LATIN') or not unicodedata.category(ch).startswith('L') for ch in w):
        return b
    letters = ''.join(ch for ch in unicodedata.normalize('NFC', w).lower() if unicodedata.category(ch).startswith('L'))
    return '~' + letters if letters else b


def compact(w):
    return unicodedata.normalize('NFC', w).lower().replace(' ', '').replace('-', '')


# Inflected forms (plural, cases) are harvested from the lemma's own table: "Huren" from "Hure",
# "kurew" from "kurwa". Only noun and adjective tables, only forms that are plain inflections.
FORM_POS = {'noun', 'adj'}
FORM_SKIP = {'romanization', 'transliteration', 'table-tags', 'inflection-template', 'class', 'canonical',
             'diminutive', 'augmentative', 'endearing', 'alternative', 'obsolete', 'archaic', 'dated', 'rare',
             'misspelling', 'abbreviation', 'comparative', 'superlative', 'error-unrecognized-form', 'dialectal',
             'nonstandard', 'colloquial', 'romanized', 'sound-change', 'variant', 'Hepburn', 'kana', 'hiragana',
             'katakana', 'pinyin', 'Jyutping', 'Pe̍h-ōe-jī', 'Wade-Giles', 'Zhuyin'}
# Scripts where one character is a syllable or a whole word: two of them already make a word (人妖)
DENSE = re.compile(r'^(CJK |HIRAGANA|KATAKANA|HANGUL)')
ARTICLE = 'ال'      # the Arabic definite article, written glued to the word


# a form is taken only when the table says it is the same word in another number or case
# ("Hurer", the masculine counterpart, is another word; Finnish possessive forms are left out)
INFLECTION = {'plural', 'singular', 'dual', 'nominative', 'genitive', 'dative', 'accusative', 'instrumental',
              'locative', 'vocative', 'ablative', 'partitive', 'oblique', 'definite', 'indefinite', 'construct',
              'inessive', 'elative', 'illative', 'adessive', 'allative', 'essive', 'translative', 'comitative',
              'abessive', 'instructive', 'prepositional', 'objective', 'possessive-case'}
PERSONAL = {'possessive', 'first-person', 'second-person', 'third-person', 'singular-possessive', 'plural-possessive'}


def unmarked(w):
    """A form as people write it: without the vowel signs of Arabic and Hebrew tables, or the
    stress marks of Russian and Ukrainian ones (кур́ва is written курва)."""
    out = []
    for ch in unicodedata.normalize('NFD', w):
        if unicodedata.category(ch) == 'Mn':
            name = unicodedata.name(ch, '')
            if 'ARABIC' in name or 'HEBREW' in name or \
                    (ch in '\u0300\u0301' and out and unicodedata.name(out[-1], '').startswith('CYRILLIC')):
                continue
        out.append(ch)
    return unicodedata.normalize('NFC', ''.join(out))


def plain_form(f, lemma):
    """An inflected form worth searching: one word, mostly letters, not a transliteration or a variant."""
    w = unmarked((f.get('form') or '').strip())
    tags = set(f.get('tags') or [])
    if not w or w == lemma or tags & FORM_SKIP or tags & PERSONAL or not tags & INFLECTION or \
            f.get('source') == 'conjugation' or ' ' in w or len(w) > 40:
        return None
    if w.startswith('-') or w.endswith('-') or any(ch in w for ch in '()[]/,;:*?!'):
        return None
    if not all(unicodedata.category(ch)[0] in 'LM' or ch in "-'" for ch in w):
        return None
    return w


# Scripts that write most vowels as signs on a consonant: the signs count as letters
# (209 words marked offensive in Hindi, Bengali, Thai... were lost by counting consonants only)
VOWEL_SIGNS = re.compile(r'^(DEVANAGARI|BENGALI|GURMUKHI|GUJARATI|ORIYA|TAMIL|TELUGU|KANNADA|MALAYALAM|SINHALA|'
                         r'THAI|LAO|TIBETAN|MYANMAR|KHMER|JAVANESE|BALINESE|SUNDANESE) ')


def letter_count(word):
    return sum(1 for ch in word if unicodedata.category(ch).startswith('L') or
               (unicodedata.category(ch) in ('Mn', 'Mc') and VOWEL_SIGNS.match(unicodedata.name(ch, ''))))


def min_letters(word):
    if any(unicodedata.category(ch) == 'Cn' for ch in word):
        return 10 ** 6      # a character this Unicode version does not know: the engines would not read it alike
    letters = [ch for ch in word if unicodedata.category(ch).startswith('L')]
    if letters and all(DENSE.match(unicodedata.name(ch, '')) for ch in letters):
        return 2
    return 3


def is_arabic(word):
    letters = [ch for ch in word if unicodedata.category(ch).startswith('L')]
    return bool(letters) and all(unicodedata.name(ch, '').startswith('ARABIC') for ch in letters)


def main():
    # -------------------------------------------------------------- pass 1: harvest
    import pickle
    cache1 = os.path.join(os.path.dirname(SRC), 'pass1-v2.pickle')
    cand = {}                      # (word, code) -> info
    redirects = defaultdict(set)   # (target, code) -> words that redirect to it (simplified Chinese)
    n = 0
    sources_p1 = [] if os.path.exists(cache1) else open_entries(only_marked=True)
    if os.path.exists(cache1):
        cand, redirects = pickle.load(open(cache1, 'rb'))
        print('pass 1 restored from cache:', len(cand), 'candidates', flush=True)
    for d in sources_p1:
        n += 1
        lang, code, word = d.get('lang', ''), d.get('lang_code', ''), d.get('word', '')
        if not word or not code or DEAD.search(lang):
            continue
        if d.get('pos') == 'soft-redirect':
            for target in d.get('redirects') or []:
                if target != word:
                    redirects[(target, code)].add(word)
            continue
        n_slur, n_ordinary, glosses, tags, kinds = 0, 0, [], set(), set()
        for s in d.get('senses') or []:
            is_off, t, k = offensive_sense(s)
            if is_off:
                n_slur += 1
                tags |= t
                kinds |= set(k)
                glosses.extend(s.get('glosses') or [])
            elif not is_reference(s):
                n_ordinary += 1
        if not n_slur:
            continue
        c = cand.setdefault((word, code), {'lang': lang, 'n_slur': 0, 'n_ordinary': 0, 'glosses': [], 'tags': set(),
                                           'kinds': set(), 'forms': set()})
        c['n_slur'] += n_slur
        c['n_ordinary'] += n_ordinary
        c['glosses'] += glosses
        c['tags'] |= tags
        c['kinds'] |= kinds
        if d.get('pos') in FORM_POS:
            for f in d.get('forms') or []:
                w = plain_form(f, word)
                if w:
                    c['forms'].add(w)
        if n % 1000000 == 0:
            print('pass 1:', n, 'entries,', len(cand), 'candidates', flush=True)
    print('pass 1 done:', n, 'entries,', len(cand), 'candidates', flush=True)
    if not os.path.exists(cache1):
        pickle.dump((cand, dict(redirects)), open(cache1, 'wb'))

    # entries already written by hand (SIXFINGERS, dsojevic, codes): they keep priority
    existing = (sys.path.insert(0, os.path.join(ROOT, 'tools')) or __import__('built_data').load_all())
    already = {compact(e['term']) for e in existing['entries'] if not str(e['id']).startswith('wikt.')}
    # ...but a hand-written slur still gets its inflected forms ("Kanaken" from "Kanake"), unless it
    # is ambiguous by hand (coon, negro): its forms would carry doubts the hand-written list settles alone
    doubtful = {compact(e['term']) for e in existing['entries']
                if not str(e['id']).startswith('wikt.') and (e.get('ambiguous') or e.get('ordinary_in'))}

    HATE_CATS = {'racism', 'antisemitism', 'religious', 'homophobia', 'transphobia', 'ableism', 'misogyny'}
    ANCHORS = {}
    for x in existing['entries']:
        t = x['term'].lower()
        if not str(x['id']).startswith('wikt.') and x.get('lang') == 'en' and x['category'] in HATE_CATS and \
                not x.get('ambiguous') and ' ' not in t and len(t) >= 4:
            ANCHORS[t] = max(ANCHORS.get(t, 0), x.get('severity', 3))

    def anchor(w):
        """The severity of the hand-written English slur a gloss word is, or a form of (faggots, retarded)."""
        if w in ANCHORS:
            return ANCHORS[w]
        for cut in (1, 2, 3):
            if len(w) - cut >= 5 and w[:-cut] in ANCHORS:
                return ANCHORS[w[:-cut]]
        return 0

    def classify(c):
        """Category, severity, hate, and whether the group comes from Wiktionary itself.
        The group is taken from Wiktionary's slur categories first; a pattern on the English gloss only
        refines it inside that category, or, alone, gives a group that is held for review, never refused."""
        g = ' '.join(c['glosses']).lower()
        k, tags = c['kinds'], c['tags']
        found = [name for name, pattern in TARGETS if re.search(pattern, g)]
        if 'ethnic slurs' in k or tags & {'ethnic', 'slur'}:
            if NATIONS.search(g) and 'racism' not in found:
                found.append('racism')
        explicit = bool(k & EXPLICIT)
        pick = lambda allowed, default: next((f for f in found if f in allowed), default)
        if 'ethnic slurs' in k:
            cat = pick(('antisemitism', 'racism', 'religious'), 'racism')
            if cat == 'religious' and 'racism' in found:
                cat = 'racism'          # both: an ethnic slur is racist first (order of the patterns no longer decides)
        elif 'religious slurs' in k:
            cat = pick(('antisemitism', 'religious'), 'religious')
        elif 'anti-LGBTQ slurs' in k:
            cat = pick(('homophobia', 'transphobia'), 'homophobia')
        elif 'ableist slurs' in k:
            cat = 'ableism'
        elif 'misogynistic slurs' in k:
            cat = 'misogyny'
        else:
            cat = found[0] if found else None
        if cat is None:
            if k & {'vulgarities', 'swear words'} or 'vulgar' in tags:
                cat = 'sexual' if SEXUAL.search(g) else 'profanity'
            else:
                cat = 'insult'
        hate = cat not in ('insult', 'profanity', 'sexual')
        # "possibly derogatory", or only dated and derogatory: never a clear slur
        weak = not explicit and not tags & {'slur', 'offensive', 'ethnic', 'vulgar'} and \
            ('possibly' in tags or tags & {'dated', 'archaic', 'obsolete', 'historical'})
        if hate:
            # severity from the slur the gloss names (the English words written by hand are the anchors:
            # 147 words glossed with the same homophobic slur were graded 3 or 4 by the label a
            # contributor chose); otherwise 3 until a person reads it
            sev = max([anchor(w) for w in re.findall(r"[a-z][a-z'-]+", g)] + [0]) or 3
            if weak:
                sev = 2
        elif 'vulgar' in tags or k & {'vulgarities', 'swear words'}:
            sev = 2
        else:
            sev = 1          # merely pejorative: never filtered by a preset, available on request
        named = any(anchor(w) for w in re.findall(r"[a-z][a-z'-]+", g))
        # Wiktionary's own label (slur, offensive, ethnic) and a single group named by the gloss's group words
        # (never by a nationality alone, see NATIONS): clear enough to refuse
        labelled = bool(tags & {'slur', 'offensive', 'ethnic'}) and len(set(found)) == 1
        held = hate and (weak or not (explicit or named or labelled))
        return cat, sev, hate, explicit, held

    def make(word, code, c, cat, sev, hate, explicit=False, held=False):
        bare = _bare_term(word, _BASE)
        e = {'id': 'wikt.%s.%s' % (code, compact(word)), 'term': word, 'lang': code, 'category': cat,
             'severity': sev, 'source': 'Wiktionary (%s)' % c['lang']}
        if not bare:
            e['match'] = 'script'
        elif ' ' in word.strip() or '-' in word.strip('-'):
            e['match'] = 'phrase'
            e['term'] = word.replace('-', ' ')
        elif hate and not held and (sev >= 4 or explicit) and len(bare) >= 7:
            e['match'] = 'anywhere'     # only the most serious and longest slurs are searched inside words
        else:
            e['match'] = 'word'         # the rest as whole words: "temeier" must not hit Bultemeier
        if c['n_ordinary']:
            e['ambiguous'] = 'high'
            if explicit and c['n_ordinary'] <= c['n_slur']:
                # filed by Wiktionary under a slur category, with no more ordinary senses than offensive ones:
                # an ordinary sense listed beside it (the Russian slur that also means "log") must not switch
                # it off; it stays contextual. Apple (16 ordinary senses, 1 offensive) stays off.
                e['collides_with'] = 'an ordinary sense too in %s' % c['lang']
            else:
                e['polysemous'] = True
                e['collides_with'] = 'also has an ordinary sense in %s' % c['lang']
        if held:
            e['held'] = True            # group guessed from the gloss, or only possibly derogatory: held, never refused
        e['_bare'] = key(word)
        return e

    entries = {}
    derived = []     # (variant, code, lemma entry): inflected forms, simplified spellings, the Arabic article
    for (word, code), c in cand.items():
        if len(word.split()) > 4 or compact(word) in doubtful:
            continue
        if letter_count(word) < min_letters(word) or sum(1 for ch in word if unicodedata.category(ch).startswith('L')) < 2:
            continue
        cat, sev, hate, explicit, held = classify(c)
        e = make(word, code, c, cat, sev, hate, explicit, held)
        if e['match'] == 'phrase' and '-' in word.strip('-') and (word.replace('-', ' '), code) not in cand:
            e['hyphen_only'] = True     # a-hole, hard-on: never written apart in Wiktionary (build_data.py decides)
        if compact(word) not in already:            # written by hand: only its forms are added
            prev = entries.get(e['id'])
            # two spellings, one id ("homo" and the suffix "-homo"): the plain word wins, then the more serious
            affix = lambda x: x['term'].startswith('-') or x['term'].endswith('-')
            if prev is None or (affix(prev), -prev['severity']) > (affix(e), -sev):
                entries[e['id']] = e
        if not hate:
            continue         # forms extend the hate vocabulary only: swears and insults are optional, and
                             # their forms collide with names more ("Sudais", a form of a Lithuanian swear)
        variants = set(c.get('forms', ())) | redirects.get((word, code), set())
        if is_arabic(word) and 'Arabic' in c['lang']:
            variants |= {ARTICLE + v for v in variants | {unmarked(word)} if is_arabic(v) and not v.startswith(ARTICLE)}
        seen = {e['_bare']}
        for v in sorted(variants):
            k = key(v)
            if k and k not in seen:          # one entry per written form: case endings, vowel signs, accents fold
                seen.add(k)
                derived.append((v, code, c, cat, sev, hate, e['id'], explicit, held))
    print(len(entries), 'entries after sorting', flush=True)
    # A variant inherits its lemma's category, severity and ordinary senses, never replaces a word
    # Wiktionary describes on its own page, and gets its own collision check below (pass 2).
    n_derived = 0
    for v, code, c, cat, sev, hate, lemma, explicit, held in derived:
        if len(v.split()) > 4 or compact(v) in already or \
                letter_count(v) < min_letters(v) or sum(1 for ch in v if unicodedata.category(ch).startswith('L')) < 2:
            continue
        e = make(v, code, c, cat, sev, hate, explicit, held)
        if e['match'] == 'anywhere':
            e['match'] = 'word'         # only a lemma is sought inside words: "Mamadous" must not hit a first name
        if e['id'] in entries and entries[e['id']].get('form_of') is None:
            continue
        if e['id'] in entries and entries[e['id']]['severity'] >= sev:
            continue
        e['form_of'] = lemma
        entries[e['id']] = e
        n_derived += 1
    print(n_derived, 'inflected forms and variants added,', len(entries), 'entries', flush=True)

    # -------------------------------------------------------------- pass 2: the ordinary vocabulary
    by_bare = defaultdict(list)
    trie = defaultdict(list)
    for e in entries.values():
        b = e['_bare']
        if not b:
            continue
        by_bare[b].append(e)
        if e['match'] == 'anywhere' and not b.startswith('~'):
            trie[b[:3]].append(e)
    exceptions = defaultdict(set)
    ordinary_elsewhere = defaultdict(set)
    # the vocabulary of every language, read once (about 45 minutes) and kept as a plain list:
    # language, word, and what it is ("" an ordinary word, "name" a proper name, "of:<lemma>" an
    # inflection or variant of another word)
    cache2 = os.path.join(os.path.dirname(SRC), 'pass2-vocabulary.tsv.gz')
    if not os.path.exists(cache2):
        with gzip.open(cache2 + '.tmp', 'wt', encoding='utf-8') as out:
            for d in open_entries():
                code, word, lang = d.get('lang_code', ''), d.get('word', ''), d.get('lang', '')
                if not word or DEAD.search(lang) or '\t' in word or '\n' in word:
                    continue
                kinds = set()
                if d.get('pos') == 'soft-redirect':
                    kinds |= {'of:' + x for x in d.get('redirects') or [] if '\t' not in x and '\n' not in x}
                for s in [] if d.get('pos') == 'soft-redirect' else d.get('senses') or []:
                    if is_reference(s):
                        for x in (s.get('form_of') or []) + (s.get('alt_of') or []):
                            if x.get('word') and '\t' not in x['word'] and '\n' not in x['word']:
                                kinds.add('of:' + x['word'])
                    elif not offensive_sense(s)[0]:
                        kinds.add('name' if d.get('pos') == 'name' else '')
                for k in kinds:
                    out.write('%s\t%s\t%s\n' % (code, word, k))
        os.replace(cache2 + '.tmp', cache2)
    # a soft redirect (a simplified Chinese spelling) counts as an ordinary word, as it always did,
    # except for the variant made from it
    soft = {(code, w, target) for (target, code), ws in redirects.items() for w in ws}
    n = 0
    with gzip.open(cache2, 'rt', encoding='utf-8') as f:
        for line in f:
            n += 1
            code, word, kind = line.rstrip('\n').split('\t')
            if n % 1000000 == 0:
                print('pass 2:', n, flush=True)
            b = key(word)
            if not b:
                continue
            redirect_to = None
            if kind.startswith('of:') and (code, word, kind[3:]) in soft:
                redirect_to, kind = 'wikt.%s.%s' % (code, compact(kind[3:])), ''
            if kind.startswith('of:'):
                # an inflection of ANOTHER word, spelled like one of our inflected forms: "tunten" is
                # also a form of "tunen" (to tune), "zorras" of "zorro" (fox)
                for e in by_bare.get(b, ()):
                    if e.get('form_of') and e['lang'] == code and e['form_of'] != 'wikt.%s.%s' % (code, compact(kind[3:])):
                        ordinary_elsewhere[e['id']].add(code + ':' + kind)
                continue
            is_name = kind == 'name'
            for e in by_bare.get(b, ()):
                if redirect_to and e.get('form_of') == redirect_to and e['lang'] == code:
                    continue                    # the simplified spelling made from this very redirect
                if e['lang'] != code:
                    ordinary_elsewhere[e['id']].add(code)
                elif word != e['term'] or is_name or e.get('form_of'):
                    # same language: another spelling (RuSSian / Russian), a proper name (Teague), or, for an
                    # inflected form, another word spelled the same (Dutch "potten", to pot)
                    ordinary_elsewhere[e['id']].add(code + ':' + ('proper name' if is_name else word))
            for k in range(len(b) - 2 if not b.startswith('~') else 0):
                for e in trie.get(b[k:k + 3], ()):
                    eb = e['_bare']
                    if b != eb and b.startswith(eb, k) and len(exceptions[e['id']]) <= MAX_EXCEPTIONS:
                        exceptions[e['id']].add(b)

    output, stats = [], Counter()
    for e in entries.values():
        if ordinary_elsewhere.get(e['id']):
            # the word's own language first (en:mat for Mat): the note is cut after eight, and the
            # build reads an ordinary sense in its own language from it (rule 4b of build_data.py)
            langs = sorted(ordinary_elsewhere[e['id']], key=lambda x: (x.split(':')[0] != e['lang'], x))
            e['ambiguous'] = 'high'
            e['ordinary_in'] = sorted({x.split(':')[0] for x in langs if ':' not in x})[:40]
            e['collides_with'] = (e.get('collides_with', '') + '; ordinary in ' + ', '.join(langs[:8])).strip(' ;')
        exc = exceptions.get(e['id'], set())
        if e['match'] == 'anywhere' and exc:
            if len(exc) > MAX_EXCEPTIONS:
                e['match'] = 'word'             # too many real words contain it
                stats['switched to whole word'] += 1
            else:
                e['exceptions'] = sorted(exc)
        if e.get('ambiguous') and e['match'] == 'anywhere':
            e['match'] = 'word'
        del e['_bare']
        output.append(e)
        stats[('hate ' if e['category'] not in ('insult', 'profanity', 'sexual') else 'optional ') +
              ('ambiguous' if e.get('ambiguous') else 'clear')] += 1

    os.makedirs(os.path.join(ROOT, 'data', 'sources'), exist_ok=True)
    json.dump({'source': 'Wiktionary, via Kaikki.org (wiktextract), extraction of 30 October 2026',
               'license': 'words and classification by slurguard; Wiktionary CC BY-SA 4.0 cited as source',
               'entries': sorted(output, key=lambda e: e['id'])},
              open(os.path.join(ROOT, 'data', 'sources', 'wiktionary.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    langs = Counter(e['lang'] for e in output)
    cats = Counter(e['category'] for e in output)
    L = ['# Vocabulary drawn from Wiktionary', '', 'Produced by `tools/build_wiktionary.py`.', '',
         '%d entries, %d languages. %s' % (len(output), len(langs), dict(stats)), '',
         '| category | entries |', '|---|---|'] + ['| %s | %d |' % kv for kv in cats.most_common()] + [
        '', '| language | entries |', '|---|---|'] + ['| %s | %d |' % kv for kv in langs.most_common(60)]
    open(os.path.join(ROOT, 'docs', 'vocabulary.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('\n'.join(L[:12]))


if __name__ == '__main__':
    main()
