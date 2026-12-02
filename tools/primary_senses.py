"""Find the bulk entries whose offensive sense is the word's FIRST sense in Wiktionary.

    python3 tools/primary_senses.py      # writes data/primary-senses.json (about 20 minutes)

Why: a word its own language mostly uses innocently (apple, banana) is "polysemous" and off by
default. But some real slurs also have an ordinary sense listed after the offensive one. When the
offensive sense comes first, it is what a dictionary gives first: such an entry stays active.
Wiktionary lists senses in its own order (often the main sense first); this is a heuristic and
the benchmark says whether it helps.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
from build_wiktionary import open_entries, offensive_sense, is_reference, compact  # noqa: E402

primary = set()
for d in open_entries(only_marked=True):
    code, word = d.get('lang_code', ''), d.get('word', '')
    if not word or not code:
        continue
    senses = [s for s in d.get('senses') or [] if not is_reference(s)]
    if senses and offensive_sense(senses[0])[0]:
        primary.add('wikt.%s.%s' % (code, compact(word)))
# An English word that Webster's Second International (1934, public domain) lists as an ordinary
# word (banana, apple) stays off: Wiktionary sometimes gives the slur its own record, whose first
# sense is then the slur. The filter is applied here, so the saved list makes builds reproducible.
WEB2 = '/usr/share/dict/web2'
if os.path.exists(WEB2):
    webster = set(w.strip().lower() for w in open(WEB2, encoding='utf-8'))
    primary = {i for i in primary if not (i.startswith('wikt.en.') and i[len('wikt.en.'):] in webster)}
json.dump(sorted(primary), open(os.path.join(ROOT, 'data', 'primary-senses.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=0)
print(len(primary), 'entries whose first sense is the offensive one')
