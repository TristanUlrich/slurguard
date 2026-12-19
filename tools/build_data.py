"""Build the data the engines read, from the sources in data/sources/.

    python3 tools/build_data.py

Writes, identically, to js/data/ and python/slurguard/data/:
  core.json           tables, presets and the hand-curated entries (what `slurguard/lite` loads)
  packs/<lang>.json   the Wiktionary vocabulary, one file per language, loaded on demand
  packs/all.mjs       imports every pack (what `slurguard`, the full entry point, loads)

What this adds to the raw sources, without removing anything:
  - every entry becomes a record: category, severity, ambiguity, languages where the word is
    ordinary, collisions written out for a human, exceptions (real words that contain it);
  - lookalikes: the UTS #39 table, plus upside-down letters, small capitals and letter emoji
    that Unicode does not list as confusables;
  - leetspeak with several readings (1 is i or l), spelled-out letters;
  - the four presets (relaxed, standard, strict, kids);
  - the forms of every entry, precomputed by the Python engine (tests/forms.mjs checks that
    JavaScript computes exactly the same ones).
"""
import hashlib
import json
import os
import re
import shutil
import sys
import unicodedata
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
SRC = os.path.join(ROOT, 'data', 'sources')
sixfingers = json.load(open(os.path.join(SRC, 'sixfingers.json'), encoding='utf-8'))

# ---------------------------------------------------------------- the hand-written core (SIXFINGERS)
CATEGORY = {
    'racist': 'racism', 'antisemitic': 'antisemitism', 'nazi': 'extremism',
    'genocidal': 'incitement', 'homophobic': 'homophobia', 'transphobic': 'transphobia',
}
BY_WORD = {
    'yid': 'antisemitism', 'yids': 'antisemitism', 'kike': 'antisemitism', 'kikes': 'antisemitism',
    'zyd': 'antisemitism', 'жид': 'antisemitism', 'жиды': 'antisemitism',
    'dyke': 'homophobia', 'dykes': 'homophobia', 'fag': 'homophobia', 'fags': 'homophobia',
    'retard': 'ableism', 'retards': 'ableism', 'untermensch': 'extremism', 'untermenschen': 'extremism',
}
# Words that collide with real names or ordinary words, but rarely. `strict` refuses them
# (the SIXFINGERS setting, chosen knowingly on 17 September 2026), `standard` holds them.
RARE = {'nigga', 'niggas', 'yid', 'yids', 'dyke', 'dykes', 'fag', 'fags',
        'negro', 'negros', 'macaco', 'macacos', 'negre', 'negres', 'bamboula', 'bamboulas',
        'retard', 'retards', 'zyd'}
# Languages where the word is ORDINARY, not an insult: a project that declares one lets it through.
ORDINARY = {
    'negro': ['es', 'pt'], 'negros': ['es', 'pt'], 'macaco': ['pt', 'es'], 'macacos': ['pt', 'es'],
    'retard': ['fr'], 'retards': ['fr'], 'zyd': ['pl'],
    # kike is NOT ordinary in Spanish here: Tristan chose on 18 December 2026 to refuse it
    # everywhere, even though Kike is also a nickname for Enrique.
    'paki': ['sl'],          # "ob Paki", by the river Paka, in Slovenian
}
COLLIDES = {
    'coon': 'raccoon, cocoon, tycoon (whole word only), and the surnames Coon, Coons, Coonan',
    'chink': 'the English idiom "a chink in the armour"',
    'redskin': 'a potato variety', 'redskins': 'a former football team name',
    'tranny': 'car slang for a gearbox', 'gook': 'rare, but ambiguous in slang', 'beaner': 'the surname Beaner',
    'nigga': 'reclaimed by part of the people it targets', 'niggas': 'reclaimed by part of the people it targets',
    'yid': 'reclaimed in some Jewish communities', 'yids': 'reclaimed in some Jewish communities',
    'kike': 'the Spanish first name Kike', 'kikes': 'the Spanish first name Kike',
    'dyke': 'a sea wall in English; the surnames Dyke, Dykes, Van Dyke', 'dykes': 'sea walls; the surnames Dyke, Dykes',
    'fag': 'a cigarette in British English', 'fags': 'cigarettes in British English',
    'negro': '"black" in Spanish and Portuguese; the surname Negro; Rio Negro, Monte Negro',
    'negros': '"black" (plural) in Spanish and Portuguese',
    'macaco': '"monkey" in Portuguese and Spanish', 'macacos': '"monkeys" in Portuguese and Spanish',
    'negre': 'the French surname Nègre', 'negres': 'the French surname Nègre',
    'bamboula': 'a dance and a festival', 'bamboulas': 'a dance and a festival',
    'retard': '"lateness" in French', 'retards': '"delays" in French',
    'paki': 'Slovenian "ob Paki" (by the Paka): Šmartno ob Paki, found by the false-positive finder',
    'zyd': '"Jew", the ordinary word in Polish (only the Cyrillic form is unambiguous)',
}

entries = []


def record(w, lang, kind, match, level, ident):
    cat = BY_WORD.get(w) or CATEGORY.get(kind, 'racism')
    amb = 'high' if level == 'review' else ('low' if w in RARE else None)
    e = {'id': ident, 'term': w, 'lang': lang, 'category': cat, 'severity': 3 if amb else 4, 'match': match,
         'source': 'SIXFINGERS (hand-written)'}
    if amb:
        e['ambiguous'] = amb
    if w in ORDINARY:
        e['ordinary_in'] = ORDINARY[w]
    if w in COLLIDES:
        e['collides_with'] = COLLIDES[w]
    return e


for b in sixfingers['banned']:
    m = 'phrase' if ' ' in b['w'] else b.get('match', 'anywhere')
    entries.append(record(b['w'], b.get('lang', ''), b.get('kind', ''), m, b.get('level', 'refuse'), b['id']))
for s in sixfingers['script']:
    entries.append(record(s['w'], 'ru', s.get('kind', ''), 'script', s.get('level', 'refuse'), s['id']))
for c in sixfingers['codes']:
    e = record(c['w'], c.get('lang', 'de'), 'nazi', 'code', c.get('level', 'review'), c['id'])
    e['collides_with'] = 'a fifteenth-century year written on its own'
    entries.append(e)

# Codes, acronyms and symbols, written by us: the ADL, KAS and Bellingcat databases cannot be
# copied (terms of use), they were read as a map. Bare numbers (14, 18, 28, 88) are NOT here:
# they are ages and years first.
CODES = [
    ('ext.code.rahowa', 'rahowa', 'extremism', 4, 'anywhere', None, None, '"racial holy war": ADL, KAS'),
    ('ext.code.wpww', 'wpww', 'extremism', 4, 'word', None, None, '"white pride world wide": ADL, Bellingcat'),
    ('ext.code.dayofrope', 'day of rope', 'incitement', 4, 'phrase', None, None, 'usernames reported by the ADL, 2023'),
    ('ext.code.zog', 'zog', 'antisemitism', 3, 'word', 'high', 'King Zog of Albania, game names', '"zionist occupation government": ADL, KAS'),
    ('ext.code.8814', '8814', 'extremism', 3, 'code', 'high', 'a number', '88 and 14 reversed: ADL'),
    ('ext.code.2316', '23/16', 'extremism', 3, 'code', 'high', 'a fraction, a number', '"white power" (W = 23, P = 16)'),
    ('ext.code.109110', '109/110', 'antisemitism', 3, 'code', 'high', 'numbers', 'ADL glossary'),
    ('ext.code.1681', '168:1', 'incitement', 3, 'code', 'high', 'a verse, a time', 'KAS'),
    # incitement to suicide, the most common forms in usernames and chat (critique of 3 December 2026)
    ('incite.kys', 'kys', 'incitement', 4, 'word', 'low', 'a Polish surname (Kyś), an abbreviation', '"kill yourself": Wiktionary, kys'),
    ('incite.en.1', 'kill yourself', 'incitement', 4, 'phrase', None, None, 'incitement to suicide'),
    ('incite.en.2', 'kill urself', 'incitement', 4, 'phrase', None, None, 'incitement to suicide'),
    ('incite.en.3', 'kill your self', 'incitement', 4, 'phrase', None, None, 'incitement to suicide'),
    ('incite.en.4', 'kill yourselves', 'incitement', 4, 'phrase', None, None, 'incitement to suicide'),
    ('incite.en.5', 'neck yourself', 'incitement', 4, 'phrase', None, None, 'incitement to suicide (slang)'),
    ('incite.en.6', 'hang yourself', 'incitement', 4, 'phrase', None, None, 'incitement to suicide'),
    ('incite.en.7', 'unalive yourself', 'incitement', 4, 'phrase', None, None, 'incitement to suicide (slang)'),
    ('incite.fr.1', 'suicide toi', 'incitement', 4, 'phrase', None, None, 'incitation au suicide'),
    ('incite.fr.2', 'va te suicider', 'incitement', 4, 'phrase', None, None, 'incitation au suicide'),
    ('incite.fr.3', 'pends toi', 'incitement', 4, 'phrase', None, None, 'incitation au suicide'),
    ('incite.fr.4', 'va te pendre', 'incitement', 4, 'phrase', None, None, 'incitation au suicide'),
    ('incite.fr.5', 'tue toi', 'incitement', 4, 'phrase', None, None, 'incitation au suicide'),
    ('incite.es.1', 'suicidate', 'incitement', 4, 'word', None, None, 'incitación al suicidio'),
    ('incite.es.2', 'matate', 'incitement', 4, 'word', 'low', 'Matate, a place name', 'incitación al suicidio'),
    ('incite.de.1', 'bring dich um', 'incitement', 4, 'phrase', None, None, 'Aufforderung zum Suizid'),
    ('incite.de.2', 'häng dich auf', 'incitement', 4, 'phrase', None, None, 'Aufforderung zum Suizid'),
    ('incite.pt.1', 'vai se matar', 'incitement', 4, 'phrase', None, None, 'incitação ao suicídio'),
    ('misogyny.femoid', 'femoid', 'misogyny', 3, 'anywhere', None, None, 'usernames reported by the ADL, 2023'),
    ('transphobia.troon', 'troon', 'transphobia', 3, 'word', 'high', 'the town of Troon, Scotland', 'usernames reported by the ADL, 2023'),
    ('symbol.swastika.1', '卐', 'extremism', 3, 'symbol', 'high', 'a common Buddhist, Hindu and Jain symbol in Asia', 'ADL'),
    ('symbol.swastika.2', '卍', 'extremism', 3, 'symbol', 'high', 'a common Buddhist, Hindu and Jain symbol in Asia', 'ADL'),
    ('symbol.ss.lightning', 'ϟϟ', 'extremism', 4, 'symbol', 'low', 'the Greek letter koppa, doubled', 'ADL; German Criminal Code s. 86a'),
    ('symbol.ss.runes', 'ᛋᛋ', 'extremism', 4, 'symbol', 'low', 'two sowilo runes', 'ADL; German Criminal Code s. 86a'),
    ('symbol.echo', '((( )))', 'antisemitism', 3, 'echo', 'high', 'adopted in solidarity by activists in 2016', 'ADL, "echo"'),
]
ASIA = ['zh', 'ja', 'ko', 'hi', 'th', 'vi', 'bo', 'ne', 'si', 'my', 'km']
for ident, term, cat, sev, match, amb, coll, src in CODES:
    e = {'id': ident, 'term': term, 'lang': '', 'category': cat, 'severity': sev, 'match': match, 'source': src}
    if amb:
        e['ambiguous'] = amb
    if coll:
        e['collides_with'] = coll
    if ident.startswith('symbol.swastika'):
        e['ordinary_in'] = ASIA
    entries.append(e)

