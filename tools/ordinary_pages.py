"""Find the bulk entries whose ordinary sense lives on its own Wiktionary record, never counted.

    python3 tools/ordinary_pages.py      # writes data/ordinary-pages.json (about 10 minutes)

Why: build_wiktionary.py counts the ordinary senses of a record that carries an offensive sense.
When Wiktionary gives the ordinary word its own record (heap, the noun, beside heap, the slur),
those senses are never seen, and the entry stays awake once its language is declared: "a heap of
junk" was held. This lists the entries whose records, all together, give at least three ordinary
senses in use (not obsolete, archaic or rare) for each offensive one: the word is then mostly
innocent, and build_data.py makes it polysemous (rule 4). A slur whose offensive sense comes
first (data/primary-senses.json) is left alone, and so is a word with as few ordinary senses
as homo, mong or hillbilly (3 against 2).
"""
import gzip
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from build_wiktionary import SRC, offensive_sense, is_reference  # noqa: E402

RATIO = 3
DEAD_SENSE = {'obsolete', 'archaic', 'rare'}     # a sense nobody uses now does not make the word innocent (trollop)
primary = set(json.load(open(os.path.join(ROOT, 'data', 'primary-senses.json'), encoding='utf-8')))
entries = json.load(open(os.path.join(ROOT, 'data', 'sources', 'wiktionary.json'), encoding='utf-8'))['entries']
# entries with no ordinary sense counted: neither polysemous nor contextual for an ordinary sense
want = {(e['lang'], e['term']): e['id'] for e in entries
        if not e.get('polysemous') and not e.get('form_of') and e['id'] not in primary
        and 'ordinary sense' not in e.get('collides_with', '')}
words = {w for _, w in want}
counts = defaultdict(lambda: [0, 0, 0])     # ordinary senses, offensive senses, records without an offensive sense
with gzip.open(SRC, 'rt', encoding='utf-8') as f:
    for line in f:
        i = line.find('"word": ')
        if i < 0:
            continue
        try:
            w = json.loads(line[i + 8:line.find('", ', i) + 1])
        except ValueError:
            w = None
        if w is not None and w not in words:
            continue
        d = json.loads(line)
        k = (d.get('lang_code', ''), d.get('word', ''))
        if k not in want:
            continue
        o = s = 0
        for x in d.get('senses') or []:
            if offensive_sense(x)[0]:
                s += 1
            elif not is_reference(x) and not DEAD_SENSE & set(x.get('tags') or ()):
                o += 1
        c = counts[want[k]]
        c[0] += o
        c[1] += s
        c[2] += 1 if o and not s else 0
found = sorted(i for i, (o, s, plain) in counts.items() if plain and s and o >= RATIO * s)
with open(os.path.join(ROOT, 'data', 'ordinary-pages.json'), 'w', encoding='utf-8') as out:
    json.dump(found, out, ensure_ascii=False, indent=0)
    out.write('\n')
print(len(found), 'entries whose ordinary record outweighs the offensive one')
