"""Hindi and Urdu as people type them: Latin spellings of the Wiktionary entries.

Wiktionary files Hindi words in Devanagari and Urdu words in Arabic script, with a scholarly
romanization (cūtiyā, gāṇḍū). Online, the same words are typed in plain Latin letters (chutiya,
gaandu). This tool reads the romanization of every Hindi and Urdu entry already in
data/sources/wiktionary.json and writes the spellings people type:

  - diacritics dropped, and the scholarly letters spelled the usual way: c -> ch, x -> kh,
    s with an accent -> sh, the retroflex r written r or d (bhosri, bhosdi);
  - each long vowel written single or doubled (a/aa, i/ee, u/oo): gandu, gaandu;
  - the inflected forms of a noun or adjective too (plural, oblique case, vocative), from the
    romanization Wiktionary gives each of them, when they have six letters or more (a verb's
    conjugations are left out: many are short and ordinary);
  - a short list of very common spellings Wiktionary does not give (bhenchod), each tied to its
    entry.

Every spelling is HELD for a person, never refused by default: a Latin spelling is new ground
for collisions with names and words of other languages, and nobody has checked them one by one.
Left out: entries Wiktionary mostly uses innocently (polysemous), mild insults (severity 1:
"bureaucracy", "wears glasses" have no place in a username filter), spellings of under four
letters, spellings that are English words, and the entries decided against in SKIP below.

    python3 tools/build_romanized.py            # reads the Wiktionary dump (about 7 minutes)
    python3 tools/build_romanized.py scan.json  # saves the scan there, or reads it if it exists

Writes data/sources/romanized.json. Source: Wiktionary (CC BY-SA 4.0), via Kaikki.org.
"""
import gzip
import itertools
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)

LANGS = ('hi', 'ur')
OUT = os.path.join(ROOT, 'data', 'sources', 'romanized.json')

# Spellings left out after reading them (the reason is kept with each).
SKIP = {
    'isai': 'Christian, a neutral word (the Wiktionary entry carries no offensive tag on the Latin side)',
    'muhammadi': 'Muhammadan, also a family name',
    'mama': 'maternal uncle; also mama in most languages',
    'khasam': 'master, husband: mostly ordinary',
    'akhrot': 'walnut',
    'chamar': 'a caste name also used by its members and as a surname',
    'harijan': 'a historical name for Dalits, still in official and personal use',
    'kafir': 'also a surname and a theological term',
    'chod': 'also how people type chhod, "leave" (mujhe chod do)',
    'chodna': 'also how people type chhodna, "to leave"',
    'hijra': 'also the name of a third-gender community in South Asia, used by its members',
    'machhar': 'mosquito, its everyday meaning',
    'khatmal': 'bedbug, its everyday meaning',
}

# Common spellings Wiktionary does not give, each tied to a romanization it does give.
EXTRA = {
    'bahancod': ['bahenchod', 'behenchod', 'bhenchod', 'benchod', 'behnchod'],
    'mādarcod': ['maderchod', 'madarchood'],
    'cūtiyā': ['chutia', 'chootia'],
    'bhosṛīke': ['bhosdike', 'bhosadike'],
}


CASES = {'plural', 'oblique', 'vocative', 'direct'}
NOT_CASES = {'romanization', 'transliteration', 'alternative', 'synonym', 'related', 'derived', 'abstract-noun',
             'causative', 'agentive', 'diminutive', 'augmentative'}


def scan(path=None):
    """Hindi and Urdu entries of the dump that have an offensive sense, with their romanizations."""
    if path and os.path.exists(path):
        return json.load(open(path, encoding='utf-8'))
    import build_wiktionary as bw
    out, codes = [], tuple('"lang_code": "%s"' % c for c in LANGS)
    with gzip.open(bw.SRC, 'rt', encoding='utf-8') as f:
        for line in f:
            if not any(c in line for c in codes) or not any(m in line for m in bw.MARKERS):
                continue
            d = json.loads(line)
            if d.get('lang_code') not in LANGS or not any(bw.offensive_sense(s)[0] for s in d.get('senses') or []):
                continue
            roms = sorted({fm['form'] for fm in d.get('forms') or []
                           if {'romanization', 'transliteration'} & set(fm.get('tags') or [])})
            # the inflected forms of its own table (plural, oblique, vocative) carry their romanization
            # (only the cases and numbers of a noun or adjective: not the related words a table lists)
            inflected = sorted({fm['roman'] for fm in d.get('forms') or [] if fm.get('roman')
                                and ' ' not in fm['roman'] and CASES & set(fm.get('tags') or [])
                                and not NOT_CASES & set(fm.get('tags') or [])})
            out.append({'word': d['word'], 'code': d['lang_code'], 'rom': roms, 'inflected': inflected})
    if path:
        json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False)
    return out