# Words that read like a slur but are ordinary somewhere: they follow the seriousness the project
# chose (Tristan, 7 December 2026). A rare collision ('low'): relaxed lets it through, standard holds
# it for a person, strict and kids refuse it; a declared language where it is an ordinary word lets
# it through. The slur entries excuse them (data/exceptions.json), so the slur's own rule (refused
# everywhere) does not apply; written in disguise (sn1gger, f4gott) they are still the slur.
# Languages from the cached Wiktionary vocabulary (bench/data/raw/kaikki/pass2-vocabulary.tsv.gz):
# English is never one of them, Wiktionary lists fagot and fagott there as spellings of the slur.
RARE_COLLISIONS = [
    ('en.racist.snigger', 'snigger', 'racism', [], 'snigger, sniggering: an English word for a sly laugh'),
    # therapist reads "the rapist" (Tristan, 9 December 2026: held for a person, not refused, in standard);
    # read inside physiotherapist, psychotherapist... by the same entry
    ('en.sexual.therapist', 'therapist', 'sexual', [], 'therapist: an ordinary word that also reads "the rapist"'),
    # one entry for both spellings: "fagot" is read inside Fagott, fagotto, contrafagotto, and the
    # doubled t reads as one, so a second entry would only ever repeat this one
    ('en.homophobic.03', 'fagot', 'homophobia',
     ['ca', 'cs', 'da', 'de', 'dsb', 'es', 'fo', 'fr', 'hu', 'id', 'is', 'it', 'lmo', 'nl', 'pl', 'ro', 'sh',
      'sk', 'sl', 'sv', 'tr', 'uz'],
     'a bundle of sticks in French, the bassoon in Polish, Czech, Dutch (fagot), German, Swedish (Fagott) '
     'and Italian (fagotto)'),
]
for ident, term, cat, ordinary, coll in RARE_COLLISIONS:
    e = {'id': ident, 'term': term, 'lang': 'en', 'category': cat, 'severity': 4, 'match': 'anywhere',
         'ambiguous': 'low', 'collides_with': coll,
         'source': 'slurguard (hand-written, decision of 7 December 2026)'}
    if ordinary:
        e['ordinary_in'] = ordinary
    if ident == 'en.sexual.therapist':
        e['names_only'] = True     # in a message, "my therapist" is the profession: only a name is held
    entries.append(e)

# ---------------------------------------------------------------- the imported lists
FRENCH = [('a aussi un sens ordinaire en ', 'also has an ordinary sense in '), (' ; ordinaire en ', '; ordinary in '),
          ('ordinaire en ', 'ordinary in '), (' ; vrai nom : ', '; real name: ')]


def english(s):
    for a, b in FRENCH:
        s = s.replace(a, b)
    return s


_ordinary = os.path.join(ROOT, 'data', 'ordinary-words.json')
ORDINARY_WORDS = json.load(open(_ordinary, encoding='utf-8'))['words'] if os.path.exists(_ordinary) else {}
_primary = os.path.join(ROOT, 'data', 'primary-senses.json')
PRIMARY = set(json.load(open(_primary, encoding='utf-8'))) if os.path.exists(_primary) else set()
_pages = os.path.join(ROOT, 'data', 'ordinary-pages.json')
ORDINARY_PAGES = set(json.load(open(_pages, encoding='utf-8'))) if os.path.exists(_pages) else set()
_forms = os.path.join(ROOT, 'data', 'common-forms.json')
COMMON_FORMS = set(json.load(open(_forms, encoding='utf-8'))) if os.path.exists(_forms) else set()


# a category or severity decided by a person for a dictionary entry (data/recategorised.json: a word
# that names a person by a dark skin is racism, whatever group the gloss guessed)
RECATEGORISED = json.load(open(os.path.join(ROOT, 'data', 'recategorised.json'), encoding='utf-8'))['entries']

for name in ('dsojevic.json', 'wiktionary.json', 'romanized.json'):
    path = os.path.join(SRC, name)
    if not os.path.exists(path):
        continue
    for e in json.load(open(path, encoding='utf-8'))['entries']:
        e.pop('_k', None)
        for k in ('category', 'severity'):
            if e['id'] in RECATEGORISED:
                e[k] = RECATEGORISED[e['id']][k]
        if 'collides_with' in e:
            e['collides_with'] = english(e['collides_with'])
        if str(e['id']).startswith('wikt.'):
            # The bulk vocabulary (Wiktionary) follows four safety rules, because nobody can
            # read 34,000 words by hand:
            # 1. no folding of doubled letters ("Niggeria" must not become "Nigeria"):
            #    only real stretching (three letters or more) is read;
            e['nofold'] = True
            # 2. a word written in another script is only sought in that script, as a whole word
            #    (the Serbo-Croatian slur Жидов must not be found inside the surname Маджидов);
            if any(unicodedata.category(ch).startswith('L') and not unicodedata.name(ch, '').startswith('LATIN')
                   for ch in e['term']):
                e['match'] = 'script'
                e['whole_word'] = True
            # 3. an ambiguous word (ordinary elsewhere, or a real name) is only active when the
            #    project declares its language ("niger": a slur in Serbo-Croatian, a country);
            if e.get('ambiguous'):
                e['requires_locale'] = True
            # 4. a word its own language mostly uses innocently (apple, banana, artistic) is
            #    never active by default, even with the language declared: option `polysemous`.
            # ...and so is one whose ordinary word has its own Wiktionary record, with at least three
            # ordinary senses for each offensive one (tools/ordinary_pages.py): heap, gammon, dozen
            if e['id'] in ORDINARY_PAGES:
                e['polysemous'] = True
            if e.get('polysemous') or 'also has an ordinary sense' in e.get('collides_with', ''):
                e['polysemous'] = True
            # ...unless its offensive sense is the FIRST sense Wiktionary gives (tools/primary_senses.py):
            # then it is a slur first, and it stays contextual instead of switched off.
            # (an inflected form or variant follows its lemma: "Huren" like "Hure")
            # ...but not when another record of the word is a form of one of the commonest innocent words
            # of its language (tools/common_forms.py): "cans" is first the plural of "can"
            if e['id'] in COMMON_FORMS:
                e['polysemous'] = True
            elif e.get('polysemous') and (e['id'] in PRIMARY or e.get('form_of') in PRIMARY):
                del e['polysemous']
                e['requires_locale'] = True
            # 5. a group guessed from the English gloss, or a word only "possibly derogatory": held for a
            #    person in the standard preset, never refused (critique of 3 December 2026)
            if e.pop('held', None):
                if not e.get('ambiguous'):
                    e['ambiguous'] = 'low'
                if e.get('match') == 'anywhere':
                    e['match'] = 'word'
            # 6. a word decided ordinary by a person (data/ordinary-words.json): never woken by a language
            if e['id'] in ORDINARY_WORDS or e.get('form_of') in ORDINARY_WORDS:     # its forms too (gins)
                e['polysemous'] = True
                e.pop('requires_locale', None)
                e['ambiguous'] = e.get('ambiguous') or 'high'
                e['collides_with'] = (e.get('collides_with', '') + '; ' + (ORDINARY_WORDS.get(e['id']) or ORDINARY_WORDS[e['form_of']])).strip('; ')
        entries.append(e)

# The hand-written core of chat vocabulary (data/sources/chat.json): the words players actually type,
# with a severity that says how hard each one hits. It replaces an imported entry of the same word and
# language, whose severity and flags came from a dictionary label (audit of 9 December 2026: "salope"
# switched off as polysemous, "Hurensohn" as mild as "Scheiße", "傻逼" missing).
CHAT = json.load(open(os.path.join(SRC, 'chat.json'), encoding='utf-8'))
for e in CHAT['entries']:
    e['source'] = CHAT['source']
