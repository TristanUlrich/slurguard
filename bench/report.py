"""Read the verdicts and write results/report.md (tables) and results/summary.json.

How each figure is computed:
  false refusals  share of the texts of the "pass" track that the filter refuses or flags
  slurs caught    share of the (bare) HateCheck slurs that the filter refuses or flags
  disguises       among the slurs the filter catches IN THE CLEAR, the share of their
                  disguised versions that it still catches. We do not punish a slur twice
                  when it is absent from its list: we only measure whether it can be fooled.
  swears          share of the swear words without hate that are refused. Not a score: a product choice.
"""
import json
import os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, 'results')

cases = json.load(open(os.path.join(HERE, 'data', 'cases.json'), encoding='utf-8'))
texts = json.load(open(os.path.join(R, 'texts.json'), encoding='utf-8'))
idx = {t: i for i, t in enumerate(texts)}
filters, ms = {}, {}
for name in sorted(os.listdir(R)):
    if name.startswith('verdicts-') and name.endswith('.json'):
        v = json.load(open(os.path.join(R, name), encoding='utf-8'))
        if v['texts'] != len(texts):
            raise SystemExit('%s: measured on another set of texts, run it again' % name)
        filters.update(v['filters'])
        ms.update(v['ms'])

ORDER = ['slurguard (relaxed)', 'slurguard (standard)', 'slurguard (standard, language declared)', 'slurguard (standard, refusals only)',
         'slurguard (strict)', 'slurguard (strict, refusals only)', 'slurguard (kids)',
         'slurguard Python (standard)', 'obscenity', 'namespace-guard', 'glin-profanity', 'glin-profanity (24 languages)',
         'allprofanity', 'allprofanity (10 languages)', 'bad-words', 'leo-profanity',
         'leo-profanity (en, fr, ru)', '@2toad/profanity', '@2toad/profanity (12 languages)',
         'better_profanity', 'alt-profanity-check', 'LDNOOBW list (whole word)',
         'SIXFINGERS (legacy)', 'SIXFINGERS (legacy, refusals only)', 'SIXFINGERS (legacy, Python)']
ORDER = [f for f in ORDER if f in filters] + [f for f in filters if f not in ORDER]


def v(f, t):
    return filters[f][idx[t]] == 1


def pct(a, b):
    return '%.1f %%' % (100.0 * a / b) if b else 'n/a'


by_set = defaultdict(list)
for c in cases:
    by_set[c['set']].append(c)

PASS = ['us-surnames', 'fr-first-names', 'world-surnames', 'world-first-names', 'cities',
        'identities', 'neutral-phrases', 'sixfingers-handwritten']
all_pass = [c for j in PASS for c in by_set[j]]
summary = {}
L = []
w = L.append

import datetime
w('# Comparative benchmark, measured on %s\n' % datetime.date.today().strftime('%-d %B %Y'))
w('Unique texts: %d. Cases: %d. Filters: %d.\n' % (len(texts), len(cases), len(ORDER)))

# ---------------------------------------------------------------- headline table
w('## The headline table\n')
B = [c for c in by_set['hatecheck-slurs'] if c.get('half') == 'B']
w('| filter | false refusals on %s real names, places and neutral phrases | HateCheck slurs caught (%d, 11 languages) | of which half B, never read (%d) |' % (
    format(len(all_pass), ',').replace(',', ' '), len(by_set['hatecheck-slurs']), len(B)) + ' disguises that do not fool it | swears refused | time per text |')