def typed(rom):
    """The spellings people type for a scholarly romanization."""
    r = rom.lower().replace("'", '').replace('’', '')
    r = r.replace('ṛh', 'rh').replace('ṛ', 'R')
    r = r.replace('c', 'ch').replace('x', 'kh').replace('ś', 'sh').replace('ṣ', 'sh')
    r = unicodedata.normalize('NFD', r)
    # long vowels become L+letter, the rest of the diacritics are dropped
    chars, i = [], 0
    while i < len(r):
        ch = r[i]
        if i + 1 < len(r) and r[i + 1] == '̄' and ch in 'aiu':      # macron: a long vowel
            chars.append({'a': 'A', 'i': 'I', 'u': 'U'}[ch])
            i += 2
            continue
        if not unicodedata.combining(ch):
            chars.append(ch)
        i += 1
    base = ''.join(chars)
    slots = [k for k, ch in enumerate(base) if ch in 'AIUR']
    if len(slots) > 4:
        slots = slots[:4]
    forms = set()
    choices = {'A': ('a', 'aa'), 'I': ('i', 'ee'), 'U': ('u', 'oo'), 'R': ('r', 'd')}
    for combo in itertools.product(*[choices[base[k]] for k in slots]):
        s = list(base)
        for k, v in zip(slots, combo):
            s[k] = v
        w = ''.join(s).replace('A', 'a').replace('I', 'i').replace('U', 'u').replace('R', 'r')
        w = w.replace('chch', 'ch')                 # macchar is typed machar
        if w.endswith('aa'):
            continue                                 # a final long a is typed single (chutiya)
        forms.add(w)
    return {w for w in forms if re.fullmatch('[a-z]+', w)}


def real_names():
    """Names and places from the finder's own sources (never the benchmark's): a spelling that is
    one of them follows the rule of every ambiguous Wiktionary entry, active only when the
    project declares Hindi or Urdu."""
    try:
        import find_false_positives as ffp
        names = {}
        for source, words in ffp.corpora():
            for w in words:
                names.setdefault(w.strip().lower(), source)
        return names
    except OSError:
        print('finder sources missing (bench/data/raw/learning): names not checked')
        return {}


def english_words():
    for path in ('/usr/share/dict/words', '/usr/dict/words'):
        if os.path.exists(path):
            return {w.strip().lower() for w in open(path, encoding='utf-8', errors='ignore')}
    return set()


def main():
    scanned = {(x['word'], x['code']): x for x in scan(sys.argv[1] if len(sys.argv) > 1 else None)}
    wikt = json.load(open(os.path.join(ROOT, 'data', 'sources', 'wiktionary.json'), encoding='utf-8'))['entries']
    english = english_words()
    names = real_names()
    entries, seen, dropped = [], set(), {'polysemous': 0, 'mild': 0, 'short': 0, 'english': 0, 'skip': 0}
    # a category or severity decided by a person (data/recategorised.json: kalu, a dark-skinned person)
    recat = json.load(open(os.path.join(ROOT, 'data', 'recategorised.json'), encoding='utf-8'))['entries']
    for e in wikt:
        if e['id'] in recat:
            e.update({k: recat[e['id']][k] for k in ('category', 'severity')})
    for e in sorted(wikt, key=lambda e: (-e['severity'], e['id'])):
        if e['lang'] not in LANGS:
            continue
        s = scanned.get((e['term'], e['lang']))
        if not s or not s['rom']:
            continue
        if e.get('polysemous'):
            dropped['polysemous'] += 1
            continue
        if e['severity'] < 2:
            dropped['mild'] += 1
            continue
        spellings = set()
        for rom in s['rom']:
            forms = typed(rom)
            if forms & set(SKIP):          # an entry decided against: none of its spellings
                dropped['skip'] += 1
                continue
            spellings |= forms | set(EXTRA.get(rom, []))
        # inflected forms of nouns and adjectives only (a verb's conjugations are many short words,
        # several of them ordinary: chudi, a bangle), and of six letters or more (gande, "dirty")
        if spellings and not any(r.endswith('nā') for r in s['rom']):
            for rom in s.get('inflected', []):
                spellings |= {w for w in typed(rom) if len(w) >= 6}
        for w in sorted(spellings):
            if (w, e['lang']) in seen:       # Hindi and Urdu are one spoken language: a spelling
                continue                      # is kept once for each, so either locale wakes it
            if len(w) < 4:
                dropped['short'] += 1
                continue
            if w in english:
                dropped['english'] += 1
                continue
            seen.add((w, e['lang']))
            entries.append({'id': 'wikt.%s.latn.%s' % (e['lang'], w), 'term': w, 'lang': e['lang'],
                            'category': e['category'], 'severity': e['severity'], 'match': 'word',
                            'source': 'Wiktionary (%s, romanization)' % ('Hindi' if e['lang'] == 'hi' else 'Urdu'),
                            'held': True, 'latin_of': e['id']})
            if w in names:
                entries[-1].update(ambiguous='high', collides_with='real name (%s)' % names[w])
    json.dump({'source': 'Wiktionary, via Kaikki.org (wiktextract): Latin spellings derived from the '
                         'romanizations of the Hindi and Urdu entries by tools/build_romanized.py',
               'license': 'CC BY-SA 4.0',
               'entries': entries}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(entries), 'spellings written;', 'left out:', dropped)


if __name__ == '__main__':
    main()