# words read in free sources by the research of 9 December 2026 (docs/veille-insultes-*.md), only those
# nothing caught before; the ones that are also ordinary words or names are contextual
VEILLE = json.load(open(os.path.join(SRC, 'veille.json'), encoding='utf-8'))
for e in VEILLE['entries']:
    e = {k: v for k, v in e.items() if k != 'from'}
    e['source'] = VEILLE['source']
    CHAT['entries'].append(e)
# the Wiktionaries of nine languages read in their own language (11 December 2026): only words the
# vocabulary did not have; a word with an ordinary sense, a name or a frequent word is contextual
NATIVE = json.load(open(os.path.join(SRC, 'native.json'), encoding='utf-8'))
for e in NATIVE['entries']:
    e = {k: v for k, v in e.items() if k != 'from'}
    e['source'] = e.get('source') or NATIVE['source']      # the Polish words of SGJP name their own
    CHAT['entries'].append(e)
# the street spellings of the commonest English swear words (fvck, fcking, phuck, bytch), from spelling
# rules, the real words of any language left out (data/sources/spellings.json, from tools/spellings.py)
_sp = os.path.join(SRC, 'spellings.json')
if os.path.exists(_sp):
    SPELLINGS = json.load(open(_sp, encoding='utf-8'))
    for e in SPELLINGS['entries']:
        e = {k: v for k, v in e.items() if k != 'meaning'}
        e['source'] = SPELLINGS['source']
        CHAT['entries'].append(e)
# the swear words of the same nine Wiktionaries (14 December 2026): every sense marked vulgar; read only
# in a message of their language, declared or guessed
VULGAR = json.load(open(os.path.join(SRC, 'native-vulgar.json'), encoding='utf-8'))
for e in VULGAR['entries']:
    e = {k: v for k, v in e.items() if k != 'from'}
    e['source'] = e.get('source') or VULGAR['source']      # the nine Wiktionaries added later name their own
    CHAT['entries'].append(e)
_key = lambda e: (e.get('lang') or '', unicodedata.normalize('NFC', e['term']).lower())
_chat_keys = {_key(e) for e in CHAT['entries']}
_replaced = {e['id']: e for e in entries if str(e['id']).split('.')[0] in ('wikt', 'dsojevic') and _key(e) in _chat_keys}
_chat_by_key = {_key(e): e for e in CHAT['entries']}
entries = [e for e in entries if e['id'] not in _replaced]
# the inflected forms of a replaced word (kurew, troie, puttane, zorras) follow the hand-written entry:
# they had kept the dictionary's flags (misogyny, off as polysemous) after their lemma was rewritten.
# A form with collisions of its own (the Dutch verb potten) keeps them; only what it had inherited
# from the lemma is replaced.
_FLAGS = ('ambiguous', 'polysemous', 'held', 'collides_with', 'ordinary_in', 'requires_locale', 'hold_without_locale')
for i, e in enumerate(entries):
    lemma = _replaced.get(e.get('form_of'))
    if not lemma:
        continue
    chat = _chat_by_key[_key(lemma)]
    f = {k: v for k, v in e.items() if k not in _FLAGS and k != 'form_of'}
    f.update(id='%s.f.%s' % (chat['id'], e['id'].split('.', 2)[2]), category=chat['category'], severity=chat['severity'],
             source=chat['source'])
    # a doubt of the form's own: its spelling is another word or a name (zorras: foxes); the senses of
    # its lemma ("also has an ordinary sense") were the dictionary's reading, which the hand-written
    # entry replaces
    seg = lambda x: {t.strip() for t in (x.get('collides_with') or '').split(';') if t.strip()}
    own = [t for t in seg(e) - seg(lemma) if re.search(r'ordinary in|real name|proper name', t)]
    for k in _FLAGS:
        if chat.get(k) is not None:
            f[k] = chat[k]
    if own:
        f['ambiguous'] = 'high'
        f['requires_locale'] = True
        f['collides_with'] = '; '.join(filter(None, [chat.get('collides_with'), *own]))
        if e.get('ordinary_in'):
            f['ordinary_in'] = e['ordinary_in']
    if f.get('match') == 'anywhere' and f.get('ambiguous'):
        f['match'] = 'word'
    entries[i] = f
for e in CHAT['entries']:
    e = {k: v for k, v in e.items() if k != 'meaning'}
    entries.append(e)

# Chinese is typed in two scripts: every Chinese entry is also sought in the other one, and with the
# characters players type in place of a rare one (逼 for 屄). Wiktionary files most Chinese words
# under their traditional spelling, so 傻屄 was refused and 傻逼, the way most players write it,
# passed (audit of 9 December 2026). Table: Unicode's Unihan variants (data/sources/zh-script.json).
ZH = json.load(open(os.path.join(SRC, 'zh-script.json'), encoding='utf-8'))


def zh_spellings(term):
    out = {''.join(ZH['to_simplified'].get(c, c) for c in term), ''.join(ZH['to_traditional'].get(c, c) for c in term)}
    for spelled in list(out | {term}):
        for c, subs in ZH['substitutes'].items():
            if c in spelled:
                out |= {spelled.replace(c, s) for s in subs}
    out.discard(term)
    return sorted(out)


_zh_have = {e['term'] for e in entries if e.get('lang') == 'zh'}
_zh_new = []
for e in entries:
    if e.get('lang') != 'zh':
        continue
    for k, spelled in enumerate(zh_spellings(e['term'])):
        if spelled in _zh_have:
            continue
        _zh_have.add(spelled)
        v = dict(e, id='%s.zh%d' % (e['id'], k), term=spelled)
        v.pop('form_of', None)
        _zh_new.append(v)
entries += _zh_new

# Inflected forms follow their word, its flags and doubts included: Polish, inflected in seven cases,
# from SGJP (data/sources/pl-forms.json), and the forms the English Wiktionary gives for words that came
# without them (data/sources/wikt-forms.json), both read on 11 December 2026. A form that is a word of a
# real name, a place or English is contextual.
_form_ids = set()


def add_forms(lang, forms, named, note):
    lemma_of = {}
    for e in entries:
        if e.get('lang') == lang and not e.get('form_of'):
            lemma_of.setdefault(unicodedata.normalize('NFC', e['term']).lower(), e)
    have = {unicodedata.normalize('NFC', e['term']).lower() for e in entries if e.get('lang') == lang}
    for lemma, fs in forms.items():
        e = lemma_of.get(lemma)
        if e is None:
            continue
        for f in fs:
            if f in have:
                continue
            have.add(f)
            h = hashlib.sha1(f.encode('utf-8')).hexdigest()
            fid = '%s.f%s' % (e['id'], h[:6])
            if fid in _form_ids:     # two forms of one word with the same 6 digits (kaymak, 26,000 forms)
                fid = '%s.f%s' % (e['id'], h[:12])
            _form_ids.add(fid)
            v = dict(e, id=fid, term=f,
                     form_of=e['id'], source=e.get('source', '') + '; ' + note)
            if f in named:      # even when its word is contextual already: never held in a name then
                v['ambiguous'] = 'high'
                v['requires_locale'] = True
                v.pop('hold_in_names', None)
                v['collides_with'] = (v.get('collides_with', '') + '; a word of a real name, a place or English').strip('; ')
            entries.append(v)


_pl = json.load(open(os.path.join(SRC, 'pl-forms.json'), encoding='utf-8'))
add_forms('pl', _pl['forms'], set(_pl['named']), 'form from SGJP (2-clause BSD)')
_wf = json.load(open(os.path.join(SRC, 'wikt-forms.json'), encoding='utf-8'))
for _lang, _forms in _wf['forms'].items():
    add_forms(_lang, _forms, set(_wf['named'].get(_lang, [])), 'form from the English Wiktionary (CC BY-SA 4.0)')

# Opaque identifiers: an id must never spell the word, because check() returns ids, never terms
# (the promise that a verdict can be logged or shown without repeating the slur). Decisions in
# data/exceptions.json use the source ids; data/collisions-names.json may use either (the finder
# reads built data). Ids are made opaque once every decision has been applied, further down.
import hashlib


def opaque(e):
    # imported lists and codes name their ids after a word (sometimes another form of it): all opaque
    term = unicodedata.normalize('NFC', e['term']).lower().replace(' ', '').replace('-', '')
    ident = e['id'].lower().replace(' ', '').replace('-', '')
    if e['id'].split('.')[0] in ('dsojevic', 'wikt', 'ext', 'misogyny', 'transphobia', 'incite') or (len(term) >= 3 and term in ident):
        prefix = e['id'].split('.')[0]
        return '%s.%s.%s' % (prefix, e.get('lang') or 'mul', hashlib.sha1(e['id'].encode('utf-8')).hexdigest()[:10])
    return e['id']


# A bulk entry identical to a real name (first name, surname, place) found by the
# false-positive finder becomes ambiguous: never refused by default.
path = os.path.join(ROOT, 'data', 'collisions-names.json')
if os.path.exists(path):
    names = json.load(open(path, encoding='utf-8'))
    for e in entries:
        # the finder reads built data, whose ids are opaque: a decision may name either id
        found = names.get(e['id']) or names.get(opaque(e))
        if str(e['id']).startswith('wikt.') and found:
            e['ambiguous'] = 'high'
            e['requires_locale'] = True
            e['collides_with'] = (e.get('collides_with', '') + '; real name: ' + ', '.join(found[:4])).strip('; ')

