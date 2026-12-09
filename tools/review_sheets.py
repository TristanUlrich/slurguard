"""Write one review sheet per language, for native speakers who check the vocabulary.

    python3 tools/review_sheets.py              # every language in GUIDE
    python3 tools/review_sheets.py hi pl        # only these

For each language it writes:
- review/<lang>.md: what we need, how to answer, then every listed word, numbered, worst first,
  with the spellings we also match, what Wiktionary says it means, how we classified it and what
  slurguard does with it today;
- review/<lang>.csv: the same rows with empty columns to fill in, for reviewers who prefer a
  spreadsheet.

Meanings come from review/glosses/<lang>.json (tools/extract_glosses.py); without that file the
sheet links to Wiktionary instead. The verdicts are the engine's own, computed here.
"""
import csv, json, os, sys, urllib.parse

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'python'))
from slurguard import create_guard  # noqa: E402

REPO = 'https://github.com/TristanUlrich/slurguard'

# Per language: its English name, languages reviewed in the same sheet, and what we most need.
GUIDE = {
    'hi': {
        'name': 'Hindi', 'with': ['ur'],
        'writing': (
            'Most people type Hindi online in Latin letters (Hinglish), and one word has many '
            'spellings: long vowels doubled or not (aa/a, ee/i, oo/u), h dropped or added, consonants '
            'doubled, letters swapped for numbers. Our Latin spellings were derived automatically from '
            'Wiktionary\'s romanizations and nobody has checked them. This is why slurguard catches '
            '0 of the 24 Hindi slurs of Multilingual HateCheck today: they are typed in Latin letters.'),
        'wanted': [
            'For each word: is it really offensive, and how much? Many Hindi words are insults in one '
            'sense and ordinary in another (an animal, a colour, a relative).',
            'The Latin spellings people really type for each word, and the ones in our list that '
            'nobody uses or that are ordinary words.',
            'Short forms used in chat: two- or three-letter abbreviations of abuse, and what they '
            'stand for.',
            'Indian first names, family names and place names that look like one of our spellings '
            '(we must never block a real person\'s name).',
            'Missing slurs, by the group they target (list below). Caste slurs are a known gap.',
        ],
        'groups': [
            'religion: Muslims, Hindus, Sikhs, Christians, others',
            'caste: Dalits and other castes (please name the caste targeted; these are the most '
            'sensitive and the least covered)',
            'region and ethnicity: people from the North-East, South India, Bihar, Kashmir, Bengal, others',
            'nationality: Pakistanis, Nepalis, Africans, Chinese, others',
            'skin colour',
            'women',
            'gay, lesbian, bisexual and trans people, and hijras',
            'disabled people',
        ],
        'also': (
            'Urdu: Hindi and Urdu speakers type the same Latin spellings in chat, so the Urdu entries '
            'are in this sheet too (section U). Review them if you can read them or recognise the '
            'Latin spellings; skip them otherwise.'),
    },
    'ar': {'name': 'Arabic', 'with': [], 'writing': 'Many people type Arabic in Latin letters with numbers for the letters Latin lacks (Arabizi: 3 for ع, 7 for ح, 5 for خ), and dialects differ a lot.', 'wanted': ['Dialect words (Egyptian, Levantine, Gulf, Maghrebi, others) and which dialect they belong to.', 'Arabizi spellings of the words below.'], 'groups': []},
    'es': {'name': 'Spanish', 'with': [], 'writing': 'A word can be a slur in one country and harmless in another.', 'wanted': ['Which country or region each word is offensive in.'], 'groups': []},
    'pt': {'name': 'Portuguese', 'with': [], 'writing': 'Brazilian and European Portuguese differ.', 'wanted': ['Whether each word is Brazilian, European or both.'], 'groups': []},
    'zh': {'name': 'Chinese', 'with': [], 'writing': 'People get around filters with pinyin, initials and homophone puns.', 'wanted': ['Pinyin and initial-letter forms of the words below, and homophones used to dodge filters.'], 'groups': []},
    'de': {'name': 'German', 'with': [], 'writing': 'Some words are dated but neutral to many speakers.', 'wanted': ['Words that are dated rather than offensive.'], 'groups': []},
    'nl': {'name': 'Dutch', 'with': [], 'writing': 'The Netherlands and Flanders differ.', 'wanted': ['Whether each word is Dutch, Flemish or both.'], 'groups': []},
    'it': {'name': 'Italian', 'with': [], 'writing': 'Many vulgar words are everyday swearing rather than insults.', 'wanted': ['Regional slurs, north and south.'], 'groups': []},
    'pl': {'name': 'Polish', 'with': [], 'writing': 'People often type without Polish letters (a for ą, l for ł).', 'wanted': ['Entries that are ordinary nouns, and spellings without Polish letters.'], 'groups': []},
    'ru': {'name': 'Russian', 'with': [], 'writing': 'People type Russian in Latin letters too.', 'wanted': ['Which words of mat are general swearing rather than slurs, and Latin-letter spellings.'], 'groups': []},
    'tr': {'name': 'Turkish', 'with': [], 'writing': 'People often type ı, ş, ğ as i, s, g.', 'wanted': ['Spellings without Turkish letters, and words that are also names.'], 'groups': []},
}
LANG_NAMES = {'ur': 'Urdu'}
ISSUES = {'hi': 1, 'ar': 2, 'es': 3, 'pt': 4, 'zh': 5, 'de': 6, 'nl': 7, 'it': 8, 'pl': 9, 'ru': 10, 'tr': 11}

