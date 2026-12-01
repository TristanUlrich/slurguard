"""Export the open dataset (future separate repository) to dist/dataset/:

    python3 tools/export_dataset.py

  dist/dataset/entries/<language>.jsonl   one entry per line, one language per file
  dist/dataset/collisions.jsonl           words offensive in one language and ordinary in others
  dist/dataset/lookalikes.json            lookalike characters, leetspeak, spelled-out letters
  dist/dataset/slurbase.sqlite            everything, queryable with nothing to install (sqlite3)
  dist/dataset/stats.json                 the counts, for the datasheet and the README

The slurguard code is MIT; this dataset, partly derived from Wiktionary, will be published
under CC BY-SA 4.0 (see the datasheet). Hence two repositories.
"""
import json
import os
import sys
import sqlite3
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
OUT = os.path.join(ROOT, 'dist', 'dataset')
os.makedirs(os.path.join(OUT, 'entries'), exist_ok=True)

d = (sys.path.insert(0, os.path.join(ROOT, 'tools')) or __import__('built_data').load_all())
FIELDS = ['id', 'term', 'lang', 'category', 'severity', 'match', 'ambiguous', 'requires_locale',
          'ordinary_in', 'collides_with', 'exceptions', 'source']
HATE = set(d['categories']['hate'])


def clean(e):
    o = {k: e[k] for k in FIELDS if k in e and e[k] not in (None, [], '')}
    o['kind'] = 'hate' if e.get('category') in HATE else ('name-rule' if e.get('category') in
                                                            ('reserved', 'impersonation', 'personal-data') else 'optional')
    o['certainty'] = 'polysemous' if e.get('polysemous') else 'contextual' if e.get('requires_locale') else (
        'ambiguous' if e.get('ambiguous') else 'clear')
    return o


by_language = defaultdict(list)
for e in d['entries']:
    by_language[e.get('lang') or 'mul'].append(clean(e))
for f in os.listdir(os.path.join(OUT, 'entries')):
    os.remove(os.path.join(OUT, 'entries', f))
for lang, es in by_language.items():
    with open(os.path.join(OUT, 'entries', '%s.jsonl' % lang), 'w', encoding='utf-8') as f:
        for e in sorted(es, key=lambda e: e['id']):
            f.write(json.dumps(e, ensure_ascii=False) + '\n')

# Offensive false friends: offensive in one language, ordinary in others.
with open(os.path.join(OUT, 'collisions.jsonl'), 'w', encoding='utf-8') as f:
    n_coll = 0
    for e in d['entries']:
        if e.get('ordinary_in'):
            f.write(json.dumps({'term': e['term'], 'offensive_in': e.get('lang'), 'category': e.get('category'),
                                'severity': e.get('severity'), 'ordinary_in': e['ordinary_in']},
                               ensure_ascii=False) + '\n')
            n_coll += 1

json.dump({'confusables': d['confusables'], 'confusables_source': d['confusables_source'],
           'leet': d['leet'], 'spelled': d.get('spelled', {}), 'fold': d['fold']},
          open(os.path.join(OUT, 'lookalikes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

db_path = os.path.join(OUT, 'slurbase.sqlite')
if os.path.exists(db_path):
    os.remove(db_path)
db = sqlite3.connect(db_path)
db.execute('''CREATE TABLE entries (id TEXT PRIMARY KEY, term TEXT, lang TEXT, category TEXT, kind TEXT,
              severity INTEGER, certainty TEXT, match TEXT, ordinary_in TEXT, collides_with TEXT, source TEXT)''')
db.execute('CREATE TABLE exceptions (entry_id TEXT, word TEXT)')
db.execute('CREATE TABLE lookalikes (char TEXT PRIMARY KEY, letter TEXT)')
for lang, es in by_language.items():
    for e in es:
        db.execute('INSERT INTO entries VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                   (e['id'], e['term'], e.get('lang', ''), e.get('category'), e['kind'], e.get('severity'),
                    e['certainty'], e.get('match'), ','.join(e.get('ordinary_in', [])), e.get('collides_with'),
                    e.get('source')))
        for x in e.get('exceptions', []):
            db.execute('INSERT INTO exceptions VALUES (?,?)', (e['id'], x))
for k, v in d['confusables'].items():
    db.execute('INSERT OR IGNORE INTO lookalikes VALUES (?,?)', (k, v))
db.execute('CREATE INDEX i_term ON entries(term)')
db.execute('CREATE INDEX i_lang ON entries(lang)')
db.commit()
db.close()

stats = {
    'entries': len(d['entries']),
    'languages': len(by_language),
    'by_kind': Counter(clean(e)['kind'] for e in d['entries']),
    'by_category': Counter(e.get('category') for e in d['entries']),
    'by_certainty': Counter(clean(e)['certainty'] for e in d['entries']),
    'by_severity': Counter(str(e.get('severity')) for e in d['entries']),
    'cross_language_collisions': n_coll,
    'lookalikes': len(d['confusables']),
    'top_languages': Counter(e.get('lang') or 'mul' for e in d['entries']).most_common(30),
}
json.dump(stats, open(os.path.join(OUT, 'stats.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in stats.items() if k != 'top_languages'}, ensure_ascii=False))