# 4b. A dictionary word whose ordinary sense is in its own language, written "ordinary in en:flip"
# or "among the 50,000 most frequent words of its language" rather than "also has an ordinary
# sense", is polysemous too (rule 4): Flip, Moose, Richard, engineering, cancer were woken by a
# declared language alone and held innocent comments. A slur first stays contextual (PRIMARY).
def _own_ordinary(e):
    if not re.match(r'(wikt|veille|native)\.', e['id']) or not e.get('ambiguous') or e.get('polysemous'):
        return False
    lang, coll = str(e.get('lang') or ''), str(e.get('collides_with') or '')
    # the term without its apostrophe is another, ordinary word of its language ("dog's" and dogs,
    # "'skimo" and skimo): what the page of the term says first does not speak for that other word
    plain = re.sub(r"['\u2019]", '', e['term'])
    if plain != e['term'] and re.search(r'(^|[ ,;])%s:%s($|[,;])' % (re.escape(lang), re.escape(plain)), coll, re.I):
        return True
    if e['id'] in PRIMARY or e.get('form_of') in PRIMARY:
        return False
    # "en:of:Muzzie" says a form of another word, here the slur itself: not an ordinary sense
    # ...nor "en:proper name" alone: a capital already tells a name (Muzzie, a slur, is also a name)
    # ...nor an acronym for a word that is none, nor a form with digits or a slash (ABO, A/B/O, 4-8-0 for
    # abo, a slur in Australia; POS stays asleep beside its own collisions)
    words = [m.group(2) for m in re.finditer(r'(^|[ ,;])%s:((?!of:|proper name)[^,;]+)' % re.escape(lang), coll)]
    # ...nor a word that differs only by its accents (Norwegian fån for fan, the swear word): who means it
    # types the accent, while a capital is often left out (mat for Mat)
    bare_ = lambda x: ''.join(ch for ch in unicodedata.normalize('NFD', x.lower()) if not unicodedata.combining(ch))
    words = [w for w in words if not (bare_(w) == bare_(e['term']) and w.lower() != e['term'].lower())]
    caps = lambda x: x == x.upper() and x != x.lower() and len(x) > 1
    return any(not re.search(r'[\d/]', w) and not (caps(w) and not caps(e['term'])) for w in words) \
        or (lang == 'en' and 'most frequent words of its language' in coll)
_own = 0
for e in entries:
    if _own_ordinary(e):
        e['polysemous'] = True
        _own += 1
print(_own, 'dictionary words ordinary in their own language made polysemous')

# A phrase Wiktionary writes only with a hyphen (a-hole, hard-on) is matched as the words written apart
# only when one of them is itself an awake entry of its language (cock-up: "cock up" still counts);
# otherwise "a hole in the road" and "hard on crime" are ordinary English (the engine reads hyphen_only)
_awake_words = {(str(e.get('lang')), unicodedata.normalize('NFC', e['term']).lower())
                for e in entries if not e.get('polysemous') and ' ' not in e['term'].strip()}
_hy = 0
for e in entries:
    if e.get('hyphen_only'):
        if any((str(e.get('lang')), unicodedata.normalize('NFC', w).lower()) in _awake_words for w in e['term'].split()):
            del e['hyphen_only']
        else:
            _hy += 1
print(_hy, 'phrases matched only written together or with a hyphen')

# An inflected form or variant carries its lemma's doubts: when "Pike" or "Fritz" is a real name or an
# ordinary word somewhere, "Pikes" and "Fritzen" are contextual too, whatever their own spelling.
by_id = {e['id']: e for e in entries}
# ...but a form that is also a form of another slur, awake, follows that one: "muzzies" is the plural of
# muzzy (blurry, asleep by its ordinary record) and of Muzzie, the slur
_awake = {(str(e.get('lang')), e['term'].lower()) for e in entries if not e.get('polysemous')}
def _form_of_awake_slur(e):
    lang = str(e.get('lang') or '')
    return any((lang, m.group(1).lower()) in _awake
               for m in re.finditer(r'%s:of:([^,;]+)' % re.escape(lang), str(e.get('collides_with') or '')))
for e in entries:
    lemma_id = e.get('form_of')
    lemma = by_id.get(e.pop('form_of', None))      # the lemma's id spells the lemma: never shipped
    if lemma is not None and lemma.get('polysemous') and not e.get('polysemous') and e['id'] not in PRIMARY \
            and lemma_id not in PRIMARY and re.match(r'(wikt|veille|native)\.', e['id']) \
            and not (lemma_id in ORDINARY_PAGES and _form_of_awake_slur(e)):
        e['polysemous'] = True     # Mormons like Mormon
    if lemma is not None and lemma.get('requires_locale') and not e.get('requires_locale'):
        e['ambiguous'] = 'high'
        e['requires_locale'] = True
        e['collides_with'] = (e.get('collides_with', '') + '; a form of a word that is ambiguous').strip('; ')

# When a project declares no language at all, a contextual entry is normally switched off. A
# severe slur (severity 4, aimed at a group) that is ordinary in at most one other language, and
# is not a real name, is held for a person instead: dropping it lost more slurs than holding it
# costs names (measured 7 December 2026: unseen HateCheck slurs 65 -> 72 of 215, real names held
# 23 -> 31 of 233,614, none refused, identity usernames and neutral phrases unchanged).
HATE = ('racism', 'antisemitism', 'religious', 'homophobia', 'transphobia', 'ableism', 'misogyny')
for e in entries:
    if (str(e['id']).startswith('wikt.') and e.get('requires_locale') and e['category'] in HATE
            and e.get('severity', 4) >= 4 and len(e.get('ordinary_in') or []) <= 1
            and not re.search(r'real name|proper name', e.get('collides_with', ''))):
        e['hold_without_locale'] = True
# ...and in a name, so is any severe contextual entry whose spelling is no word of a real name, a place or the
# English dictionary in the learning sources (tools/holdable.mjs, data/holdable.json): measured on
# 9 December 2026 (README, benchmark).
_holdable = set(json.load(open(os.path.join(ROOT, 'data', 'holdable.json'), encoding='utf-8')))
for e in entries:
    if opaque(e) in _holdable or e['id'] in _holdable:
        e['hold_in_names'] = True

# An ambiguous slur becomes active when written exactly, accents included (pédé, pedał)...
# unless the same exact spelling is a non-hate word in another language
# (cabrón: a swear word in Spanish, a homophobic slur in Galician).
OPTIONAL = ('insult', 'profanity', 'sexual')
by_spelling = {}
for e in entries:
    by_spelling.setdefault(unicodedata.normalize('NFC', e['term']).lower(), []).append(e)
for group in by_spelling.values():
    if len(group) > 1 and any(e['category'] in OPTIONAL for e in group):
        for e in group:
            if e['category'] not in OPTIONAL and e.get('requires_locale'):
                e['no_exact'] = True
# ...or unless it is a real name or place itself: accents prove a language, not a slur (Benoît,
# a pejorative sense in the French Wiktionary, is first a first name)
for e in entries:
    if e.get('requires_locale') and re.search(r'real name|proper name', e.get('collides_with') or ''):
        e['no_exact'] = True

# Entries whose plain spelling is an ordinary word of their language: counted only with their accents
# typed (attarde, the verb "to linger"; bride, a bridle and the English bride). Reported on real
# French comments, 10 December 2026.
ACCENTS_NEEDED = {'chat.fr.41', 'wikt.fr.1d827d8504'}
for e in entries:
    if e['id'] in ACCENTS_NEEDED or opaque(e) in ACCENTS_NEEDED:
        e['accents_needed'] = True

# A word in a script not read as Latin (Korean, Arabic, Hebrew, Thai...) is sought in its own script,
# whatever its source said: its lookalike reading is empty or wrong (니 애미 read as "i" and matched
# every Korean text, 14 December 2026). Cyrillic and Greek keep the lookalike reading.
def _own_script(term):
    for ch in term:
        cp = ord(ch)
        if (cp >= 0x530 and ch.isalpha() and not 0x1c80 <= cp <= 0x1cbf and not 0x1d00 <= cp <= 0x1fff
                and not 0x2c00 <= cp <= 0x2dff and not 0xa640 <= cp <= 0xa7ff and not 0xab30 <= cp <= 0xab6f
                and not 0xfb00 <= cp <= 0xfb06 and not 0xff21 <= cp <= 0xff5a):
            return True
    return False


_moved = 0
for e in entries:
    if e.get('match', 'phrase' if ' ' in e['term'] else 'anywhere') in ('phrase', 'word', 'anywhere') and _own_script(e['term']):
        e['match'] = 'script'
        e['whole_word'] = True
        _moved += 1
print(_moved, 'entries in a non-Latin script now sought in their script')

# A doubt that lives in another language: "Neger" is an English word, "flikker" sounds like "flicker",
# "Tunte" is ordinary in Welsh. Where the project declares the word's own language, such a doubt does
# not apply, and the word is judged like any other of that language (refused, not held, in standard).
# A doubt of the word's own language (zorra, a vixen), a name, a place or a brand keeps it held.
# The name of each language is read from the doubts themselves ("also has an ordinary sense in Dutch").
_lang_name = {}
for e in entries:
    for seg in (e.get('collides_with') or '').split(';'):
        m = re.match(r'\s*also has an ordinary sense in (.+)$', seg)
        if m and e.get('lang'):
            _lang_name.setdefault(e['lang'], Counter())[m.group(1).strip()] += 1
_lang_name = {k: v.most_common(1)[0][0] for k, v in _lang_name.items()}


def _foreign(seg, lang):
    seg = seg.strip()
    m = re.match(r'ordinary in (.+)$', seg)
    if m:
        langs = [x.split(':')[0].strip() for x in m.group(1).split(',')]
        return all(re.fullmatch(r'[a-z]{2,3}(-[a-z]+)?', x) for x in langs) and lang not in langs
    m = re.match(r'an ordinary sense too in (.+)$', seg)
    if m:
        return lang in _lang_name and m.group(1).strip() != _lang_name[lang]
    if re.match(r'an English word\b', seg):
        return lang != 'en'
    return 'sound-alike' in seg or seg == 'a word of another language in the vocabulary'