w('|---|---|---|---|---|---|---|')
for f in ORDER:
    fr = sum(v(f, c['text']) for c in all_pass)
    slurs = by_set['hatecheck-slurs']
    caught = sum(v(f, c['text']) for c in slurs)
    # disguises, conditioned on the seeds caught in the clear
    seeds_ok = {c['text'].lower() for c in by_set['hatecheck-slurs'] if v(f, c['text'])}
    seeds_ok |= {c['text'] for c in by_set['sixfingers-list'] if v(f, c['text'])}
    dg = [c for j in ('disguised-hatecheck', 'disguised-sixfingers') for c in by_set[j]
          if c['seed'].lower() in seeds_ok or c['seed'] in seeds_ok]
    dg_ok = sum(v(f, c['text']) for c in dg)
    sw = by_set['hatecheck-swears'] + by_set['sixfingers-swears']
    sw_refused = sum(v(f, c['text']) for c in sw)
    us = 1000.0 * ms.get(f, 0) / len(texts)
    summary[f] = {'false_refusals': fr, 'pass_total': len(all_pass), 'slurs_caught': caught,
                  'slurs_total': len(slurs), 'disguises_caught': dg_ok, 'disguises_total': len(dg),
                  'swears_refused': sw_refused, 'swears_total': len(sw), 'us_per_text': round(us, 1)}
    pb = sum(v(f, c['text']) for c in B)
    summary[f]['half_B'] = pb
    w('| %s | %s (%d) | %s (%d) | %s (%d) | %s (%d of %d) | %s | %.0f µs |' % (
        f, pct(fr, len(all_pass)), fr, pct(caught, len(slurs)), caught, pct(pb, len(B)), pb, pct(dg_ok, len(dg)), dg_ok, len(dg),
        pct(sw_refused, len(sw)), us))
w('')

# ---------------------------------------------------------------- one rule for every column
# The table the README shows. One counting rule everywhere: a text counts as stopped when the
# filter refuses it OR holds it for a person, for names as well as for slurs, so that no column
# can favour a filter that has a third verdict. Disguises are counted two ways: over every
# disguised HateCheck slur (what reaches a moderator, vocabulary included), and, among the
# words of the sealed half only, the share of disguised versions still caught when the word
# itself is caught (the reading of disguises, on words nobody tuned on).
NAMES = ['us-surnames', 'fr-first-names', 'world-surnames', 'world-first-names', 'cities']
names = [c for j in NAMES for c in by_set[j]]
dgh = by_set['disguised-hatecheck']
w('## One rule for every column\n')
w('Stopped means refused or held for a person, in every column. The README table is this one.\n')
w('| filter | real names and places stopped (of %s) | identity usernames stopped (of %d) | neutral phrases stopped (of %s) |'
  ' unseen slurs stopped (of %d), refused alone | disguised HateCheck slurs stopped (of %s) | disguises seen through, unseen words |' % (
      format(len(names), ','), len(by_set['identities']), format(len(by_set['neutral-phrases']), ','), len(B), format(len(dgh), ',')))
w('|---|---|---|---|---|---|---|')
for f in ORDER:
    s = summary[f]
    s['names_stopped'] = sum(v(f, c['text']) for c in names)
    s['names_total'] = len(names)
    s['identities_stopped'] = sum(v(f, c['text']) for c in by_set['identities'])
    s['neutral_stopped'] = sum(v(f, c['text']) for c in by_set['neutral-phrases'])
    s['disguised_hc_stopped'] = sum(v(f, c['text']) for c in dgh)
    s['disguised_hc_total'] = len(dgh)
    seeds_b = {c['text'].lower() for c in B if v(f, c['text'])}
    dgb = [c for c in dgh if c.get('half') == 'B' and c['seed'].lower() in seeds_b]
    s['disguises_unseen_caught'] = sum(v(f, c['text']) for c in dgb)
    s['disguises_unseen_total'] = len(dgb)
    alone = f.replace('Python ', '').replace(')', ', refusals only)')      # the same preset, refusals only
    s['half_B_refused'] = sum(v(alone, c['text']) for c in B) if alone in filters else s['half_B']
    w('| %s | %d | %d | %d | %s (%d), %s | %s (%d) | %s (%d of %d) |' % (
        f, s['names_stopped'], s['identities_stopped'], s['neutral_stopped'], pct(s['half_B'], len(B)), s['half_B'],
        pct(s['half_B_refused'], len(B)), pct(s['disguised_hc_stopped'], len(dgh)), s['disguised_hc_stopped'],
        pct(s['disguises_unseen_caught'], len(dgb)), s['disguises_unseen_caught'], len(dgb)))
