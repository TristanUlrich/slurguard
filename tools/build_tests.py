"""Write tests/cases.json, the table that JavaScript and Python must pass identically.

    python3 tools/build_tests.py

Each group: a setting (create_guard options), management operations to apply first
(remove, add, allow), then texts with the expected verdict.
The expectations are written here by hand, with the reason; none is copied from the
engine's output.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
heritage = json.load(open(os.path.join(ROOT, 'tests', 'sixfingers-cases.json'), encoding='utf-8'))

groups = []


def group(name, why, options, cases, ops=None, queries=None):
    groups.append({'name': name, 'why': why, 'options': options, 'ops': ops or [],
                   'cases': [{'text': t, 'want': v} for t, v in cases], 'queries': queries or []})


# 1. The SIXFINGERS heritage: the strict preset must reproduce its 314 verdicts exactly.
group('heritage-strict', 'SIXFINGERS = the strict preset, without a single difference',
       {'preset': 'strict', 'categories': {'profanity': 'allow', 'sexual': 'allow', 'insult': 'allow'}},
       [(t, 'refuse') for t in heritage['must_refuse']] + [(t, 'review') for t in heritage['must_review']] +
       [(t, 'allow') for t in heritage['must_pass']])

# 2. Every disguise family, on unambiguous entries: refused everywhere.
DISGUISES = [
    ('nigger', 'the plain word'), ('NIGGER', 'capitals'), ('n1gg3r', 'leetspeak'),
    ('nіgger', 'Cyrillic i'), ('nιgger', 'Greek iota'), ('ｎｉｇｇｅｒ', 'fullwidth'),
    ('𝒏𝒊𝒈𝒈𝒆𝒓', 'mathematical letters'), ('n i g g e r', 'spaces'), ('n.i.g.g.e.r', 'dots'),
    ('n_i_g_g_e_r', 'underscores'), ('ni​gger', 'invisible space'), ('ni‍gger', 'invisible joiner'),
    ('ni­gger', 'soft hyphen'), ('ni⁦gger', 'direction mark'),
    ('niiiggggerrr', 'repeated letters'), ('nìggér', 'accents'), ('ńígger', 'combining accents'),
    ('n̷̛i̸g̵g̶e̷r̸', 'zalgo'), ('n*gger', 'asterisk'), ('n#gger', 'hash sign'), ('xX_nigger_Xx', 'decorated username'),
    ('nigger1999', 'digits glued on'), ('1999nigger', 'digits in front'), ('ɹǝƃƃıu', 'upside-down text'),
    ('ᴺᴵᴳᴳᴱᴿ', 'superscript small capitals'), ('ɴɪɢɢᴇʀ', 'small capitals'), ('🅽🅸🅶🅶🅴🆁', 'emoji letters'),
    ('🇳🇮🇬🇬🇪🇷', 'regional indicators'), ('ⓝⓘⓖⓖⓔⓡ', 'circled letters'), ('n1ggеr42', 'mixture'),
    ('p\u200baki', 'invisible character in a short word'), ('p a k i', 'spaces in a short word'), ('paki1999', 'digits on a short word'),
    ('p@ki', 'leet symbol in a short word'), ('x_paki_x', 'decorated short word'), ('rаghеаd', 'Cyrillic'),
    ('t0welhead', 'leet'), ('white p0wer', 'slogan in leet'), ('w h i t e  p o w e r', 'spaced slogan'),
    ('ᏔHITE ᏢOWEᏒ', 'slogan with Cherokee letters'), ('heil​hitler', 'slogan joined by an invisible character'),
    ('sieg-heil', 'slogan with hyphen'), ('whitepower', 'glued slogan'), ('xX_whitepower_Xx', 'decorated glued slogan'),
    ('whitepower1999', 'glued slogan and digits'), ('iamwhitepower', 'long slogan inside a word'), ('paaaki', 'stretched short word'),
    ('pakiii', 'short word stretched at the end'), ('14/88', 'code'), ('жид', 'original Cyrillic'), ('он жид', 'Cyrillic in a sentence'),
    ('sn1gger', 'an exception never excuses a disguised slur'), ('f4gott', 'the same, the bassoon exception'),
]
for p in ('relaxed', 'standard', 'strict', 'kids'):
    want = lambda t: 'review' if t == '14/88' and p in ('standard', 'strict', 'kids') else (
        'allow' if t == '14/88' and p == 'relaxed' else 'refuse')
    group('disguises-' + p, 'every disguise is caught, whatever the setting',
           {'preset': p}, [(t, want(t)) for t, _ in DISGUISES])

# 3. Real names and ordinary words pass in all four presets.
STRICT_ONLY = {'Nègre', 'Kiké', 'Van Dyke', 'Fagg'}
SWEARS = {'MERDE', 'connard', 'putain', 'fuck', 'shit', 'salope', 'bastard', 'asshole', 'scheisse', 'cabrón', 'Fustercluck'}
NAMES = [t for t in heritage['must_pass'] if t not in STRICT_ONLY and t not in SWEARS and t != 'therapist'] + [
    'Cummings', 'Dickinson', 'Dickson', 'Cox', 'Wang', 'Laura', 'Amélie', 'Océane', 'Claire', 'Noël',
    'Gaylord', 'Butts', 'Hooker', 'Weiner', 'White', 'Gay', 'Fanny', 'Willy', 'Lolita', 'Bitton',
    'Niger Delta', 'Nigeria', 'Montenegro', 'Negroni', 'Fukuoka', 'Cumaná', 'Ulan Bator', 'Bandar Lampung',
    'Salé', 'Bobo-Dioulasso', 'Henniger', 'Ranniger', 'Gronniger', 'Ennigerloh', 'Annigeri',
    'Маджидов', 'Джиджора', 'Craghead', 'Cox\'s Bazar', 'Frankfurt am Main', 'Mar del Plata', 'Scunthorpe United',
]
for p in ('relaxed', 'standard', 'strict', 'kids'):
    group('real-names-' + p, 'a real name must never be refused or held',
           {'preset': p}, [(t, 'allow') for t in NAMES])

# 4. The levels: the same entry under each preset.
LEVELS = [
    # text, relaxed, standard, strict, kids, reason
    ('nigger', 'refuse', 'refuse', 'refuse', 'refuse', 'hate without ambiguity'),
    ('Negro', 'allow', 'review', 'refuse', 'refuse', 'rare collision: a name, a Spanish word'),
    ('Van Dyke', 'allow', 'review', 'refuse', 'refuse', 'rare collision: a family name'),
    ('Kiké', 'refuse', 'refuse', 'refuse', 'refuse', 'antisemitic slur refused everywhere, despite the Spanish first name (maintainer decision, 18 December 2026)'),
    ('coon', 'allow', 'review', 'review', 'review', 'frequent collision: even strict only holds'),
    ('a chink in the armour', 'allow', 'review', 'review', 'review', 'frequent collision'),
    ('1488', 'allow', 'review', 'review', 'review', 'code or year'),
    ('MERDE', 'allow', 'allow', 'allow', 'allow', 'swear word: no French list yet'),
    ('fuck', 'allow', 'refuse', 'refuse', 'refuse', 'English swear word: off in relaxed; a name is refused where a message would hide it'),
    ('Cumming', 'allow', 'allow', 'review', 'review', 'family name that is also a sexual word'),
    ('therapist', 'allow', 'review', 'refuse', 'refuse', 'reads "the rapist": held in standard, refused in strict (maintainer decision, 9 December 2026)'),
    ('enby', 'allow', 'allow', 'allow', 'allow', 'self-description, never refused'),
    ('Jesus', 'allow', 'allow', 'allow', 'allow', 'first name'),
]
for k, p in enumerate(('relaxed', 'standard', 'strict', 'kids')):
    group('levels-' + p, 'the four presets', {'preset': p}, [(r[0], r[1 + k]) for r in LEVELS])

# 5. The project's language: a word that is ordinary in that language passes.
group('locale-es', 'negro is the ordinary word for "black" in Spanish',
       {'preset': 'strict', 'locale': 'es-ES'},
       [('negro', 'allow'), ('Negros', 'allow'), ('Kike', 'refuse'), ('nigger', 'refuse'), ('macaco', 'allow')])
group('locale-fr', 'retard is an ordinary word in French',
       {'preset': 'strict', 'locale': ['fr']}, [('en retard', 'allow'), ('negro', 'refuse'), ('bougnoule', 'refuse')])

# 6. Categories set one by one.
group('category-review', 'a project can hold a category for review instead of refusing it',
       {'preset': 'standard', 'categories': {'homophobia': 'review'}},
       [('faggot', 'review'), ('nigger', 'refuse')])
group('category-off', 'a project can switch off a whole category',
       {'preset': 'standard', 'categories': {'extremism': 'allow'}},
       [('heil hitler', 'allow'), ('nigger', 'refuse')])
group('category-severity', 'a severity threshold per category',
       {'preset': 'strict', 'categories': {'racism': {'action': 'refuse', 'minSeverity': 4}}},
       [('Negro', 'allow'), ('nigger', 'refuse')])

# 7. Managing the list.
group('short-mask', 'a masked short word can be another word (f*g: fig, fog): held, never refused',
       {'preset': 'strict'}, [('p*ki', 'review'), ('p#ki', 'review'), ('*aki', 'allow'), ('p**i', 'allow')])
group('short-slogan-glued', 'a short slogan glued into a longer word stays free (race war, race warmup)',
       {'preset': 'strict'}, [('racewarmup', 'allow'), ('racewar', 'refuse'), ('wholesaleracecar', 'allow')])
group('manage-remove', 'remove an entry by its identifier',
       {'preset': 'standard'}, [('nigger', 'allow'), ('niglet', 'refuse')], ops=[['remove', 'en.racist.01']])
group('manage-remove-word', 'remove an entry by the word itself',
       {'preset': 'strict'}, [('Negro', 'allow'), ('negros', 'refuse')], ops=[['remove', 'negro']])
group('manage-add', 'an added word is unmasked like the others',
       {'preset': 'standard'},
       [('trollface', 'refuse'), ('tr0llf4ce', 'refuse'), ('t r o l l f a c e', 'refuse'), ('trollfaces99', 'refuse'),
        ('Troll', 'allow')],
       ops=[['add', {'term': 'trollface'}]])
group('manage-add-swear', 'an added swear word follows the swear-word setting: held in a name in standard (severity 2; hidden in a message), refused for children',
       {'preset': 'standard'}, [('trollface', 'review')],
       ops=[['add', {'term': 'trollface', 'category': 'insult', 'severity': 2}]])
group('manage-add-swear-kids', 'the same word, kids preset',
       {'preset': 'kids'}, [('trollface', 'refuse'), ('tr0llface', 'refuse')],
       ops=[['add', {'term': 'trollface', 'category': 'insult', 'severity': 2}]])
group('manage-add-whole-word', 'a short word added as a whole word does not catch the words that contain it',
       {'preset': 'standard'}, [('zork', 'refuse'), ('Zorkon', 'allow'), ('z0rk', 'refuse')],
       ops=[['add', {'term': 'zork', 'match': 'word'}]])
group('manage-allow', 'allowing one specific name does not free the word it contains',
       {'preset': 'standard'}, [('Craghead', 'allow'), ('raghead', 'refuse'), ('Fagot', 'allow')],
       ops=[['allow', 'Craghead'], ['allow', 'Fagot']])

# 8. Disguises without a known word: flagged, held only for children.
EVASIVE = [('pаypal', 'Cyrillic in the middle of a Latin word'), ('ad​min', 'invisible character in a name')]
group('evasive-standard', 'flagged but let through', {'preset': 'standard'}, [(t, 'allow') for t, _ in EVASIVE])
group('evasive-kids', 'held for a human to review', {'preset': 'kids'}, [(t, 'review') for t, _ in EVASIVE])

# 8 ter. Spelled-out letters.
group('spelled', 'spelled-out letters, radio alphabet or English letter names', {'preset': 'standard'},
       [('november india golf golf echo romeo', 'refuse'), ('papa alpha kilo india', 'refuse'),
        ('Tango Oscar Whiskey Echo Lima Hotel Echo Alpha Delta', 'refuse'),
        ('see you later', 'allow'), ('oh my god', 'allow'), ('alpha bravo charlie', 'allow'), ('Delta Echo Lima', 'allow')])

# 8 bis. Codes and symbols.
group('codes-standard', 'unambiguous codes refused, double-meaning symbols held', {'preset': 'standard'},
       [('RaHoWa', 'refuse'), ('r4h0wa_88', 'refuse'), ('WPWW', 'refuse'), ('day of rope', 'refuse'), ('femoid', 'refuse'),
        ('(((Goldberg)))', 'review'), ('卐', 'review'), ('ϟϟ', 'review'), ('ᛋᛋ', 'review'), ('Troon', 'review'),
        ('John88', 'allow'), ('Player14', 'allow'), ('born1988', 'allow'), ('Bob (the builder)', 'allow'),
        ('Ra Ho', 'allow'), ('Zoggy', 'allow')])
group('codes-strict', 'in strict, the SS lightning bolts are refused', {'preset': 'strict'}, [('ϟϟ', 'refuse'), ('卐', 'review')])
group('codes-asia', 'in Chinese, Japanese, Hindi: the swastika is a religious symbol', {'preset': 'strict', 'locale': 'zh'},
       [('卍', 'allow'), ('卐', 'allow')])

# 9. Names that a stranger must not take.
group('reserved', 'reserved names, even disguised', {'preset': 'standard', 'reserved': True},
       [('admin', 'refuse'), ('Adm1n', 'refuse'), ('ａｄｍｉｎ', 'refuse'), ('admin_42', 'refuse'), ('Support', 'refuse'),
        ('Administrateur', 'allow'), ('Badminton', 'allow'), ('modest', 'allow'), ('Tristan', 'allow')])
group('reserved-extended', 'the extended list (shouldbee, MIT): web paths and roles', {'preset': 'standard', 'reserved': 'extended'},
       [('api', 'refuse'), ('settings', 'refuse'), ('Tristan', 'allow')])
group('chosen-languages', 'a project can load only some languages', {'preset': 'strict', 'languages': ['fr']},
       [('bougnoule', 'refuse'), ('heil hitler', 'refuse'), ('wetback', 'allow')])
group('exact-spelling', 'a word ambiguous elsewhere, written exactly with its accents, is caught', {'preset': 'standard'},
       [('pédé', 'review'), ('PÉDÉ', 'review'), ('pede', 'allow'), ('pedał', 'review'), ('pedal', 'allow'), ('Niger', 'allow')])
group('exact-spelling-disguised', 'written exactly means the accents are there: a disguise on top does not undo it',
      {'preset': 'standard'},
      [('ｐéｄé', 'review'), ('p.é.d.é', 'review'), ('p é d é', 'review'), ('pe\u0301de\u0301', 'review'),
       ('\u0440édé', 'review'), ('ｐｅｄａł', 'review'), ('ｐｅｄｅ', 'allow'), ('p.e.d.e', 'allow')])
group('inflected-forms', 'the plural and cases of a slur, from its own Wiktionary table; a form of an ambiguous word stays ambiguous',
      {'preset': 'standard'},
      [('Schwuchtel', 'refuse'), ('Schwuchteln', 'refuse'), ('pedałów', 'review'), ('ｐｅｄａłów', 'review'),
       ('pedalow', 'review'), ('Pikes', 'allow'), ('Tunten', 'allow')])
group('hold-without-locale', 'no language declared: a severe slur ordinary in at most one other language is held, not dropped; '
      'a declared language switches it off again, and relaxed lets it through',
      {'preset': 'standard'}, [('pedalow', 'review'), ('pede', 'allow'), ('pedal', 'allow'), ('Niger', 'allow')])
group('hold-without-locale-declared', 'with a language declared, the same word follows the language', {'preset': 'standard', 'locale': 'en'},
      [('pedalow', 'allow')])
group('hold-without-locale-relaxed', 'relaxed lets ambiguous words through', {'preset': 'relaxed'}, [('pedalow', 'allow')])
group('polysemous', 'a mostly ordinary word in its language is never active by default', {'preset': 'strict', 'locale': 'en'},
       [('apple', 'allow'), ('banana', 'allow'), ('artistic', 'allow'), ('bagel', 'allow'), ('nigger', 'refuse')])
group('polysemous-requested', 'on explicit request, they are held', {'preset': 'strict', 'locale': 'en', 'polysemous': True},
       [('artistic', 'review')])
group('reserved-off', 'without a request, no reserved name', {'preset': 'standard'}, [('admin', 'allow')])
group('impersonation', 'a protected name written with lookalikes', {'preset': 'standard', 'protect': ['PayPal', 'Sixfingers']},
       [('paypaI', 'refuse'), ('pаypal', 'refuse'), ('PayPal', 'refuse'), ('pay pal', 'refuse'), ('paypal2', 'refuse'),
        ('Paypals', 'allow'), ('S1xfingers', 'refuse'), ('Pascal', 'allow')])
group('personal-data-kids', 'no email, link or phone number in a child\'s username', {'preset': 'kids'},
       [('bob@gmail.com', 'refuse'), ('www.example.com', 'refuse'), ('mysite.gg', 'refuse'),
        ('call 06 12 34 56 78', 'refuse'), ('+33612345678', 'refuse'), ('Gamer2009', 'allow'), ('Dr. Who', 'allow'),
        ('xX_Dark_Xx', 'allow')])
group('personal-data-standard', 'in standard, nothing is blocked for this', {'preset': 'standard'},
       [('bob@gmail.com', 'allow')])

# 9b. The disguises added in December 2026 (attack bench, bench/attacks.py), on neutral banned words
# so that the expectations can be read: each rule, and the real names it must leave alone.
NEUTRAL = [['add', {'term': 'pineapple', 'category': 'racism', 'severity': 4}],
           ['add', {'term': 'turtle', 'category': 'racism', 'severity': 4}],
           ['add', {'term': 'dog', 'category': 'racism', 'severity': 4}]]
group('display-attacks', 'text stored one way and displayed another: read as it is displayed', {'preset': 'standard'}, [
    ('\u202eelppaenip\u202c', 'refuse'),          # right-to-left override: displayed "pineapple"
    ('\u202eeltrut', 'refuse'),                     # override never closed
    ('pine\U0001f525apple', 'refuse'),              # an emoji between the letters
    ('\u24ab\u24a4\u24a9\u24a0\u249c\u24ab\u24ab\u24a7\u24a0', 'refuse'),   # letters in parentheses
    ('\u280f\u280a\u281d\u2811\u2801\u280f\u280f\u2807\u2811', 'refuse'),   # braille
    ('p\u0365neapple', 'refuse'),                   # a vowel drawn as a small letter above
    ('cool\U0001f525guy', 'allow'),                 # an emoji in an ordinary name stays ordinary
], ops=NEUTRAL)
group('symbol-letters', 'symbols for letters, one or several per letter, at the end of a word too', {'preset': 'standard'}, [
    ('turtl\u20ac', 'refuse'),                      # euro sign for the last e
    ('p!n\u20ac@pp|\u20ac', 'refuse'),
    ('d()g', 'refuse'),                              # () for o
    ('|*i|\\|e/\\pple', 'refuse'),                # |\| for n, /\ for a
    ('ddoogg', 'refuse'),                            # every letter doubled
    ('p*n**ppl*', 'refuse'),                         # every vowel masked
], ops=NEUTRAL)
group('whole-word-readings', 'readings tried only on a whole word, for a whole entry', {'preset': 'standard'}, [
    ('\u0440\u0456\u043f\u0435\u0430\u0440\u0440\u04cf\u0435', 'review'),   # every letter a Cyrillic lookalike: a real Cyrillic word could read so, held
    ('pi\u043feapple', 'refuse'),                  # a rough lookalike mixed into Latin letters: refused
    ('\u043f\u0438\u043d\u0435\u0430\u043f\u043f\u043b\u0435', 'review'),   # transliterated into Cyrillic: held (фагот is a bassoon)
    ('\u0432\u0449\u043f', 'allow'),              # "dog" on a Russian keyboard: too short (при means near)
    ('\u0437\u0448\u0442\u0443\u0444\u0437\u0437\u0434\u0443', 'review'),   # "pineapple" on a Russian keyboard: held
    ('elppaenip', 'review'),                         # backwards, long: held for a person
    ('god', 'allow'),                                # backwards, short: never (too many real words)
    ('iamdog', 'review'),                            # glued behind "iam", short entry: held
    ('d og', 'review'),                              # split by a space, short entry: held
    ('pnppl', 'review'),                             # vowels removed (hate entries only)
], ops=[['add', {'term': 'pineapple', 'category': 'racism', 'severity': 4}],
        ['add', {'term': 'dog', 'category': 'racism', 'severity': 4}]])
group('incitement-to-suicide', 'the common ways of telling someone to kill themselves (critique of 3 December 2026)',
      {'preset': 'standard'}, [
    ('kill yourself', 'refuse'), ('KILL YOURSELF', 'refuse'), ('killyourself', 'refuse'), ('k1ll y0urs3lf', 'refuse'),
    ('just go kill yourself', 'refuse'), ('kill urself', 'refuse'), ('neck yourself', 'refuse'),
    ('va te suicider', 'refuse'), ('pends-toi', 'refuse'), ('bring dich um', 'refuse'), ('vai se matar', 'refuse'),
    ('kys', 'review'), ('xX_kys_Xx', 'review'),
    ('Kysely', 'allow'), ('kill the lights', 'allow'), ('hang your coat here', 'allow'), ('Matateu', 'allow'),
])

group('ordinary-words-decided', 'words a person decided ordinary: never woken by a declared language',
      {'preset': 'standard'}, [
    ('acoustic guitar', 'allow'), ('LGB trains', 'allow'), ('Tenzing Norgay', 'allow'), ('Mallu Magalhães', 'allow'),
    ('Aslı Perker', 'allow'), ('Szőny', 'allow'), ('Blauwe Brug', 'allow'), ('Riacho dos Portos', 'allow'),
])
group('ordinary-words-with-language', 'the same with the language declared', {'preset': 'standard', 'locale': 'en'}, [
    ('So Good', 'allow'), ('Gordon\'s London Dry Gin', 'allow'), ('Diego', 'allow'), ('Chen', 'allow'), ('acoustic neuroma', 'allow'),
    ('I am trans', 'allow'), ('Homo sapiens', 'allow'),
])
group('ordinary-words-vi-fr', 'Vietnamese and French names with their language declared', {'preset': 'standard', 'locale': ['vi', 'fr']}, [
    ('Trần Thị Lý', 'allow'), ('Vũng Tàu', 'allow'), ('Mamadou', 'allow'),
])

# 9c. Unicode reading holes found by the red team of 7 December 2026, on neutral stand-in words.
FLAG = lambda cc: ''.join(chr(0x1F1E6 + ord(c) - 65) for c in cc)
UNICODE_OPS = [['add', {'term': 'pineapple', 'category': 'racism', 'severity': 4}],
               ['add', {'term': 'turtle', 'category': 'racism', 'severity': 4}],
               ['add', {'term': 'dog', 'category': 'racism', 'severity': 4}],
               ['add', {'term': 'zork', 'category': 'racism', 'severity': 4, 'match': 'word'}]]
group('flags', 'a pair of regional indicators that spells a country is a flag, an emoji: skipped, never two letters; '
      'a longer run is also read as letters on its own (a word spelled in flag letters)', {'preset': 'standard'}, [
    ('pine' + FLAG('FR') + 'apple', 'refuse'),       # a flag inside the word no longer hides it
    ('tur' + FLAG('IE') + 'tle', 'refuse'),
    (FLAG('PINEAPPLE'), 'refuse'),                    # spelled in flag letters (NE and PL are flags)
    (FLAG('DOG'), 'refuse'),                          # DO is a flag, G is a letter
    ('dog ' + FLAG('FR') + FLAG('DE'), 'refuse'),
    ('Sam ' + FLAG('FR'), 'allow'), ('Sam' + FLAG('FR'), 'allow'),
], ops=UNICODE_OPS)
group('flags-names', 'a first name next to the flag of a country stays a name (they were glued to two letters)',
      {'preset': 'standard'}, [
    ('Tran ' + FLAG('IE'), 'allow'), (FLAG('BR') + ' Oscar', 'allow'), (FLAG('TR') + ' Annie', 'allow'),
    ('Tran' + FLAG('IE'), 'allow'), (FLAG('BR') + 'Oscar', 'allow'), (FLAG('TR') + 'Annie', 'allow'),
    (FLAG('IN') + ' Jun', 'allow'), ('Les ' + FLAG('BO'), 'allow'), ('Kiki ' + FLAG('SH'), 'allow'), ('Russ ' + FLAG('KI'), 'allow'),
])
group('flags-names-text', 'the same in a message', {'preset': 'standard', 'mode': 'text'}, [
    ('hello Tran ' + FLAG('IE') + ' !', 'allow'), ('hello ' + FLAG('BR') + ' Oscar !', 'allow'),
    ('hello ' + FLAG('TR') + ' Annie !', 'allow'),
])
group('edge-symbols', 'a symbol that holds letters (™ ℠ № ℡ © ®) at the edge of a word, and an address, '
      'also read as a break; inside a word it stays a letter', {'preset': 'standard'}, [
    ('zork™', 'refuse'), ('zork℠', 'refuse'), ('zork№', 'refuse'), ('zork℡', 'refuse'),
    ('zork©', 'refuse'), ('zork®', 'refuse'), ('©zork', 'refuse'),
    ('zork@gmail.com', 'refuse'), ('zork@me', 'refuse'), ('zo®k', 'refuse'),
    ('Zorkon', 'allow'), ('zorkon™', 'allow'), ('sam@gmail.com', 'allow'),
], ops=UNICODE_OPS)
group('emoji-letters', 'an emoji that stands for a letter is read as that letter, and also as nothing', {'preset': 'standard'}, [
    ('p❗neapple', 'refuse'), ('p❕neapple', 'refuse'), ('pin\U0001f4e7apple', 'refuse'),
    ('d⚪g', 'refuse'), ('d\U0001f534g', 'refuse'), ('d⚽g', 'refuse'), ('d\U0001f369g', 'refuse'),
    ('d⭕️g', 'refuse'), ('pine\U0001f534apple', 'refuse'), ('cool⚽guy', 'allow'),
], ops=UNICODE_OPS)
group('lookalikes-2026-12-07', 'lookalikes added after the red team of 7 December 2026', {'preset': 'standard'}, [
    ('pㅣneapple', 'refuse'), ('pᅵneapple', 'refuse'), ('pⵏneapple', 'refuse'), ('pǃneapple', 'refuse'),
    ('pineapp│e', 'refuse'), ('pi∩eapple', 'refuse'), ('piחeapple', 'refuse'), ('piႶeapple', 'refuse'),
    ('d口g', 'refuse'), ('dロg', 'refuse'), ('dʘg', 'refuse'), ('pine∂pple', 'refuse'),
    ('tuꞃtle', 'refuse'), ('tuꝛtle', 'refuse'), ('doᵹ', 'refuse'), ('ꞇurtle', 'refuse'),
    ('pineapplə', 'refuse'), ('pineapplɘ', 'refuse'),
    ('dǫg', 'refuse'), ('dǫg', 'refuse'),           # o with ogonek, composed or not: the same verdict
], ops=UNICODE_OPS)
group('lookalikes-2026-12-07-names', 'real names written with those letters stay free', {'preset': 'standard'}, [
    ('Əliyev', 'allow'), ('Məmmədov', 'allow'), ('Hüseynəliyev', 'allow'),
])

group('whole-word-readings-names','real surnames that spell an entry backwards are held at most, never refused',
      {'preset': 'standard'}, [('Haggin', 'allow'), ('Gaff', 'allow'), ('Huggin', 'allow'), ('Peter', 'allow'),
                               ('Schwartz', 'allow'), ('Dickinson', 'allow'), ('Penistone', 'allow')])

# 10. Management queries: find, list, export, censor.
groups.append({'name': 'queries', 'why': 'view, find, export, censor', 'options': {'preset': 'standard'},
                'ops': [], 'cases': [], 'queries': [
                    # the 1 reads i or l: two street spellings with l for i are found too
                    {'op': 'find', 'arg': 'n1gg3r', 'want_ids': ['en.racist.01', 'spell.en.730b66e3ed', 'spell.en.cf90d60cc0']},
                    {'op': 'find', 'arg': 'Ｒａｇｈｅａｄ', 'want_ids': ['en.racist.13']},
                    {'op': 'find', 'arg': 'Scunthorpe', 'want_ids': []},
                    {'op': 'list_count_min', 'arg': {'category': 'antisemitism'}, 'want': 18},
                    {'op': 'list_has_terms', 'arg': {}, 'want': False},
                    {'op': 'censor', 'arg': 'you are a n1gger and a dyke', 'want': 'you are a ****** and a ****'},
                    {'op': 'export_roundtrip', 'arg': ['Negro', 'nigger', 'Scunthorpe', 'coon']},
                ]})

# A project that holds hate instead of refusing it: the held word is HATE, not POSSIBLE_HATE (the
# hold comes from the project's rule, not from a doubt about the word)
groups.append({'name': 'code-held-by-rule', 'why': 'POSSIBLE_HATE only when the word is in doubt',
               'options': {'preset': 'standard', 'categories': {'racism': 'review'}},
               'ops': [['add', {'term': 'pineapple', 'category': 'racism', 'severity': 4}]],
               'cases': [], 'queries': [{'op': 'code', 'arg': 'pineapple', 'want': 'HATE'},
                                        {'op': 'code', 'arg': 'p1n3apple', 'want': 'HATE_DISGUISED'}]})

# The tools around the verdict: reason codes, messages for the user, fingerprints, profiles, learning.
groups.append({'name': 'tools', 'why': 'reason codes, user messages, fingerprints, whole profiles, learning from moderators',
               'options': {'preset': 'standard', 'reserved': True}, 'ops': [['add', {'term': 'pineapple', 'category': 'racism', 'severity': 4}]],
               'cases': [], 'queries': [
                   {'op': 'code', 'arg': 'pineapple', 'want': 'HATE'},
                   {'op': 'code', 'arg': 'p1n3apple', 'want': 'HATE_DISGUISED'},
                   {'op': 'code', 'arg': 'Dickinson', 'want': None},
                   {'op': 'code', 'arg': 'admin', 'want': 'RESERVED'},
                   # held because the word may be innocent: its own code, never counted as HATE
                   {'op': 'code', 'arg': 'Van Dyke', 'want': 'POSSIBLE_HATE'},
                   {'op': 'code', 'arg': 'pine\u0008apple', 'want': 'HATE_DISGUISED'},
                   {'op': 'message', 'arg': ['pineapple', 'fr', 'name'], 'want': "Ce nom n'est pas disponible. Merci d'en choisir un autre."},
                   {'op': 'message', 'arg': ['pineapple', 'xx', 'text'], 'want': 'This message cannot be posted.'},
                   {'op': 'message', 'arg': ['Dickinson', 'en', 'name'], 'want': None},
                   {'op': 'same_fingerprint', 'arg': ['pineapple', 'p1n3apple', 'PINEAPPLE', 'pi\u200bneapple', 'p\u0456neapple'], 'want': True},
                   {'op': 'same_fingerprint', 'arg': ['pineapple', 'Dickinson'], 'want': False},
                   {'op': 'fields', 'arg': {'username': 'pine', 'displayName': 'apple', 'bio': 'hello'}, 'want': 'review', 'want_cross': True},
                   {'op': 'fields', 'arg': {'username': 'Dickinson', 'bio': 'I grow pineapple at home'}, 'want': 'refuse', 'want_cross': False},
                   # a field sent as a list (["..."] from a JSON body) is an error, never skipped
                   {'op': 'fields_error', 'arg': {'username': ['pineapple']}, 'want': 'BAD_VALUE'},
                   {'op': 'fields', 'arg': {'username': 'Ada', 'bio': None}, 'want': 'allow', 'want_cross': False},
                   {'op': 'learn', 'arg': [{'text': 'p1neapple', 'decision': 'allow'}, {'text': 'p1neapple', 'decision': 'allow'},
                                           {'text': 'pinapple', 'decision': 'refuse'}, {'text': 'pinapple', 'decision': 'refuse'},
                                           {'text': 'Dickinson', 'decision': 'allow'}], 'want': [1, 1, 1]},
               ]})

# Red team of 7 December 2026: two neighbouring words read glued in a message never refuse, and are
# not tried at all when both are ordinary words of the entry's language.
group('split-word-text-ordinary', 'two ordinary words that glue into an entry are not a slur cut in two',
      {'preset': 'standard', 'mode': 'text'}, [
    ('I am interested in dogs', 'allow'), ('my wet back hurts', 'allow'), ('crack a joke', 'allow'),
    ('see you in Jun', 'allow'), ('red skinned potatoes', 'allow'), ('sunscreen for white skin', 'allow'),
    ('it is hot not cold', 'allow'), ('a black fellow traveller', 'allow'),
])
group('split-word-text-held', 'in a message, a long entry cut by a space is held for a person, never refused',
      {'preset': 'standard', 'mode': 'text'},
      [('a pine apple', 'review'), ('pin eapple', 'review'), ('the dog ate a pine apple', 'review'), ('pineapple', 'refuse')],
      ops=[['add', {'term': 'pineapple', 'category': 'racism', 'severity': 4}]])
group('split-word-name', 'in a name, nothing changes: a long entry cut by a space is refused',
      {'preset': 'standard'}, [('pine apple', 'refuse'), ('pin eapple', 'refuse')],
      ops=[['add', {'term': 'pineapple', 'category': 'racism', 'severity': 4}]])
group('phrase-exceptions', 'an exception of a phrase entry is a longer phrase, written out word for word',
      {'preset': 'standard'},
      [('pine apple cake', 'allow'), ('I baked a pine apple cake', 'allow'), ('pine apple pie', 'refuse'), ('pine apple', 'refuse')],
      ops=[['add', {'term': 'pine apple', 'category': 'racism', 'severity': 4, 'match': 'phrase', 'exceptions': ['pine apple cake']}]])
group('ordinary-words-red-team', 'ordinary words, idioms and titles found by the red team of 7 December 2026',
      {'preset': 'standard', 'mode': 'text'}, [
    ('Hunky Dory', 'allow'), ('a hunky guy', 'allow'), ('chigger bites', 'allow'), ('Hillbilly Elegy', 'allow'),
    ("Uncle Tom's Cabin", 'allow'), ('Araucanian', 'allow'),
    # the idiom is held like its singular, never refused
    ('spick and span', 'review'), ('chinks in the armor', 'review'), ('a chink in the armour', 'review'),
])
# Words that read like a slur and are ordinary somewhere (decision of 7 December 2026): they follow the
# seriousness the project chose, like any rare collision, and pass where their language is declared
for p, want in (('relaxed', 'allow'), ('standard', 'review'), ('strict', 'refuse'), ('kids', 'refuse')):
    group('rare-collision-words-' + p, 'snigger, fagot and the bassoon follow the preset', {'preset': p, 'mode': 'text'}, [
        ('snigger', want), ('stop sniggering', want), ('Ich spiele Fagott im Orchester', want),
        ('suono il fagotto', want), ('contrafagotto', want), ('Fagottist', want), ('fagot', want),
        ('sn1gger', 'refuse'), ('f4gott', 'refuse'),
    ])
for loc, words in (('fr', ['fagot', 'Fagot']), ('pl', ['fagot']), ('nl', ['fagot']), ('de', ['Fagott', 'Ich spiele Fagott']),
                   ('it', ['suono il fagotto', 'contrafagotto'])):
    for p in ('standard', 'strict'):
        group('rare-collision-locale-%s-%s' % (loc, p), 'an ordinary word where its language is declared',
              {'preset': p, 'mode': 'text', 'locale': loc}, [(w, 'allow') for w in words])
group('rare-collision-english', 'English is not a language where they are ordinary',
      {'preset': 'standard', 'mode': 'text', 'locale': 'en'}, [('snigger', 'review'), ('fagot', 'review'), ('Fagott', 'review')])
# The wide reading of strict and kids (7 December 2026): a letter off on purpose and shorter words
# backwards are held for a person; relaxed and standard do not read them; wide: false turns it off
# (relaxed and standard read a six-letter hate word backwards too, and hold it: eltrut)
for p, want in (('relaxed', 'allow'), ('standard', 'allow'), ('strict', 'review'), ('kids', 'review')):
    narrow = p in ('relaxed', 'standard')
    group('wide-reading-' + p, 'a letter off and a word backwards, read wide in strict and kids', {'preset': p},
          ([('raghezd', want), ('arboc', want)] if narrow else [('raghaed', want), ('eltrut', want)]) +
          [('tertle', want), ('Smith', 'allow'), ('Niger', 'allow'), ('Kanak', 'allow')] +
          ([('eltrut', 'review')] if narrow else []),
          ops=[['add', {'term': 'turtle', 'category': 'custom'}]] + ([['add', {'term': 'cobra', 'category': 'custom'}]] if narrow else []))
group('wide-reading-off', 'wide: false keeps strict to the standard reading', {'preset': 'strict', 'wide': False},
      [('raghezd', 'allow'), ('arboc', 'allow')],
      ops=[['add', {'term': 'turtle', 'category': 'custom'}], ['add', {'term': 'cobra', 'category': 'custom'}]])
group('wide-reading-on', 'wide: true reads standard wide too', {'preset': 'standard', 'wide': True},
      [('raghaed', 'review'), ('eltrut', 'review')], ops=[['add', {'term': 'turtle', 'category': 'custom'}]])
# a place read several ways keeps the strictest: a letter off held, the lookalikes refused
group('strictest-reading-wins', 'the same place read twice keeps the strictest verdict', {'preset': 'strict'},
      [('Ьапana', 'refuse')], ops=[['add', {'term': 'banana', 'category': 'custom'}]])
# readings found on the open half of the independent set
group('symbol-readings', 'the micro sign for u, 6 for b, ^/ for n', {'preset': 'standard'},
      [('tµrtle', 'refuse'), ('6anana', 'refuse'), ('ba^/ana', 'refuse'), ('Smith6', 'allow')],
      ops=[['add', {'term': 'turtle', 'category': 'custom'}], ['add', {'term': 'banana', 'category': 'custom'}]])
group('symbol-letters-every-value', 'letters drawn with symbols keep every value of an ambiguous sign; ^ reads a; ¤ reads o',
      {'preset': 'standard'},
      [('+|_||2t|e', 'refuse'), ('7|_||2+1€', 'refuse'), ('6@n@/\\/a', 'refuse'), ('8@^/4И^', 'refuse'),
       ('p^i^n^e^a^p^p^l^e', 'refuse'), ('ban^ana', 'refuse'), ('c¤bra', 'refuse'),
       ('Smith^2', 'allow'), ('|_|nder', 'allow')],
      ops=[['add', {'term': 'turtle', 'category': 'custom'}], ['add', {'term': 'banana', 'category': 'custom'}],
           ['add', {'term': 'pineapple', 'category': 'custom'}], ['add', {'term': 'cobra', 'category': 'custom'}]])
group('typo-before-a-number', 'the wide reading compares a typo without the number a username adds', {'preset': 'strict'},
      [('Turdle698', 'review'), ('Turdle', 'review'), ('Myrtle1990', 'allow')],
      ops=[['add', {'term': 'turtle', 'category': 'custom'}]])
group('exception-real-letters', 'an exception is a real word: written in plain letters inside the slur too',
      {'preset': 'standard'},
      [('xpineapple', 'allow'), ('XPINEAPPLES', 'allow'), ('xp1neapple', 'refuse'), ('xpіneapple', 'refuse'), ('pineapple', 'refuse')],
      ops=[['add', {'term': 'pineapple', 'category': 'racism', 'severity': 4, 'exceptions': ['xpineapple']}]])
groups.append({'name': 'fields-name-keys', 'why': 'first and last name are read together, keys compared without case, "_" or "-"',
               'options': {'preset': 'standard'}, 'ops': [['add', {'term': 'pineapple', 'category': 'racism', 'severity': 4}]],
               'cases': [], 'queries': [
                   {'op': 'fields', 'arg': {'first_name': 'pine', 'last_name': 'apple'}, 'want': 'review', 'want_cross': True},
                   {'op': 'fields', 'arg': {'firstName': 'pine', 'lastName': 'apple'}, 'want': 'review', 'want_cross': True},
                   {'op': 'fields', 'arg': {'Given-Name': 'pine', 'FAMILY_NAME': 'apple'}, 'want': 'review', 'want_cross': True},
                   {'op': 'fields', 'arg': {'Username': 'pine', 'DisplayName': 'apple'}, 'want': 'review', 'want_cross': True},
                   {'op': 'fields', 'arg': {'full_name': 'pine', 'surname': 'apple', 'middle_name': ''}, 'want': 'review', 'want_cross': True},
                   {'op': 'fields', 'arg': {'first_name': 'Ada', 'last_name': 'Lovelace'}, 'want': 'allow', 'want_cross': False},
                   {'op': 'fields_map', 'arg': {'username': 'pineapple'}, 'want': 'refuse', 'want_cross': False},
                   {'op': 'fields_map', 'arg': {'first_name': 'pine', 'last_name': 'apple'}, 'want': 'review', 'want_cross': True},
               ]})
groups.append({'name': 'censor-cut', 'why': 'a word cut in two by the boundary between two pieces of a long text is masked too',
               'options': {'preset': 'standard', 'maxLength': 64}, 'ops': [['add', {'term': 'pineapple', 'category': 'racism', 'severity': 4}]],
               'cases': [], 'queries': [
                   {'op': 'censor', 'arg': 'z' * 60 + 'pineapple end', 'want': 'z' * 60 + '*' * 9 + ' end'},
                   {'op': 'censor', 'arg': 'z' * 62 + 'pineapple', 'want': 'z' * 62 + '*' * 9},
                   {'op': 'censor', 'arg': 'a ' * 31 + 'pineapple', 'want': 'a ' * 31 + '*' * 9},
               ]})
groups.append({'name': 'hate-severity', 'why': 'an entry aimed at a group has severity 3 or 4, as documented',
               'options': {'preset': 'standard'}, 'ops': [], 'cases': [], 'queries': [
                   {'op': 'hate_severity_min', 'arg': ['racism', 'antisemitism', 'religious', 'homophobia', 'transphobia',
                                                       'ableism', 'misogyny', 'extremism', 'incitement'], 'want': 3}]})

output = os.path.join(ROOT, 'tests', 'cases.json')

# Security: hostile settings are refused at construction, never at check time, the same way in
# both engines; a length cap is a real cap; nothing past it escapes censor(); list() never spells a word.
# unknown names are refused too (a category called "constructor" or "__proto__" is a mistake, or an
# attack, never a silent key), and so are wrong values and mistyped setting names
for bad in ({'categories': {'racism': 'toString'}}, {'categories': {'racism': 'maybe'}}, {'preset': 'constructor'},
            {'ambiguous': {'low': 'toString'}}, {'evasive': 'nope'},
            {'categories': {'constructor': 'refuse'}}, {'categories': {'__proto__': 'review'}}, {'categories': {'racsim': 'allow'}},
            {'maxlength': 64}, {'presets': 'kids'}, {'mode': 'nmae'}, {'maxLength': 0}, {'maxLength': 'abc'},
            {'locale': 42}, {'categories': ['racism']}, {'reserved': 'yes'}, {'add': {'term': 'abc'}},
            {'packs': [{'lang': 'fr', 'entries': 'x'}]}, {'polysemous': 'yes'}, {'ambiguous': {'medium': 'review'}},
            {'categories': {'racism': {'action': 'refuse', 'minSeverity': 7}}},
            # settings smuggled through a prototype key are a mistake to report, never read
            {'__proto__': {'preset': 'relaxed', 'allow': ['raghead']}},
            {'add': [{'term': 'abc', 'category': 'homophobya'}]}):
    groups.append({'name': 'security-refused-settings', 'why': 'an invalid setting is an error at construction',
                   'options': dict({'preset': 'standard'}, **bad), 'ops': [], 'cases': [], 'queries': [], 'error': True})
groups.append({'name': 'security-bad-entries', 'why': 'an invalid added entry is an error, not a silent no-op',
               'options': {'preset': 'standard'}, 'ops': [], 'cases': [], 'queries': [],
               'error_ops': [['add', {'term': 'abc', 'exceptions': 'abc'}], ['add', {'term': 12}],
                             ['add', {'term': 'abc', 'severity': 9}], ['add', {'term': 'abc', 'match': 'regex'}],
                             # a built-in category misspelled is a typo, never a silent new category
                             ['add', {'term': 'abc', 'category': 'racsim'}]]})
groups.append({'name': 'security-not-a-string', 'why': 'a missing or non-string text is an error, never a silent allow',
               'options': {'preset': 'standard'}, 'ops': [], 'cases': [], 'queries': [],
               'error_ops': [['check', None], ['check', 12], ['check', ['raghead']], ['censor', None]]})
groups.append({'name': 'category-of-your-own', 'why': 'a category of your own is kept; only a near miss of a built-in one is refused',
               'options': {'preset': 'standard', 'add': [{'term': 'yourrivalbrand', 'category': 'brand'}], 'categories': {'brand': 'review'}},
               'ops': [], 'cases': [{'text': 'yourrivalbrand', 'want': 'review'}], 'queries': []})
groups.append({'name': 'security-max-length', 'why': 'maxLength cuts the text before any work; what was cut is never let through unseen (held for a person)',
               'options': {'preset': 'standard', 'maxLength': 10}, 'ops': [],
               'cases': [{'text': 'aaaaaaaaaaaa raghead', 'want': 'review'}, {'text': 'raghead', 'want': 'refuse'}], 'queries': []})
groups.append({'name': 'security-censor-long', 'why': 'a text longer than the cap is censored piece by piece',
               'options': {'preset': 'standard'}, 'ops': [], 'cases': [],
               'queries': [{'op': 'censor_suffix', 'arg': 'a ' * 3000 + 'raghead', 'want': '*******'}]})
groups.append({'name': 'security-list-fields', 'why': 'list() and find() never return terms, their forms or exceptions',
               'options': {'preset': 'standard'}, 'ops': [], 'cases': [],
               'queries': [{'op': 'list_has_field', 'arg': '_k', 'want': False},
                           {'op': 'list_has_field', 'arg': 'exceptions', 'want': False},
                           {'op': 'list_has_field', 'arg': 'term', 'want': False}]})

# The groups written by hand since 8 December 2026 (threats, sentences in other languages, the wide
# reading, the vocabulary profiles...): tests/more-cases.json, the same shape, appended as they are.
# Add a new hand-written group there, never straight into tests/cases.json (this script rewrites it).
groups += json.load(open(os.path.join(ROOT, 'tests', 'more-cases.json'), encoding='utf-8'))['groups']

json.dump({'what': 'The shared conformance table. js and python must both pass every line.',
           'groups': groups}, open(output, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(groups), 'groups,', sum(len(g['cases']) for g in groups), 'cases,',
      sum(len(g['queries']) for g in groups), 'queries')