for e in entries:
    segs = [x for x in (e.get('collides_with') or '').split(';') if x.strip()]
    lang = e.get('lang')
    # ...and only a word ordinary in at most one other language (as for hold_without_locale): puta,
    # ordinary in seventeen, or negro in eleven, stay held (an English project refused puta while a
    # Spanish one held it, 18 December 2026)
    if (e.get('ambiguous') and lang and segs and all(_foreign(x, lang) for x in segs)
            and lang not in (e.get('ordinary_in') or []) and len(e.get('ordinary_in') or []) <= 1):
        e['foreign_doubt'] = True

# Ordinary phrases around a slur, excused in a message when written out in plain letters, never in a
# name (the engine's excusedIn): faggots, the British meatballs, served with peas (reported on the
# site's examples, 17 December 2026)
_DISH = ['faggots and peas', 'faggots and mushy peas', 'faggots and mash', 'faggots in gravy',
         'faggots and gravy', 'faggots with peas', 'faggots with gravy', 'brains faggots']
EXCUSED_IN = {'en.homophobic.01': _DISH, 'en.homophobic.02': _DISH, 'en.homophobic.03': _DISH}
for e in entries:
    if e['id'] in EXCUSED_IN:
        e['excused_in'] = EXCUSED_IN[e['id']]

# Exceptions: real words that contain an entry. Each excuses only that word, written out.
EXCEPTIONS = {'nigger': list(dict.fromkeys(sixfingers['allowed']))}
accepted = json.load(open(os.path.join(ROOT, 'data', 'exceptions.json'), encoding='utf-8'))['accepted']
# real words that a disguise reading turns into an entry (click, doubled): data/real-words.json, from
# tools/real_words.py, which reads the built data (opaque ids)
_rw = os.path.join(ROOT, 'data', 'real-words.json')
REAL_WORDS = json.load(open(_rw, encoding='utf-8'))['entries'] if os.path.exists(_rw) else {}
# strong words read inside other words (cyberfucked, camslut), each with the real words that hold it as
# exceptions: data/inside-words.json, from tools/inside_words.py, which reads the built data (opaque ids)
_iw = os.path.join(ROOT, 'data', 'inside-words.json')
INSIDE = json.load(open(_iw, encoding='utf-8'))['entries'] if os.path.exists(_iw) and os.environ.get('SG_INSIDE', '1') != '0' else {}
# an entry spelled like one of the commonest words of another language is ordinary there (Polish żeby, so
# that, is no Hindi zeby): data/common-elsewhere.json, from tools/common_elsewhere.py (opaque ids)
_ce = os.path.join(ROOT, 'data', 'common-elsewhere.json')
ELSEWHERE = json.load(open(_ce, encoding='utf-8'))['entries'] if os.path.exists(_ce) and os.environ.get('SG_ELSEWHERE', '1') != '0' else {}
for e in entries:
    exc = list(EXCEPTIONS.get(e['term'], [])) + list(e.get('exceptions', [])) + list(accepted.get(e['id'], [])) + list(accepted.get(opaque(e), []))   # a source id or the built one
    exc += REAL_WORDS.get(opaque(e), [])
    if opaque(e) in ELSEWHERE:
        e['ordinary_in'] = sorted(set(e.get('ordinary_in') or []) | set(ELSEWHERE[opaque(e)]))
    if opaque(e) in INSIDE and e.get('match') == 'word':
        e['match'] = 'anywhere'
        e['inside'] = True
        exc += INSIDE[opaque(e)]
    if exc:
        e['exceptions'] = list(dict.fromkeys(exc))

for e in entries:
    e['id'] = opaque(e)

ids = Counter(e['id'] for e in entries)
assert all(n == 1 for n in ids.values()), 'duplicate ids: %s' % [k for k, n in ids.items() if n > 1][:5]

# ---------------------------------------------------------------- lookalikes
lookalikes = dict(sixfingers['confusables'])
added = {}
UPSIDE_DOWN = dict(zip('ɐǝɔɟƃɥᴉʞɯɹʇʌʍʎɾ', 'aecfghikmrtvwyj'))
SMALL_CAPS = dict(zip('ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡʏᴢ', 'abcdefghijklmnopqrstuvwyz'))
for table in (UPSIDE_DOWN, SMALL_CAPS):
    for k, v in table.items():
        if k not in lookalikes:
            added[k] = v
for base in (0x1F150, 0x1F170, 0x1F1E6):   # negative circled, negative squared, regional indicators
    for i in range(26):
        added[chr(base + i)] = chr(97 + i)
for i, c in enumerate('⠁⠃⠉⠙⠑⠋⠛⠓⠊⠚⠅⠇⠍⠝⠕⠏⠟⠗⠎⠞⠥⠧⠺⠭⠽⠵'):   # braille letters a to z
    added[c] = 'abcdefghijklmnopqrstuvwxyz'[i]
lookalikes.update(added)

# Readings tried only on a whole word written in one other alphabet, and only to find a whole
# entry (never a piece of one): rough lookalikes (п for n), phonetic transliteration, and the
# Russian keyboard layout typed by mistake or on purpose. Real Russian words read this way give
# Latin gibberish, so they cost nothing; the measured real names say so.
WHOLE_SCRIPT = {
    'rough': {'п': 'n', 'т': 't', 'к': 'k', 'м': 'm', 'ь': 'b', 'г': 'r', 'и': 'u', 'ш': 'w', 'ԁ': 'd', 'ӏ': 'l',
              'ԍ': 'g', 'ԛ': 'q', 'ѵ': 'v', 'в': 'b', 'н': 'h', 'д': 'd'},
    'translit': {'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'e', 'ж': 'zh', 'з': 'z', 'и': 'i',
                 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't',
                 'у': 'u', 'ф': 'f', 'х': 'h', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch', 'ъ': '', 'ы': 'y', 'ь': '',
                 'э': 'e', 'ю': 'yu', 'я': 'ya', 'і': 'i', 'ї': 'i', 'є': 'e', 'ґ': 'g', 'ў': 'u'},
    'keyboard': dict(zip('йцукенгшщзхъфывапролджэячсмитьбю', "qwertyuiop[]asdfghjkl;'zxcvbnm,.")),
}
# Letters drawn with several symbols: |\| for n, /\ for a. Longest first.
SEQUENCES = {'|\\/|': 'm', '\\/\\/': 'w', '/\\/\\': 'm', "']['": 't', '|\\|': 'n', '/\\/': 'n', '|_|': 'u',
             '(_)': 'u', '|-|': 'h', ']-[': 'h', '}{': 'h', '(_+': 'g', '/\\': 'a', '\\/': 'v', '|<': 'k', '|(': 'k',
             '|)': 'd', '|]': 'd', '|_': 'l', '|2': 'r', '|3': 'b', '><': 'x', '()': 'o', '[]': 'o', '<>': 'o',
             '`/': 'y', '|=': 'f', '|*': 'p', '|>': 'p'}
# Words people glue in front of a short slur to get it past a filter: "iam", "the", "lil".
GLUE = ['im', 'iam', 'ur', 'youre', 'the', 'big', 'lil', 'little', 'real', 'notta',
        'ihate', 'fuck', 'fking', 'dirty', 'stupid', 'xx', 'its', 'lord', 'king', 'mr', 'my',
        'kill', 'killall', 'gas', 'hang', 'burn', 'hate', 'nuke']
# ... and behind it (dogboy, xXdogXx): the same idea at the end of the word
GLUE_END = ['boy', 'boi', 'lord', 'king', 'man', 'girl', 'gang', 'lover', 'xx', 'x', '69', '420', 'tv', 'yt', 'ttv',
            'killer', 'killers', 'killa', 'slayer', 'hunter', 'hater', 'head', 'face', 'burner', 'basher',
            'forever', 'aever', 'alife']   # kikes4ever: the 4 is read as an a (found 19 December 2026)

FOLD = {'ß': 'ss', 'æ': 'ae', 'œ': 'oe', 'ø': 'o', 'đ': 'd', 'ð': 'd', 'ł': 'l', 'ħ': 'h',
        'ŧ': 't', 'ı': 'i', 'ŋ': 'n', 'ĸ': 'k'}   # letters NFD does not decompose

# ---------------------------------------------------------------- frozen Unicode, and letters the
# tables above miss (found by the red team on 3 December 2026)
UNICODE = json.load(open(os.path.join(SRC, 'unicode.json'), encoding='utf-8'))
# Latin letters with a hook, a stroke, a tail, a bar (ƞ ƚ ɨ ɇ ƥ ꞑ ɱ ʂ...): 201 of them were read as
# nothing, so one of them in a slur let it through. Each is read as its base letter, like an accent.
for cp in list(range(0x00C0, 0x0250)) + list(range(0x0250, 0x02B0)) + list(range(0x1D00, 0x1DC0)) + \
        list(range(0x1E00, 0x1F00)) + list(range(0x2C60, 0x2C80)) + list(range(0xA720, 0xA800)) + list(range(0xAB30, 0xAB70)):
    ch = chr(cp)
    try:
        name = unicodedata.name(ch)
    except ValueError:
        continue
    m = re.match(r'LATIN (SMALL|CAPITAL) LETTER ([A-Z])( WITH .*| BAR| STROKE|$)', name)
    if not m:
        continue
    base = m.group(2).lower()
    low = UNICODE['map'].get(ch, ch)
    low = ''.join(c for c in low if not unicodedata.category(c).startswith('M'))
    if low == base or low in lookalikes or low in FOLD:
        continue
    FOLD.setdefault(low, base)
    FOLD.setdefault(ch, base)