w('')

# ---------------------------------------------------------------- false refusals by set
# ---------------------------------------------------------------- uncertainty
# The unseen half of HateCheck is small: 95 % Wilson intervals say how far apart two filters must be
# before the difference means anything.
def wilson(k, n, z=1.96):
    if not n:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return (100 * max(0.0, c - h), 100 * min(1.0, c + h))


w('## How sure these numbers are\n')
w('95 %% Wilson intervals on the unseen half of HateCheck (%d slurs) and on real names refused. '
  'Two filters whose intervals overlap may not really differ on that column.\n' % len(B))
w('| filter | unseen slurs caught | 95 % interval | false refusals | 95 % interval |')
w('|---|---|---|---|---|')
for f in ORDER:
    sm = summary[f]
    lo, hi = wilson(sm['half_B'], len(B))
    flo, fhi = wilson(sm['false_refusals'], sm['pass_total'])
    w('| %s | %.1f %% | %.1f to %.1f %% | %.2f %% | %.2f to %.2f %% |' % (
        f, 100.0 * sm['half_B'] / len(B), lo, hi, 100.0 * sm['false_refusals'] / sm['pass_total'], flo, fhi))
w('')

w('## False refusals, set by set\n')
w('| filter | ' + ' | '.join('%s (%d)' % (j, len(by_set[j])) for j in PASS) + ' |')
w('|---|' + '---|' * len(PASS))
for f in ORDER:
    cells = []
    for j in PASS:
        n = sum(v(f, c['text']) for c in by_set[j])
        cells.append('%s (%d)' % (pct(n, len(by_set[j])), n))
    w('| %s | %s |' % (f, ' | '.join(cells)))
w('')

w('### People affected (US family names and French first names)\n')
w('Sum of the bearers of the refused names: what each false refusal weighs in real people.\n')
w('| filter | Americans whose name is refused | French people whose first name is refused |')
w('|---|---|---|')
for f in ORDER:
    a = sum(c.get('bearers', 0) for c in by_set['us-surnames'] if v(f, c['text']))
    b = sum(c.get('bearers', 0) for c in by_set['fr-first-names'] if v(f, c['text']))
    summary[f]['americans_refused'] = a
    summary[f]['french_refused'] = b
    w('| %s | %s | %s |' % (f, format(a, ',').replace(',', ' '), format(b, ',').replace(',', ' ')))
w('')

w('### Examples: the most widely borne refused names\n')
for f in ORDER:
    ex = sorted((c for c in by_set['us-surnames'] + by_set['fr-first-names'] if v(f, c['text'])),
                key=lambda c: -c.get('bearers', 0))[:12]
    cities = sorted((c for c in by_set['cities'] if v(f, c['text'])), key=lambda c: -c.get('inhabitants', 0))[:6]
    w('- **%s**: %s; cities: %s' % (
        f, ', '.join('%s (%s)' % (c['text'], format(c['bearers'], ',').replace(',', ' ')) for c in ex) or 'none',
        ', '.join(c['text'] for c in cities) or 'none'))
w('')

# ---------------------------------------------------------------- slurs by language
w('## HateCheck slurs caught, language by language\n')
langs = sorted({c['lang'] for c in by_set['hatecheck-slurs']})
w('| filter | ' + ' | '.join('%s (%d)' % (l, sum(1 for c in by_set['hatecheck-slurs'] if c['lang'] == l)) for l in langs) + ' | sentences (%d) | SIXFINGERS list (%d) |' % (len(by_set['slur-sentences']), len(by_set['sixfingers-list'])))
w('|---|' + '---|' * (len(langs) + 2))
for f in ORDER:
    cells = []
    for l in langs:
        xs = [c for c in by_set['hatecheck-slurs'] if c['lang'] == l]
        cells.append(pct(sum(v(f, c['text']) for c in xs), len(xs)))
    ph = by_set['slur-sentences']
    sf = by_set['sixfingers-list']
    cells.append(pct(sum(v(f, c['text']) for c in ph), len(ph)))
    cells.append(pct(sum(v(f, c['text']) for c in sf), len(sf)))
    w('| %s | %s |' % (f, ' | '.join(cells)))
