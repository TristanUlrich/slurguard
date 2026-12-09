"""Extract what each listed word means, from the Wiktionary dump, for the review sheets.

    python3 tools/extract_glosses.py FILTERED.jsonl hi ur ...

FILTERED.jsonl is the Kaikki.org dump (bench/data/raw/kaikki/raw-wiktextract-data.jsonl.gz)
reduced to the languages wanted, for example:

    gzip -cd bench/data/raw/kaikki/raw-wiktextract-data.jsonl.gz \\
      | LC_ALL=C grep -E '"lang_code": "(hi|ur)"' > /tmp/hiur.jsonl

Writes review/glosses/<lang>.json: for every listed word of that language, its senses (part of
speech, the English gloss, the usage labels such as "offensive" or "vulgar") and its
romanization; and, apart, the words Wiktionary labels offensive that the list does not have, so
a reviewer can say whether they belong in it. Glosses are Wiktionary text (CC BY-SA 4.0), kept with their attribution.
"""
import json, os, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
LABELS = {'derogatory', 'offensive', 'vulgar', 'slur', 'ethnic', 'pejorative', 'slang', 'dated',
          'humorous', 'informal', 'colloquial', 'figuratively', 'euphemistic', 'archaic', 'rare',
          'obsolete', 'regional', 'endearing', 'Internet'}
OFFENSIVE = {'offensive', 'derogatory', 'slur', 'vulgar', 'ethnic'}


def listed_words(langs):
    words = {}
    for path in ('data/sources/wiktionary.json', 'data/sources/romanized.json'):
        with open(os.path.join(ROOT, path), encoding='utf-8') as f:
            for e in json.load(f)['entries']:
                if e['lang'] in langs:
                    term = e['latin_of'].split('.', 2)[2] if e.get('latin_of') else e['term']
                    words.setdefault(e['lang'], set()).add(term)
    return words


def main():
    dump, langs = sys.argv[1], sys.argv[2:]
    want = listed_words(set(langs))
    out = {lang: {} for lang in langs}
    unlisted = {lang: {} for lang in langs}
    with open(dump, encoding='utf-8') as f:
        for line in f:
            d = json.loads(line)
            lang = d.get('lang_code')
            if lang not in out:
                continue
            if d['word'] not in want.get(lang, ()):
                # labelled offensive by Wiktionary but not in our list: shown to reviewers apart
                if d.get('pos') in ('name', 'character', 'symbol', 'romanization'):
                    continue
                for s in d.get('senses', []):
                    tags = set(s.get('tags', []))
                    if tags & OFFENSIVE:
                        gloss = (s.get('glosses') or [''])[-1].strip()
                        item = {'pos': d.get('pos', ''), 'gloss': gloss, 'labels': sorted(tags & LABELS)}
                        lst = unlisted[lang].setdefault(d['word'], [])
                        if gloss and item not in lst:
                            lst.append(item)
                continue
            rom = [x['form'] for x in d.get('forms', []) if 'romanization' in x.get('tags', [])][:2]
            senses = out[lang].setdefault(d['word'], {'romanization': [], 'senses': []})
            for r in rom:
                if r not in senses['romanization']:
                    senses['romanization'].append(r)
            for s in d.get('senses', []):
                gloss = (s.get('glosses') or [''])[-1].strip()
                if not gloss:
                    continue
                labels = sorted(t for t in s.get('tags', []) if t in LABELS)
                item = {'pos': d.get('pos', ''), 'gloss': gloss, 'labels': labels}
                if item not in senses['senses']:
                    senses['senses'].append(item)
    os.makedirs(os.path.join(ROOT, 'review', 'glosses'), exist_ok=True)
    for lang, words in out.items():
        doc = {'source': 'Wiktionary, via Kaikki.org (wiktextract); glosses are Wiktionary text, CC BY-SA 4.0',
               'lang': lang, 'words': dict(sorted(words.items())),
               'unlisted': dict(sorted(unlisted[lang].items()))}
        with open(os.path.join(ROOT, 'review', 'glosses', f'{lang}.json'), 'w', encoding='utf-8') as f:
            json.dump(doc, f, ensure_ascii=False, indent=1)
        print(lang, len(words), 'of', len(want.get(lang, ())), 'listed words found,',
              len(unlisted[lang]), 'offensive words not listed')


main()