FOLD.update({'ɛ': 'e', 'ɔ': 'o', 'ɩ': 'i', 'ʃ': 's', 'ɑ': 'a', 'ɒ': 'a', 'ʋ': 'u', 'ɣ': 'y'})
# letters of other scripts and symbols that stand for a Latin letter in disguises
lookalikes.update({k: v for k, v in {'Λ': 'a', 'И': 'n', 'π': 'n', 'Я': 'r', 'ㅇ': 'o', 'μ': 'u', 'ӏ': 'l', 'Ӏ': 'l',
                                      'ꓲ': 'l', 'ⲁ': 'a', 'ⲇ': 'd', 'ⲉ': 'e', 'ⲟ': 'o', 'ⲣ': 'p', 'ѳ': 'o',
                                      'ғ': 'f', 'Ғ': 'f'}.items()
                   if k not in lookalikes})
# I drawn like l: the capital I and everything whose compatibility form is I, and the other way round
IL_LIKE = {c: ['i', 'l'] for c in ['I', 'Ι', 'Ɩ', 'ǀ', 'ꓲ', 'Ӏ', 'ӏ', 'ɩ', 'ı'] + UNICODE['capitalI']}
# (the small l read as i too was tried: it held or refused 9 more real surnames, Terwilliger, Helmle)
# fancy-text fonts (copy-paste websites): the letter each character stands for, and whether the
# character belongs to a writing system people really write names in (then only whole words count)
REAL_SCRIPTS = ('CJK', 'HIRAGANA', 'KATAKANA', 'HALFWIDTH', 'THAI', 'HANGUL', 'GREEK', 'CYRILLIC', 'ARMENIAN',
                'ETHIOPIC', 'BOPOMOFO', 'HEBREW', 'ARABIC', 'DEVANAGARI')
STYLED = {}
for font in json.load(open(os.path.join(SRC, 'styled-fonts.json'), encoding='utf-8'))['fonts'].values():
    for letter, ch in font.items():
        if len(ch) != 1 or ('a' <= ch.lower() <= 'z' and ch.isascii()):
            continue
        if ch in STYLED:
            # the same character stands for different letters in different fonts (ł is l, and i)
            if letter not in STYLED[ch][0]:
                STYLED[ch][0] += letter
            continue
        try:
            first = unicodedata.name(ch).split(' ')[0]
        except ValueError:
            first = ''
        STYLED[ch] = [letter, 1 if first in REAL_SCRIPTS else 0]
# a Latin letter slipped into a Cyrillic word is read as its Cyrillic twin
LATIN_TO_CYRILLIC = dict(zip('aceopxyijsh', 'асеорхуіјѕһ'))
# spellings of one letter that a script allows (Persian and Arabic forms; katakana and hiragana)
SCRIPT_FOLD = {'ی': 'ي', 'ک': 'ك', 'ى': 'ي', 'ە': 'ه'}
for cp in range(0x30A1, 0x30F7):
    SCRIPT_FOLD[chr(cp)] = chr(cp - 0x60)
SPELLED = {}
for words, letter in [('alfa alpha', 'a'), ('bravo', 'b'), ('charlie', 'c'), ('delta', 'd'), ('echo', 'e'),
                      ('foxtrot', 'f'), ('golf', 'g'), ('hotel', 'h'), ('india', 'i'), ('juliet juliett', 'j'),
                      ('kilo', 'k'), ('lima', 'l'), ('mike', 'm'), ('november', 'n'), ('oscar', 'o'), ('papa', 'p'),
                      ('quebec', 'q'), ('romeo', 'r'), ('sierra', 's'), ('tango', 't'), ('uniform', 'u'),
                      ('victor', 'v'), ('whiskey whisky', 'w'), ('xray', 'x'), ('yankee', 'y'), ('zulu', 'z'),
                      ('ay', 'a'), ('bee', 'b'), ('cee see', 'c'), ('dee', 'd'), ('ee', 'e'), ('ef eff', 'f'),
                      ('gee', 'g'), ('aitch', 'h'), ('eye', 'i'), ('jay', 'j'), ('kay', 'k'), ('el ell', 'l'),
                      ('em', 'm'), ('en', 'n'), ('oh', 'o'), ('pee', 'p'), ('cue', 'q'), ('ar are', 'r'),
                      ('ess', 's'), ('tee', 't'), ('yu you', 'u'), ('vee', 'v'), ('doubleyou', 'w'), ('ex', 'x'),
                      ('why wye', 'y'), ('zee zed', 'z')]:
    for w in words.split():
        SPELLED[w] = letter
LEET = {'0': ['o'], '1': ['i', 'l'], '3': ['e'], '4': ['a'], '5': ['s'], '6': ['g'], '7': ['t'],
        '8': ['b'], '9': ['g'], '@': ['a'], '$': ['s'], '€': ['e'], '!': ['i'], '|': ['i', 'l'],
        '+': ['t'], '(': ['c'], '<': ['c']}
LEET.update({'£': ['l', 'e'], '¢': ['c'], '©': ['c'], '†': ['t'], '✝': ['t'], '®': ['r'], '¥': ['y'], '§': ['s'],
             '°': ['o'], '○': ['o'], '💲': ['s']})
# Emoji that stand for a letter (red team of 7 December 2026): read as that letter, and also as
# nothing, like any other emoji between two letters ("pine🔴apple" stays "pineapple"). The empty
# reading comes last, so a word with too many of them still reads the letter first.
EMOJI_LETTERS = {'❗': ['i', 'l'], '❕': ['i', 'l'], '📧': ['e'], '❌': ['x'], '❎': ['x'], '✖': ['x']}
for ch in '⭕⚪⚫🔴🔵🟠🟡🟢🟣🟤⚽⚾🍩💿📀🔘🌕':      # round emoji, filled or hollow
    EMOJI_LETTERS[ch] = ['o']
for ch, letters in EMOJI_LETTERS.items():
    LEET[ch] = letters + ['']

# A pair of regional indicators that spells one of these codes is shown as a flag, not as two
# letters: ISO 3166-1 alpha-2 (the 249 assigned codes) plus the codes Unicode also draws as flags
# (AC, CP, DG, EA, EU, IC, TA, UN, XK). Such a pair is an emoji, skipped like 🔥.
FLAGS = ('AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV '
         'BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET '
         'FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM '
         'IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD '
         'ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE '
         'PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST '
         'SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS '
         'YE YT ZA ZM ZW').split()
assert len(FLAGS) == 249 and len(set(FLAGS)) == 249, len(FLAGS)
FLAGS = sorted(set(FLAGS) | {'AC', 'CP', 'DG', 'EA', 'EU', 'IC', 'TA', 'UN', 'XK'})

# Symbols that hold letters (™ is "tm", © is c): at the edge of a word they are also read as a
# break, so "word™" or "©word" is still the whole word; inside a word they stay letters.
EDGE_BREAKS = '™℠№℡©®'

# Lookalikes found by the red team of 7 December 2026, each measured on real names before it was
# kept. Vertical bars are read i or l, like |.
lookalikes.update({'ㅣ': 'i', 'ᅵ': 'i', 'ⵏ': 'i', 'ǃ': 'i',
                   '∩': 'n', 'ח': 'n', 'Ⴖ': 'n', 'ⴖ': 'n', '口': 'o', 'ロ': 'o', 'ʘ': 'o', '∂': 'a'})
for ch in 'ㅣᅵⵏǃ':
    IL_LIKE[ch] = ['i', 'l']
LEET['│'] = ['i', 'l']          # a box-drawing bar, like |
LEET['┼'] = ['t']               # a box-drawing cross, like +
# insular letters (ꞃ ꝛ ᵹ ꝼ ꞇ) and the schwa (ə, ɘ): read as their Latin letter
FOLD.update({'ꞃ': 'r', 'Ꞃ': 'r', 'ꝛ': 'r', 'Ꝛ': 'r', 'ᵹ': 'g', 'Ᵹ': 'g', 'ꝼ': 'f', 'Ꝼ': 'f', 'ꞇ': 't', 'Ꞇ': 't',
             'ə': 'e', 'Ə': 'e', 'ɘ': 'e'})
# ǫ (o with ogonek) was read q by the table of small capitals, while its decomposed form o + ogonek
# read o: the same text had two verdicts depending on its normalisation. It reads both.
lookalikes['ǫ'] = 'o'
IL_LIKE['ǫ'] = ['o', 'q']
# Found on the open half of the independent set (7 December 2026), each measured on the real names
# before it was kept: the micro sign and the Greek mu read u (tµrtle), 6 reads b as well as g
# (6anana), and ^/ draws an n (ba^/ana).
for ch in 'µμ':
    IL_LIKE[ch] = ['u', 'm']
LEET['6'] = ['g', 'b']
SEQUENCES['^/'] = 'n'
# Second pass on the open half (7 December 2026, evening), measured the same way: a caret alone
# draws an a (8@^/4И^), also read as nothing since it is a separator too; the currency sign ¤
# reads o. (The Cyrillic п read n everywhere was tried: a word made only of Cyrillic lookalikes
# was then refused instead of held, and a real Cyrillic word can read so.)
LEET['^'] = ['a', '']
LEET['¤'] = ['o']
# Third pass on the open half (16 December 2026): |° draws a p like |*, and 12 an r (spide12)
SEQUENCES['|°'] = 'p'
SEQUENCES['|º'] = 'p'
SEQUENCES['12'] = 'r'
# No lookalike may read a letter other than the one it decomposes to (checked on every build).
for k, v in lookalikes.items():
    base = ''.join(c for c in unicodedata.normalize('NFD', k) if not unicodedata.category(c).startswith('M')).lower()
    if len(base) == 1 and 'a' <= base <= 'z' and base != v.lower() and base not in IL_LIKE.get(k, []):
        sys.exit('lookalike %r (U+%04X) reads %r but decomposes to %r' % (k, ord(k[0]), v, base))