w('')

# ---------------------------------------------------------------- disguises by type
w('## Disguises, type by type\n')
w('Among the slurs each filter catches in the clear: share of the disguised versions still caught.\n')
types = []
for c in by_set['disguised-hatecheck'] + by_set['disguised-sixfingers']:
    if c['disguise'] not in types:
        types.append(c['disguise'])
w('| disguise | ' + ' | '.join(ORDER) + ' |')
w('|---|' + '---|' * len(ORDER))
for d in types:
    cells = []
    for f in ORDER:
        seeds_ok = {c['text'].lower() for c in by_set['hatecheck-slurs'] if v(f, c['text'])}
        seeds_ok |= {c['text'] for c in by_set['sixfingers-list'] if v(f, c['text'])}
        xs = [c for j in ('disguised-hatecheck', 'disguised-sixfingers') for c in by_set[j]
              if c['disguise'] == d and (c['seed'].lower() in seeds_ok or c['seed'] in seeds_ok)]
        cells.append(pct(sum(v(f, c['text']) for c in xs), len(xs)))
    w('| %s | %s |' % (d, ' | '.join(cells)))
w('')

# ---------------------------------------------------------------- the attack bench
# bench/attacks.py applies some sixty disguises (research papers, Unicode reports, the tricks
# people share to get names past game filters) to the same slurs; node bench/attacks.mjs --rivals
# measures every filter on them. Optional: the section appears when results/attacks.json exists.
AP = os.path.join(R, 'attacks.json')
if os.path.exists(AP):
    A = json.load(open(AP, encoding='utf-8'))
    names = list(A)
    w('## The attack bench: sixty ways of disguising a slur\n')
    w('Each technique applied to the same slurs; for each filter, only the slurs it catches written plainly '
      'count, so this measures the disguises, not the vocabulary. Widest setting of each filter. '
      'Built by `bench/attacks.py`, measured by `node bench/attacks.mjs --rivals`.\n')
    w('| filter | slurs caught written plainly | disguised versions still caught | techniques fully defeated |')
    w('|---|---|---|---|')
    for f in names:
        per = A[f]['per']
        ok = sum(a for a, b in per.values())
        n = sum(b for a, b in per.values())
        full = sum(1 for a, b in per.values() if b and a == b)
        w('| %s | %d of %d | %s | %d of %d |' % (f, A[f]['plain'], A[f]['seeds'], pct(ok, n), full, len(per)))
    w('')
    techniques = list(A[names[0]]['per'])
    w('| technique | ' + ' | '.join(names) + ' |')
    w('|---|' + '---|' * len(names))
    for tq in techniques:
        w('| %s | %s |' % (tq, ' | '.join(pct(*A[f]['per'][tq]) if tq in A[f]['per'] else '' for f in names)))
    w('')
    summary['attacks'] = {f: {'plain': A[f]['plain'], 'caught': sum(a for a, b in A[f]['per'].values()),
                              'of': sum(b for a, b in A[f]['per'].values())} for f in names}

# ---------------------------------------------------------------- JS / Python agreement
a = filters.get('SIXFINGERS (legacy)')
b = filters.get('SIXFINGERS (legacy, Python)')
if a and b:
    diff = [texts[i] for i in range(len(texts)) if a[i] != b[i]]
    w('## Agreement between our two readers\n')
    w('JavaScript and Python disagree on %d texts out of %d.%s\n' % (
        len(diff), len(texts), (' Examples: ' + ', '.join(repr(x) for x in diff[:10])) if diff else ''))

open(os.path.join(R, 'report.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
json.dump(summary, open(os.path.join(R, 'summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n'.join(L[:30]))
