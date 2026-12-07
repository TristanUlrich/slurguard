"""Import the English list from dsojevic/profanity-list (MIT, (c) 2021 David Sojevic),
sorted entry by entry, into data/sources/dsojevic.json.

    python3 tools/import_dsojevic.py

Nothing gets in without being classified here, with its reason:
  - words that people use to describe themselves (enby, cishet, twink...) and first names
    (Jesus) are REMOVED: refusing them would mean refusing those people;
  - words that are also ordinary words or names are AMBIGUOUS (pansy is a flower, spic is
    in "spick and span"): held for a human to review, never refused in the standard preset;
  - slurs aimed at a group go into the hate categories; everything else (sexual, crude,
    shocking) goes into the optional categories, which are off by default.
An entry already present in our own list is not duplicated.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
SRC = os.environ.get('DSOJEVIC') or os.path.join(ROOT, 'bench', 'data', 'raw', 'lists', 'dsojevic', 'en.json')

REMOVED = {
    'cishet': 'descriptive word, not a slur', 'enby': 'non-binary people use this word for themselves',
    'transbian': 'self-description', 'gaysian': 'self-description', 'twink': 'self-description',
    't-girl': 'self-description', 'bicon': 'self-description (bisexual icon)', 'switch hitter': 'also baseball',
    'gym bunny': 'slang without hate', 'muscle mary': 'in-community slang', 'rice queen': 'in-community slang',
    'potato queen': 'in-community slang', 'chicken queen': 'in-community slang', 'bean queen': 'in-community slang',
    'grey queen': 'in-community slang', 'brownie king': 'in-community slang', 'neonazi': 'description, not a slur',
    'swastika': 'sacred Hindu and Buddhist symbol before it was a Nazi one', 'haji': 'honorific title, family name',
    'jesus': 'common first name (Jesús)', 'christ': 'proper name, first name Christ', 'jesus christ': 'proper name',
    'hell': 'village in Norway, family name', 'nambla': 'name of an organisation', 'onlyfans': 'brand name',
    'playboy': 'brand name', 'pornhub': 'brand name', 'literotica': 'brand name', 'bellesa': 'brand name',
    'dipsea': 'brand name', 'frolicme': 'brand name', 'jerkmate': 'brand name', 'mvtube': 'brand name',
    'thumbzilla': 'brand name', 'babeland': 'brand name', 'cialis': 'name of a medicine',
    'santorum': 'family name of a politician', 'nutten': 'already covered by the German benchmark list',
    'domination': 'ordinary word', 'intercourse': 'ordinary word', 'lovemaking': 'ordinary word',
    'missionary position': 'ordinary word', 'collaring': 'ordinary word', 'fingering': 'ordinary word (music)',
    'genitals': 'medical word', 'rectum': 'medical word', 'semen': 'medical word', 'breasts': 'medical word',
    'nipples': 'ordinary word', 'panties': 'ordinary word', 'nude': 'ordinary word (a colour)', 'topless': 'ordinary word',
    'incest': 'ordinary word', 'necrophilia': 'medical word', 'paedophilia': 'medical word', 'homoerotic': 'ordinary word',
    'pornography': 'ordinary word', 'anal': 'ordinary word (anal retentive)', 'ejaculate': 'medical word',
    'orgasm': 'ordinary word', 'sex': 'ordinary word', 'threesome': 'ordinary word', 'bareback': 'ordinary word (horse riding)',
}
# Group slurs get a category. The other racial and lgbtq tags follow the default rule.
TRANSPHOBIC = {'shemale', 'tranny', 'ladyboy', 'dickgirl', 'cuntboy', 'hermie'}
# Ordinary words or names (frequent ambiguity): never refused in the standard preset.
FREQUENT = {'coons': 'family name Coons (8,374 Americans)', 'pansy': 'a flower', 'sissy': 'ordinary word', 'cissy': 'first name', 'poof': 'onomatopoeia',
            'spic': 'spick and span',
            # a form whose sibling's collision is about this very form (red team of 7 December 2026):
            # the collision is written per form, never copied to the whole group, because "spics",
            # "wogs" or "krauts" collide with nothing and must stay refused
            'spick': 'spick and span (spick, not spic, is the word in the idiom)',
            'chinks': 'the idiom "chinks in the armour" (the singular, en.racist.08, is held for the same reason)',
            'kraut': 'sauerkraut', 'jap': 'common abbreviation', 'wog': 'family name',
            'golliwog': 'name of a doll', 'chinaman': 'place names', 'ladyboy': 'used without hate in Thailand',
            'darkie': 'family name', 'honkey': 'family name Honkey', 'eyetie': 'rare', 'greaseball': 'ordinary word',
            'frogeater': 'mocking nickname', 'pikey': 'family name Pike', 'leso': 'Spanish word',
            'boner': 'family name', 'cumming': 'family name Cumming', 'poon': 'family name Poon',
            'snatch': 'ordinary word', 'grope': 'ordinary word', 'bloody': 'ordinary word', 'cock': 'a rooster',
            'spunk': 'ordinary word (courage)', 'tosser': 'ordinary word', 'crap': 'ordinary word', 'bugger': 'ordinary word',
            'sodding': 'ordinary word', 'shota': 'Japanese first name Shota', 'skeet': 'clay pigeon shooting', 'boob': 'ordinary word',
            'dick': 'first name Dick', 'pussy': 'a cat', 'spastic': 'former medical term', 'retard': 'ordinary word',
            'bastard': 'ordinary word', 'bitch': 'a female dog', 'arse': 'ordinary word', 'ass': 'a donkey'}
RARE = {'hymie': 'first name Hymie', 'fagot': 'family name and a bassoon',
        'wigger': 'German family name Wigger', 'wiggers': 'family name Wiggers', 'whigger': 'rare', 'wigga': 'rare'}
CATS = {'general': 'profanity', 'sexual': 'sexual', 'shock': 'sexual'}
INSULTS = {'bitch', 'bastard', 'cunt', 'fuckhead', 'fucktard', 'fuckwad', 'fuckwit', 'shithead', 'tosser', 'arsehole'}
ABLEIST = {'spastic', 'retard'}

existing = (sys.path.insert(0, os.path.join(ROOT, 'tools')) or __import__('built_data').load_all())
already = {e['term'].lower().replace(' ', '').replace('-', '') for e in existing['entries'] if not e['id'].startswith('dsojevic.')}
already.add('fagot')     # already covered: the faggot entry reads doubled letters, and Fagot awaits a maintainer decision

output, log = [], []
seen_ids = set()
for item in json.load(open(SRC, encoding='utf-8')):
    forms = [f.replace('*', '').strip() for f in item['match'].split('|')]
    tags = item.get('tags', [])
    for k, f in enumerate(forms):
        if not f:
            continue
        key = f.lower()
        if key in REMOVED or forms[0].lower() in REMOVED:
            log.append((f, 'removed: ' + REMOVED.get(key, REMOVED.get(forms[0].lower(), ''))))
            continue
        if key.replace(' ', '').replace('-', '') in already:
            log.append((f, 'already in our list'))
            continue
        if 'racial' in tags:
            cat = 'racism'
        elif 'lgbtq' in tags:
            cat = 'transphobia' if key.replace('-', '').replace(' ', '') in TRANSPHOBIC else 'homophobia'
        elif 'religious' in tags:
            cat = 'racism' if key in ('raghead', 'rag head') else 'profanity'
        else:
            cat = CATS.get(tags[0] if tags else 'general', 'profanity')
        if key in INSULTS:
            cat = 'insult'
        if key in ABLEIST:
            cat = 'ableism'
        compact = key.replace(' ', '').replace('-', '')
        ident = 'dsojevic.%s.%d' % (item['id'], k)
        while ident in seen_ids:                 # the original list sometimes reuses an identifier
            ident += 'b'
        seen_ids.add(ident)
        e = {'id': ident, 'term': f, 'lang': 'en', 'category': cat,
             'severity': int(item.get('severity', 3)), 'source': 'dsojevic/profanity-list (MIT)'}
        if ' ' in f or '-' in f:
            e['match'] = 'phrase'
            e['term'] = f.replace('-', ' ')
        elif len(compact) < 5 or compact in FREQUENT:
            e['match'] = 'word'
        else:
            e['match'] = 'anywhere'
        if compact in FREQUENT:
            e['ambiguous'] = 'high'
            e['collides_with'] = FREQUENT[compact]
        elif compact in RARE:
            e['ambiguous'] = 'low'
            e['collides_with'] = RARE[compact]
        if compact.startswith('finoc'):
            e['ordinary_in'] = ['it']          # finocchio: fennel in Italian, and an Italian family name
            e['ambiguous'] = 'high'
            e['collides_with'] = 'fennel in Italian, a family name'
            e['match'] = 'word'
        if compact == 'lesbo':
            e['match'] = 'word'                # Lesbos, Lesbois, Lesbordes: places
        exc = [x.replace('*', key) for x in item.get('exceptions', [])]
        if exc and e['match'] == 'anywhere':
            e['exceptions'] = exc
        output.append(e)
        log.append((f, '%s, %s, severity %d%s' % (cat, e['match'], e['severity'],
                                                  ', ambiguous ' + e['ambiguous'] if 'ambiguous' in e else '')))

os.makedirs(os.path.join(ROOT, 'data', 'sources'), exist_ok=True)
json.dump({'source': 'https://github.com/dsojevic/profanity-list', 'license': 'MIT, Copyright (c) 2021 David Sojevic',
           'entries': output}, open(os.path.join(ROOT, 'data', 'sources', 'dsojevic.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
with open(os.path.join(ROOT, 'docs', 'import-dsojevic.md'), 'w', encoding='utf-8') as f:
    f.write('# Import of dsojevic/profanity-list, form by form\n\nProduced by `tools/import_dsojevic.py`.\n\n')
    f.write('| form | decision |\n|---|---|\n')
    for form, d in log:
        f.write('| %s | %s |\n' % (form, d))
from collections import Counter
print(len(output), 'entries imported', Counter(e['category'] for e in output))
print(Counter(d.split(':')[0].split(',')[0] for _, d in log))