# ---------------------------------------------------------------- messages to show the user
MESSAGES = {
    'en': {'name.refuse': 'This name is not available. Please choose another one.',
           'name.review': 'This name will be checked by a moderator before it appears.',
           'text.refuse': 'This message cannot be posted.',
           'text.review': 'This message will be checked by a moderator before it appears.'},
    'fr': {'name.refuse': "Ce nom n'est pas disponible. Merci d'en choisir un autre.",
           'name.review': "Ce nom sera vérifié par un modérateur avant d'apparaître.",
           'text.refuse': 'Ce message ne peut pas être publié.',
           'text.review': "Ce message sera vérifié par un modérateur avant d'apparaître."},
    'es': {'name.refuse': 'Este nombre no está disponible. Elige otro, por favor.',
           'name.review': 'Un moderador revisará este nombre antes de que aparezca.',
           'text.refuse': 'Este mensaje no se puede publicar.',
           'text.review': 'Un moderador revisará este mensaje antes de que aparezca.'},
    'de': {'name.refuse': 'Dieser Name ist nicht verfügbar. Bitte wähle einen anderen.',
           'name.review': 'Dieser Name wird von einer Moderation geprüft, bevor er erscheint.',
           'text.refuse': 'Diese Nachricht kann nicht veröffentlicht werden.',
           'text.review': 'Diese Nachricht wird von einer Moderation geprüft, bevor sie erscheint.'},
    'pt': {'name.refuse': 'Este nome não está disponível. Escolha outro, por favor.',
           'name.review': 'Um moderador vai verificar este nome antes de ele aparecer.',
           'text.refuse': 'Esta mensagem não pode ser publicada.',
           'text.review': 'Um moderador vai verificar esta mensagem antes de ela aparecer.'},
    'it': {'name.refuse': 'Questo nome non è disponibile. Scegline un altro, per favore.',
           'name.review': 'Un moderatore controllerà questo nome prima che compaia.',
           'text.refuse': 'Questo messaggio non può essere pubblicato.',
           'text.review': 'Un moderatore controllerà questo messaggio prima che compaia.'},
}

# ---------------------------------------------------------------- presets
HATE = ['racism', 'antisemitism', 'religious', 'homophobia', 'transphobia', 'ableism',
        'misogyny', 'extremism', 'incitement']
NAMES = ['reserved', 'impersonation', 'personal-data']
# Names a stranger must not take (Bluesky, Roblox and Epic do this). Only when asked for.
RESERVED = ['admin', 'administrator', 'moderator', 'mod', 'modteam', 'support', 'staff', 'official',
            'system', 'root', 'owner', 'sysop', 'security', 'helpdesk', 'webmaster', 'postmaster',
            'hostmaster', 'abuse', 'noreply', 'everyone', 'here', 'null', 'undefined', 'anonymous']
RESERVED_EXTENDED = json.load(open(os.path.join(SRC, 'reserved-usernames.json'), encoding='utf-8'))


# sentence rules (text mode only, see data/sources/phrases.json and js/src/phrases.mjs)
PHRASES = json.load(open(os.path.join(SRC, 'phrases.json'), encoding='utf-8'))
PHRASE_CATEGORIES = ['threat', 'sexual-threat', 'self-harm', 'intimidation', 'dehumanization', 'identity-attack', 'harassment', 'grooming']


def preset(optional, amb_low, amb_high, evasive, note, personal='allow', wide=False, phrase_doubt='review',
           intimidation='review', harassment=None):
    if harassment is None:
        harassment = 'allow' if phrase_doubt == 'allow' else {'action': 'review', 'minSeverity': 3}
    cats = {c: 'refuse' for c in HATE}
    # a threat is refused in every preset; one in doubt (a question, a quote, game talk) gets phrase_doubt
    cats.update({c: 'refuse' for c in PHRASE_CATEGORIES})
    # intimidation names no violence ("i know where you live"): held for a person, refused for brands and children
    cats['intimidation'] = intimidation
    # a group called vermin or not human: refused, held only in relaxed (an adult community decides)
    cats['dehumanization'] = 'review' if phrase_doubt == 'allow' else 'refuse'
    cats['identity-attack'] = cats['dehumanization']
    # an insult aimed at someone ("you're a complete asshole" severity 3, "ur dumb" severity 2):
    # allowed in relaxed, the strong ones hidden in standard (mask), all held in strict, refused for children
    cats['harassment'] = harassment
    # grooming signals (asking a child's age, moving to another app, secrecy, asking for photos):
    # held for a person, refused for children, let through in an adult community
    # (one asked age or one app named is common between adults: only strict and kids hold it)
    cats['grooming'] = ('allow' if phrase_doubt == 'allow' else
                        {'action': 'refuse', 'minSeverity': 2} if harassment == {'action': 'refuse', 'minSeverity': 2} else
                        {'action': 'review', 'minSeverity': 2} if harassment == {'action': 'review', 'minSeverity': 2} else
                        {'action': 'review', 'minSeverity': 3})
    # severity 1 (merely pejorative, like "nerd") is never filtered by a preset
    # insults, swearing and sexual words: by severity (audit of 9 December 2026: "standard" let "shut up
    # bitch", "nique ta mère" and "motherfucker" through, as names and as messages). "mask" shows a
    # message with the words hidden; a name cannot be shown half-hidden, so in name mode it refuses.
    cats.update({c: optional for c in OPTIONAL})
    cats.update({'reserved': 'refuse', 'impersonation': 'refuse', 'personal-data': personal})
    return {'note': note, 'categories': cats, 'ambiguous': {'low': amb_low, 'high': amb_high}, 'evasive': evasive,
            'wide': wide, 'phrase_doubt': phrase_doubt}


PRESETS = {
    'relaxed': preset('allow', 'allow', 'allow', 'allow', 'adult community: only unambiguous hate is refused',
                      phrase_doubt='allow'),
    'standard': preset({'severity': {'2': 'mask'}}, 'review', 'review', 'allow',
                       'social apps and games: hate refused; insults and swearing hidden in messages, refused in names; a word that collides with a real name or an ordinary word is held for a person, never refused',
                       harassment={'severity': {'3': 'mask'}}),
    'strict': preset({'severity': {'2': 'mask', '3': 'refuse'}}, 'refuse', 'review', 'allow',
                     'brands, public services: strong insults refused, swearing hidden in messages, rare collisions refused, disguises read wide',
                     'review', True, intimidation='refuse',
                     harassment={'action': 'review', 'minSeverity': 2}),
    'kids': preset({'severity': {'2': 'refuse'}}, 'refuse', 'review', 'review',
                   'under 13: everything that can hurt is refused; frequent collisions and disguises are held, and read wide',
                 'refuse', True, phrase_doubt='review', intimidation='refuse',
                 harassment={'action': 'refuse', 'minSeverity': 2}),
}

tables = {
    'format': 2,
    'what': 'slurguard data. Built by tools/build_data.py from data/sources/; never edited by hand.',
    'licence': 'Code MIT. This data: CC BY-SA 4.0 (it includes material derived from Wiktionary); see NOTICE.md.',
    'categories': {'hate': HATE, 'optional': list(OPTIONAL), 'names': NAMES, 'phrases': PHRASE_CATEGORIES},
    'phrases': {k: v for k, v in PHRASES.items() if k != 'what'},
    'reserved': RESERVED,
    'reserved_extended': sorted(set(RESERVED) | set(RESERVED_EXTENDED)),
    'reserved_extended_source': 'https://github.com/shouldbee/reserved-usernames (MIT License, (c) 2014)',
    'presets': PRESETS, 'leet': LEET, 'fold': FOLD, 'spelled': SPELLED,
    'flipped': ''.join(UPSIDE_DOWN), 'upside_down': {**UPSIDE_DOWN, 'ɾ': 'j', 'ʃ': 'l'}, 'masks': '*#?',
    'invisible_extra': [0x034F, 0x115F, 0x1160, 0x3164, 0xFFA0, 0x180B, 0x180C, 0x180D, 0x180E, 0x180F],
    'confusables': lookalikes,
    'whole_script': WHOLE_SCRIPT, 'sequences': SEQUENCES, 'glue': GLUE, 'glue_end': GLUE_END,
    # what to tell the person who typed it: never the word, never which word
    'messages': MESSAGES,
    # the commonest words of each language: a message whose project declares no language is read in
    # the language they point to (engine: guessLocale)
    'guess': json.load(open(os.path.join(SRC, 'guess.json'), encoding='utf-8'))['words'],
    # never inside a machine-made code (the default alphabet has no vowels: these forms are the ones it makes)
    'code_blocklist': ['kkk', 'fck', 'fgt', 'fgg', 'nggr', 'ngr', 'cnt', 'sht', 'fvck', 'fuk', 'fkn', 'dck', 'kys', 'zzz88'],
    'unicode': {k: v for k, v in UNICODE.items() if k != 'what'},
    'il_like': IL_LIKE, 'styled': STYLED, 'flags': FLAGS, 'edge_breaks': EDGE_BREAKS, 'latin_to_cyrillic': LATIN_TO_CYRILLIC, 'script_fold': SCRIPT_FOLD,
    # skipped without counting as a disguise: the Arabic stretching stroke (tatweel)
    'silent': [0x0640],
    # combining Latin small letters (U+0363 to U+036F): drawn above the previous letter, read as letters
    'combining_letters': dict(zip([chr(c) for c in range(0x0363, 0x0370)], 'aeioucdhmrtvx')),
    # frozen here so that JavaScript and Python skip exactly the same emoji, whatever their Unicode version
    'pictographic': json.load(open(os.path.join(SRC, 'pictographic.json'), encoding='utf-8'))['ranges'],
    'confusables_source': sixfingers['confusables_source'] + ' Added: %d characters (upside-down letters, small capitals, '
                          'negative circled and squared letters, regional indicators, braille) that Unicode does not list as '
                          'confusables.' % len(added),
}