SEVERITY_SCALE = [
    ('4', 'the worst: a slur aimed at a group, that would shock anyone'),
    ('3', 'insulting toward a group, but less loaded'),
    ('2', 'vulgar or sexual swearing, not aimed at a group'),
    ('1', 'a mild insult (fool, idiot)'),
    ('0', 'not offensive'),
]
CATEGORIES = ['racism', 'antisemitism', 'religious', 'caste', 'homophobia', 'transphobia', 'misogyny',
              'ableism', 'extremism', 'incitement', 'insult', 'profanity', 'sexual']
SECTION = {4: ('A', 'Severity 4: the worst'), 3: ('B', 'Severity 3: insulting toward a group'),
           2: ('C', 'Severity 2: vulgar or sexual'), 1: ('D', 'Severity 1: mild insults (not filtered today)')}

GUARDS = {}
UNLISTED = {}


def verdict(term, lang=None):
    key = lang
    if key not in GUARDS:
        GUARDS[key] = create_guard('standard', locale=lang) if lang else create_guard('standard')
    return GUARDS[key].check(term)['verdict']


def load(lang):
    """Base entries of a language with their inflected forms and Latin spellings."""
    with open(os.path.join(ROOT, 'data/sources/wiktionary.json'), encoding='utf-8') as f:
        wikt = [e for e in json.load(f)['entries'] if e['lang'] == lang]
    with open(os.path.join(ROOT, 'data/sources/romanized.json'), encoding='utf-8') as f:
        latin = [e for e in json.load(f)['entries'] if e['lang'] == lang]
    base = {e['id']: dict(e, forms=[], latin=[]) for e in wikt if not e.get('form_of')}
    for e in wikt:
        if e.get('form_of') in base:
            base[e['form_of']]['forms'].append(e['term'])
    for e in latin:
        if e.get('latin_of') in base:
            base[e['latin_of']]['latin'].append(e['term'])
    gpath = os.path.join(ROOT, 'review', 'glosses', f'{lang}.json')
    glosses = json.load(open(gpath, encoding='utf-8'))['words'] if os.path.exists(gpath) else None
    rows = sorted(base.values(), key=lambda e: (-e['severity'], e['category'], e['term']))
    if glosses is not None:
        doc = json.load(open(gpath, encoding='utf-8'))
        UNLISTED[lang] = doc.get('unlisted', {})
    return rows, glosses


def meaning(e, glosses, name):
    if glosses is None:
        return None
    g = glosses.get(e['term'])
    if not g or not g['senses']:
        return 'no definition found'
    parts = []
    for s in g['senses'][:4]:
        lab = f" ({', '.join(s['labels'])})" if s['labels'] else ''
        gloss = s['gloss'].replace(' — ', ', ').replace('—', ', ')  # house style: no em dash
        parts.append(f"{gloss}{lab}")
    more = f" (+{len(g['senses']) - 4} more)" if len(g['senses']) > 4 else ''
    return '; '.join(parts) + more


def wikt_link(term, name):
    return f"https://en.wiktionary.org/wiki/{urllib.parse.quote(term.replace(' ', '_'))}#{urllib.parse.quote(name)}"


def esc(s):
    return str(s).replace('|', '\\|').replace('\n', ' ')


def flags(e):
    out = []
    if e.get('held'):
        out.append('held for a person, never refused')
    c = e.get('collides_with', '')
    why = []
    if 'ordinary sense' in c:
        why.append('also has an ordinary meaning')
    if 'real name' in c or 'proper name' in c:
        why.append('also a name or place')
    if 'ordinary in' in c:
        why.append('looks like an ordinary word in another language')
    if e.get('ambiguous'):
        out.append('treated as possibly innocent (' + ', '.join(why or ['ordinary elsewhere']) + ')')
    return '; '.join(out)


