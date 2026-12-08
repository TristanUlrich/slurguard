"""Write one review sheet per language, for native speakers who want to check the vocabulary.

    python3 tools/review_sheets.py              # the languages listed in LANGUAGES
    python3 tools/review_sheets.py pl de        # only these

Each sheet (review/<lang>.md) lists the base entries of one language that a preset filters
(severity 2 to 4), worst first, numbered so a reviewer can answer "12: not offensive". Inflected
forms are left out: they follow their base word. Severity 1 (mildly pejorative) is left out
because no preset filters it.
"""
import json, os, sys, urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'python'))
from slurguard import create_guard  # noqa: E402  (the verdicts shown are the engine's own)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SOURCES = [('data/sources/wiktionary.json', 'Wiktionary'), ('data/sources/romanized.json', 'romanized')]
OUT = os.path.join(ROOT, 'review')

# first wave: the languages measured weakest on Multilingual HateCheck, and large ones with no
# outside measurement yet
LANGUAGES = {
    'hi': 'Hindi', 'ar': 'Arabic', 'es': 'Spanish', 'pt': 'Portuguese', 'zh': 'Chinese',
    'de': 'German', 'nl': 'Dutch', 'it': 'Italian', 'pl': 'Polish', 'ru': 'Russian', 'tr': 'Turkish',
}

SEVERITY = {4: 'a slur aimed at a group, marked as such', 3: 'derogatory toward a group',
            2: 'weaker: vulgar, obscene, or mildly derogatory'}
# which preset each section shows: the hate words under the default, the vulgar ones under
# strict, the first preset that does anything with them
PRESET = {4: 'standard', 3: 'standard', 2: 'strict'}

CATEGORY = {
    'racism': 'racism', 'antisemitism': 'antisemitism', 'religious': 'religion',
    'homophobia': 'homophobia', 'transphobia': 'transphobia', 'misogyny': 'misogyny',
    'ableism': 'ableism', 'extremism': 'extremism', 'incitement': 'incitement to suicide',
    'insult': 'insult', 'profanity': 'profanity', 'sexual': 'sexual',
}


def entries_for(lang):
    out = []
    for path, kind in SOURCES:
        with open(os.path.join(ROOT, path), encoding='utf-8') as f:
            data = json.load(f)
        for e in data['entries']:
            if e.get('lang') != lang or e.get('form_of') or e.get('severity', 0) < 2:
                continue
            out.append((e, kind))
    out.sort(key=lambda x: (-x[0]['severity'], x[0]['category'], x[0]['term'].lower()))
    return out


GUARDS = {}


def verdict(term, preset, lang=None):
    key = (preset, lang)
    if key not in GUARDS:
        GUARDS[key] = create_guard(preset, locale=lang) if lang else create_guard(preset)
    return GUARDS[key].check(term)['verdict']


def check_link(e, kind, name):
    if kind != 'Wiktionary':
        return 'Latin-letter spelling (no Wiktionary page)'
    url = 'https://en.wiktionary.org/wiki/' + urllib.parse.quote(e['term'].replace(' ', '_'))
    return f'[Wiktionary]({url}#{urllib.parse.quote(name)})'


def cell(s):
    return str(s).replace('|', '\\|')


def sheet(lang, name):
    rows = entries_for(lang)
    by_sev = {s: sum(1 for e, _ in rows if e['severity'] == s) for s in (4, 3, 2)}
    lines = [
        f'# Review sheet: {name}',
        '',
        '> **Content warning.** This page lists slurs and offensive words in ' + name + '. It exists so that '
        'people who speak the language can tell us where the list is wrong.',
        '',
        f'slurguard filters these {len(rows)} {name} words. Most of them come from Wiktionary and have '
        'never been read by someone who speaks the language. You can help in two ways, and even ten '
        'minutes is useful:',
        '',
        '1. **Tell us what is wrong in this list.** A word that is not offensive, or only offensive in '
        'another sense; a common first name, family name or place; a word that is offensive but '
        'filed under the wrong category or severity.',
        '2. **Tell us what is missing.** Slurs that people actually use in ' + name + ' and that are not '
        'here, including the spellings people type online (Latin letters, shortened, with numbers).',
        '',
        'Reply in the issue for your language, using the numbers below, for example:',
        '',
        '```',
        '12: not offensive, it is the ordinary word for "farmer"',
        '40: a common family name in the north',
        'missing: <word>, aimed at <group>, very common in games',
        '```',
        '',
        'You do not need to code, install anything or check every line: start with the first section, '
        'which matters most. Please only suggest words you know yourself, not copied from another '
        'list (other lists have their own licences). Every decision is written down with its reason '
        'in `data/exceptions.json`, so it can be undone.',
        '',
        'The two verdict columns are what slurguard does today with the word written alone: '
        '**refuse**, **review** (held for a person) or **allow**, first for a project that has not '
        'declared a language, then for a project that declares ' + name + '. A word can be allowed '
        'without a declared language because it is ordinary in another language.',
        '',
        f'Generated by `tools/review_sheets.py` from the data in this repository.',
        '',
    ]
    n = 0
    for sev in (4, 3, 2):
        part = [(e, k) for e, k in rows if e['severity'] == sev]
        if not part:
            continue
        pre = PRESET[sev]
        lines += [f'## Severity {sev}: {SEVERITY[sev]} ({len(part)})', '',
                  f'Verdicts under the `{pre}` preset.', '',
                  f'| # | word | category | no language declared | {name} declared | check |',
                  '|---|---|---|---|---|---|']
        for e, kind in part:
            n += 1
            lines.append(f"| {n} | {cell(e['term'])} | {CATEGORY.get(e['category'], e['category'])} | "
                         f"{verdict(e['term'], pre)} | {verdict(e['term'], pre, lang)} | "
                         f"{check_link(e, kind, name)} |")
        lines.append('')
    return '\n'.join(lines), len(rows), by_sev


def main():
    wanted = sys.argv[1:] or list(LANGUAGES)
    os.makedirs(OUT, exist_ok=True)
    for lang in wanted:
        text, total, by_sev = sheet(lang, LANGUAGES[lang])
        with open(os.path.join(OUT, f'{lang}.md'), 'w', encoding='utf-8') as f:
            f.write(text)
        print(lang, total, by_sev)


main()