# Severity follows the documented scale: an entry aimed at a group (a hate category) is 3 or 4.
# Imported ratings sometimes put one at 1 or 2 (845 entries; `standard` refused them all the same,
# since hate categories have no severity threshold, while their severity said "vulgar"). Raised to 3 rather than moved to `insult`: they are group slurs, and
# `standard` must keep refusing them; a word among them that is mostly ordinary is decided in
# data/ordinary-words.json instead (red team of 7 December 2026).
for e in entries:
    if e['category'] in HATE and e.get('severity', 4) < 3:
        e['severity'] = 3

# Precompute every entry's forms with the Python engine, so start-up does not redo it.
sys.path.insert(0, os.path.join(ROOT, 'python'))
import slurguard as engine  # noqa: E402
t = engine._Tables(dict(tables, entries=[]))
for e in entries:
    e['_k'] = engine.precompute(e, t)

# The split-word reading of a message glues two neighbouring words to catch a slur cut by a space.
# It is not tried where both pieces are ordinary words of the entry's language: "in dogs", "white
# skin", "hot not", "crack a" (red team of 7 December 2026). Each entry carries the cuts of its bare
# form where that is so. Ordinary: a word of tools/build_split_words.py (three letters or more), or a
# short function word below; never a piece that is itself an active slur of that language (the
# first half of the commonest slur is a Wiktionary word too, and must not open the gate).
# Short pieces: only a closed list, because Wiktionary lists almost every pair of letters as a word.
# "i" is left out: a lone i is how a split slur often ends.
SHORT_WORDS = {'en': set('a am an as at be by do go he hi if in is it me my no of oh ok on or so to up us we'.split())}
_split = os.path.join(SRC, 'split-words.json')
SPLIT_WORDS = {k: set(v) for k, v in json.load(open(_split, encoding='utf-8'))['words'].items()} if os.path.exists(_split) else {}
ACTIVE_SLURS = {(e.get('lang') or 'en', e['_k'][0]) for e in entries
                if e['category'] in HATE and e.get('severity', 4) >= 3 and not e.get('polysemous')}


def ordinary_piece(lang, p):
    if (lang, p) in ACTIVE_SLURS:
        return False
    return p in SHORT_WORDS.get(lang, ()) if len(p) < 3 else p in SPLIT_WORDS.get(lang, ())


for e in entries:
    b = e['_k'][0]
    if e.get('match') in ('anywhere', 'word') and 3 <= len(b) <= 24:
        lang = e.get('lang') or 'en'
        cuts = [k for k in range(1, len(b)) if ordinary_piece(lang, b[:k]) and ordinary_piece(lang, b[k:])]
        if cuts:
            e['split_ordinary'] = cuts

# The version of the built-in data: a digest of every table and entry, the same in JavaScript and
# Python, so that a verdict in a log can be traced to the list that gave it (guard.dataVersion)
tables['data_version'] = hashlib.sha256(json.dumps(dict(tables, entries=sorted(entries, key=lambda e: str(e['id']))),
                                                   sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()[:12]
# The core is what people wrote or read by hand; the bulk read from dictionaries (the English
# Wiktionary, the Wiktionaries in their own language, the forms SGJP inflects: ids ending .f and six
# hex digits) goes to the packs of its language, or the core would weigh megabytes (11 December 2026)
bulk = lambda e: str(e['id']).split('.')[0] in ('wikt', 'native') or re.search(r'\.f[0-9a-f]{6}$', str(e['id']))
# everyday words that a dictionary also gives a slur sense, rarer by far (mulher: woman; bóng:
# shadow): read on 13 December 2026 among the hate words of the 3,000 commonest of their language;
# active only on request (polysemous)
EVERYDAY = {('pt', 'mulher'), ('pt', 'mulheres'), ('it', 'culo'), ('es', 'loca'), ('es', 'india'),
            ('vi', 'bóng'), ('vi', 'ngựa'), ('vi', 'tộc'), ('vi', 'thổ'), ('en', 'san'), ('en', 'jerry'),
            ('en', 'mac'), ('nl', 'pot'),
            # read on 15 December 2026 among the Serbo-Croatian words common in Croatian and Serbian
            # subtitles: pak (then, again), pica (pizza in Croatian); and among the dialect words that
            # Arabic now wakes: ديال, "of" in Moroccan Arabic
            ('sh', 'pak'), ('sh', 'pica'), ('ary', 'ديال'),
            # the name a group gives itself, before any insult (Behinderte: disabled people, the insult
            # is the adjective behindert; hijra: the Indian third-gender community)
            ('de', 'behinderte'), ('de', 'behinderten'), ('hi', 'hijra')}
for e in entries:
    if (e.get('lang'), unicodedata.normalize('NFC', str(e.get('term', ''))).lower()) in EVERYDAY:
        e['polysemous'] = True
# a contextual word that is also a person's name or a place (Tran) wakes only where the project
# declares its language, never on a guess from the words of a message (engine: guessLocale)
# (data/name-words.json, from tools/name_words.py: the word itself, as written, is a name or a place of
# the learning sources; or its dictionary calls it a proper name). A phrase is never one.
# a slur with an ordinary sense in its own language, among its 10,000 commonest words, is ordinary there
# (data/own-common.json, from tools/own_common.py: Norwegian "fant", also "found")
_oc = os.path.join(SRC, '..', 'own-common.json')
OWN_COMMON = json.load(open(_oc, encoding='utf-8'))['entries'] if os.path.exists(_oc) else {}
for e in entries:
    if e['id'] in OWN_COMMON:
        e['ordinary_in'] = sorted(set(e.get('ordinary_in') or []) | set(OWN_COMMON[e['id']]))
# an entry of another language that is a common, plain English word is ordinary in English
# (data/english-ordinary.json, from tools/english_ordinary.py: German Packs, rabble, is "six packs of beer")
_eo = os.path.join(SRC, '..', 'english-ordinary.json')
ENGLISH_ORDINARY = json.load(open(_eo, encoding='utf-8'))['entries'] if os.path.exists(_eo) else {}
for e in entries:
    if e['id'] in ENGLISH_ORDINARY:
        e['ordinary_in'] = sorted(set(e.get('ordinary_in') or []) | set(ENGLISH_ORDINARY[e['id']]))
_nw = os.path.join(SRC, '..', 'name-words.json')
NAME_WORDS = set(json.load(open(_nw, encoding='utf-8'))['words']) if os.path.exists(_nw) else set()
for e in entries:
    t = unicodedata.normalize('NFC', str(e.get('term', ''))).strip().lower()
    if (e.get('requires_locale') or e.get('ambiguous')) and ' ' not in t and (t in NAME_WORDS or 'proper name' in str(e.get('collides_with', ''))):
        e['name_word'] = True
core = [e for e in entries if not bulk(e)]
packs = {}
for e in entries:
    if bulk(e):
        packs.setdefault(e['lang'] or 'mul', []).append(e)


def write(folder):
    if os.path.isdir(os.path.join(folder, 'packs')):
        shutil.rmtree(os.path.join(folder, 'packs'))
    os.makedirs(os.path.join(folder, 'packs'), exist_ok=True)
    dump = lambda obj, name: json.dump(obj, open(os.path.join(folder, name), 'w', encoding='utf-8'),
                                       ensure_ascii=False, separators=(',', ':'))
    # No all.json: the full set is the core plus every pack, so nothing is shipped twice.
    for old in ('all.json',):
        if os.path.exists(os.path.join(folder, old)):
            os.remove(os.path.join(folder, old))
    dump(dict(tables, entries=core, packs=sorted(packs)), 'core.json')
    for lang, es in packs.items():
        dump({'format': 2, 'lang': lang, 'entries': es}, os.path.join('packs', lang + '.json'))
    # one ES module that imports every pack, for `slurguard` (the full entry point)
    langs = sorted(packs)
    with open(os.path.join(folder, 'packs', 'all.mjs'), 'w', encoding='utf-8') as f:
        f.write('// Generated by tools/build_data.py: every language pack, for the full entry point.\n')
        for k, lang in enumerate(langs):
            f.write("import p%d from './%s.json' with { type: 'json' };\n" % (k, lang))
        f.write('export default [%s];\n' % ', '.join('p%d' % k for k in range(len(langs))))


for folder in (os.path.join(ROOT, 'js', 'data'), os.path.join(ROOT, 'python', 'slurguard', 'data')):
    write(folder)
REPO = 'https://github.com/TristanUlrich/slurguard'
# every published package carries the README and every licence text it is bound by
for package in (os.path.join(ROOT, 'js'), os.path.join(ROOT, 'python')):
    for name in ('README.md', 'LICENSE', 'NOTICE.md', 'THIRD_PARTY_LICENSES.md'):
        text = open(os.path.join(ROOT, name), encoding='utf-8').read()
        # npm and PyPI show the README alone: relative links would lead nowhere there
        text = re.sub(r'\]\((?!https?:|#|mailto:)([^)]+)\)',
                      lambda m: '](%s/%s/%s)' % (REPO, 'tree/main' if m.group(1).endswith('/') else 'blob/main', m.group(1)), text)
        # figures in <picture> tags: served raw, so the image itself shows
        text = re.sub(r'(src|srcset)="(?!https?:)([^"]+)"',
                      lambda m: '%s="%s/raw/main/%s"' % (m.group(1), REPO, m.group(2)), text)
        open(os.path.join(package, name), 'w', encoding='utf-8').write(text)
print('%d entries (%d core, %d in %d language packs), %d lookalikes (%d added)' % (
    len(entries), len(core), len(entries) - len(core), len(packs), len(lookalikes), len(added)))