def intro(lang, g, n_rows, has_glosses):
    name = g['name']
    L = [
        f'# Review sheet: {name}',
        '',
        f'> **Content warning.** This page lists slurs and offensive words in {name}'
        + (' and ' + ', '.join(LANG_NAMES[x] for x in g['with']) if g['with'] else '')
        + '. It exists so that people who speak the language can tell us where the list is wrong.',
        '',
        f'**Thank you for helping.** slurguard is an open-source filter that keeps slurs out of '
        f'usernames, chats and comments, in apps and games. Its {name} words come from Wiktionary and '
        f'were classified by a program; no {name} speaker has ever checked them. You can fix that.',
        '',
        '## What we need from you',
        '',
    ]
    L += [f'{i}. {w}' for i, w in enumerate(g['wanted'], 1)]
    L += ['', f'**How {name} is written online.** {g["writing"]}', '']
    if g.get('also'):
        L += [f'**{g["also"]}**', '']
    L += [
        '## How to answer',
        '',
        f'Reply in the [{name} issue]({REPO}/issues/{ISSUES[lang]}) by row '
        'number (a letter for the section, then a number: B7, C12). Write only the rows where something is wrong or missing: a row you skip means "fine" '
        'or "I don\'t know". You can answer in several comments, over several days.',
        '',
        '```',
        'B2: OK',
        'B3: not offensive. It means "<meaning>" and nobody uses it as an insult.',
        'B7: severity 2, not 3. Rude but not aimed at a group.',
        'B9: category should be caste, not racism (targets <caste>).',
        'C4: add spellings: <spelling>, <spelling>. Remove: <spelling> (that is an English word).',
        'C12: also a common family name in Maharashtra. Unsure about the insult sense.',
        'missing: <word as typed>, means <meaning>, targets <group>, severity 4, very common in games.',
        '```',
        '',
        f'Prefer a spreadsheet? Download [{lang}.csv]({lang}.csv), fill the empty columns, and attach '
        'it to a comment (GitHub accepts .csv files: drag it into the comment box).',
        '',
        '**Severity**, from our point of view (a game chat or a username):',
        '',
    ]
    L += [f'- **{k}**: {v}' for k, v in SEVERITY_SCALE]
    L += ['', '**Categories**: ' + ', '.join(f'`{c}`' for c in CATEGORIES) +
          '. If none fits, say so in words.', '']
    L += [
        '## Please read: what makes a review useful',
        '',
        '- **Answer from what you know as a speaker.** It is the one thing we cannot get elsewhere. '
        'AI tools are often wrong about slurs and slang: they invent meanings, spellings and '
        'severities with confidence. If you use one to translate or to write in English, fine, but '
        'every judgement should be yours. Please do not paste this sheet into a chatbot and send us '
        'its answer.',
        '- **"Unsure" is a useful answer.** Say how sure you are when it is not obvious, and if a word '
        'depends on the region, the age of the speaker or the tone, say so.',
        '- **Only words you know yourself.** Please do not copy words from another list or website: '
        'they have their own licences and we cannot use them.',
        '- **No real people.** Do not write the name of a real private person in an issue.',
        '- **Take care of yourself.** This list is unpleasant to read. Stop whenever you want; '
        'ten minutes on section A already helps more than anything we can do without you.',
        '',
        '## What happens with your answers',
        '',
        'We check each point, change the list, and write the decision with your reason in '
        '`data/exceptions.json` (so it can be undone and explained later). Then we measure the change '
        'on our benchmark of 233,614 real names, so a fix never blocks real people. Your name goes in '
        'the changelog of the release that ships it.',
        '',
        '## The columns',
        '',
        '- **word**: the entry as listed, its romanization in italics (from Wiktionary) and its '
        'inflected forms in brackets when we have them.',
        '- **also matched as**: Latin-letter spellings we match for it.',
        f'- **meaning**: ' + ('what Wiktionary says, with its usage labels (offensive, vulgar, slang...). '
                             'Our classification comes from those labels: if the meaning is wrong, our '
                             'classification probably is too.' if has_glosses else
                             'a link to the Wiktionary page the entry came from.'),
        '- **listed as**: our category and severity.',
        f'- **today**: what slurguard does with the word written alone, for a project that has not '
        f'declared a language / for one that declares {name}: `refuse`, `review` (held for a person) '
        'or `allow`. Notes say when a word is treated as possibly innocent.',
        '',
        f'{n_rows} rows. Generated by `tools/review_sheets.py` from the data in this repository. '
        'Meanings: Wiktionary via Kaikki.org, CC BY-SA 4.0.',
        '',
    ]
    return L


def table(rows, start, lang, name, glosses, csv_rows, section_letter):
    L = ['| # | word | also matched as | meaning | listed as | today |', '|---|---|---|---|---|---|']
    n = start
    for e in rows:
        n += 1
        m = meaning(e, glosses, name)
        rom = (glosses or {}).get(e['term'], {}).get('romanization', [])
        word = e['term'] + (f" *{', '.join(rom)}*" if rom and rom[0] != e['term'] else '') \
            + (f" ({', '.join(e['forms'])})" if e['forms'] else '')
        latin = ', '.join(e['latin'])
        today = f"{verdict(e['term'])} / {verdict(e['term'], lang)}"
        if e['latin']:
            today += f"; Latin: {verdict(e['latin'][0])} / {verdict(e['latin'][0], lang)}"
        note = flags(e)
        cell_m = esc(m) if m is not None else f"[Wiktionary]({wikt_link(e['term'], name)})"
        if glosses is not None:
            cell_m += f" [↗]({wikt_link(e['term'], name)})"
        L.append(f"| {section_letter}{n} | {esc(word)} | {esc(latin)} | {cell_m} | "
                 f"{e['category']} · {e['severity']} | {today}{('<br>' + esc(note)) if note else ''} |")
        csv_rows.append({'row': f'{section_letter}{n}', 'word': e['term'], 'forms': ' '.join(e['forms']),
                         'latin_spellings': ' '.join(e['latin']), 'meaning': m or '',
                         'listed_category': e['category'], 'listed_severity': e['severity'],
                         'today': today, 'decision (OK / change / not offensive / name / unsure)': '',
                         'correct_category': '', 'correct_severity (0-4)': '', 'spellings_to_add': '',
                         'spellings_to_remove': '', 'how_sure (sure / likely / unsure)': '', 'note': ''})
    return L, n


def sheet(lang):
    g = GUIDE[lang]
    name = g['name']
    rows, glosses = load(lang)
    extra = [(x, *load(x)) for x in g['with']]
    total = len(rows) + sum(len(r) for _, r, _ in extra)
    L = intro(lang, g, total, glosses is not None)
    csv_rows = []
    n = 0
    for sev in (4, 3, 2, 1):
        part = [e for e in rows if e['severity'] == sev]
        if not part:
            continue
        letter, title = SECTION[sev]
        L += [f'## {letter}. {title} ({len(part)})', '']
        t, _ = table(part, 0, lang, name, glosses, csv_rows, letter)
        L += t + ['']
    for x, xrows, xgl in extra:
        xname = LANG_NAMES[x]
        L += [f'## U. {xname} entries ({len(xrows)})', '',
              f'{xname} entries, worst first. The "today" column is for a project that declares {name}.', '']
        t, _ = table(xrows, 0, lang, xname, xgl, csv_rows, 'U')
        L += t + ['']
    for code in [lang] + g['with']:
        un = UNLISTED.get(code, {})
        if not un:
            continue
        cname = name if code == lang else LANG_NAMES[code]
        L += [f'## N. Not in our list: {cname} words Wiktionary labels offensive ({len(un)})', '',
              'Wiktionary marks these as offensive, derogatory or vulgar in at least one sense, but our '
              'program left them out (usually because their ordinary sense is far more common). Tell '
              'us any that people really use as insults, with the row number.', '',
              '| # | word | meaning | labels |', '|---|---|---|---|']
        for i, (word, senses) in enumerate(un.items(), 1):
            m = '; '.join(x['gloss'].replace('—', ', ') for x in senses[:3])
            labs = ', '.join(sorted({l for x in senses for l in x['labels']}))
            L.append(f'| N{i} | {esc(word)} | {esc(m)} | {labs} |')
            csv_rows.append({k: '' for k in csv_rows[0]} | {'row': f'N{i}', 'word': word, 'meaning': m,
                             'listed_category': 'not listed', 'listed_severity': ''})
        L += ['']
    if g['groups']:
        L += ['## M. Missing words', '',
              'Slurs that people really use and that are not above. For each: the word as people type '
              'it (and in its own script if it has one), what it means, the group it targets, a severity, '
              'and how common it is. Groups to think about:', '']
        L += [f'- {x}' for x in g['groups']]
        L += ['']
    return '\n'.join(L), csv_rows, total


def main():
    wanted = sys.argv[1:] or list(GUIDE)
    os.makedirs(os.path.join(ROOT, 'review'), exist_ok=True)
    for lang in wanted:
        text, csv_rows, total = sheet(lang)
        with open(os.path.join(ROOT, 'review', f'{lang}.md'), 'w', encoding='utf-8') as f:
            f.write(text + '\n')
        with open(os.path.join(ROOT, 'review', f'{lang}.csv'), 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(csv_rows[0]))
            w.writeheader()
            w.writerows(csv_rows)
        print(lang, total, 'rows')


main()
