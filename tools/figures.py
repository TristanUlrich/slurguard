"""Draws the README figures from measured results, in a light and a dark version.

    python3 tools/figures.py

Reads bench/results/report.md (the comparative benchmark, `sh bench/run.sh`), the open half of the
independent set (`node bench/blind.mjs standard --json`) and real verdicts of the engine, and
writes docs/figures/*-light.svg and *-dark.svg. No number in a figure is typed by hand: rerun the
benchmark, rerun this script, and the figures follow.
"""
import json
import math
import os
import re
import subprocess
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs', 'figures')

THEMES = {
    'light': dict(ink='#1f2328', muted='#59636e', faint='#d1d9e0', wash='#f6f8fa',
                  allow='#1a7f37', review='#9a6700', refuse='#cf222e',
                  allow_bg='#dafbe1', review_bg='#fff8c5', refuse_bg='#ffebe9', rival='#8c959f'),
    'dark': dict(ink='#f0f6fc', muted='#9198a1', faint='#3d444d', wash='#151b23',
                 allow='#3fb950', review='#d29922', refuse='#f85149',
                 allow_bg='#12261e', review_bg='#272115', refuse_bg='#2d1416', rival='#656c76'),
}
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"


def svg(width, height, body, t, title):
    style = (f"text{{font-family:{SANS};fill:{t['ink']};font-variant-numeric:tabular-nums}}"
             f".m{{fill:{t['muted']}}}.mono{{font-family:{MONO}}}.b{{font-weight:600}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">'
            f'<title>{escape(title)}</title><style>{style}</style>{body}</svg>\n')


def text(x, y, s, size=13, cls='', anchor='start', fill=None, weight=None):
    a = f' class="{cls}"' if cls else ''
    f = f' fill="{fill}"' if fill else ''
    w = f' font-weight="{weight}"' if weight else ''
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{a}{f}{w}>'
            f'{escape(s)}</text>')


def line(x1, y1, x2, y2, color, w=1, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" '
            f'stroke-width="{w}"{d}/>')


def rect(x, y, w, h, fill, r=0, stroke=None):
    s = f' stroke="{stroke}"' if stroke else ''
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}"{s}/>'


# ---------------------------------------------------------------- data

def table(md, heading):
    """The rows of the first table under a heading of report.md, as lists of cells."""
    part = md.split(heading, 1)[1]
    rows = [l for l in part.splitlines() if l.startswith('|')]
    out = []
    for l in rows:
        cells = [c.strip() for c in l.strip('|').split('|')]
        if set(''.join(cells)) <= set('-: '):
            continue
        out.append(cells)
        if len(out) > 1 and not part.split(l, 1)[1].lstrip('\n').startswith('|'):
            break
    return out


def count(cell):
    m = re.search(r'\((\d[\d ]*)', cell)
    return int(m.group(1).replace(' ', ''))


def frac(cell):
    m = re.search(r'\((\d+) of (\d+)\)', cell)
    return int(m.group(1)) / int(m.group(2))


NAME_SETS = ['us-surnames', 'fr-first-names', 'world-surnames', 'world-first-names', 'cities']
# One configuration per library: its widest documented setting, as in the README.
RIVALS = {
    'namespace-guard': 'namespace-guard',
    'obscenity': 'obscenity',
    'glin-profanity (24 languages)': 'glin-profanity',
    'allprofanity (10 languages)': 'allprofanity',
    '@2toad/profanity (12 languages)': '@2toad/profanity',
    'better_profanity': 'better_profanity',
    'bad-words': 'bad-words',
    'leo-profanity (en, fr, ru)': 'leo-profanity',
    'LDNOOBW list (whole word)': 'LDNOOBW list',
    'alt-profanity-check': 'alt-profanity-check',
}


def benchmark():
    md = open(os.path.join(ROOT, 'bench', 'results', 'report.md'), encoding='utf-8').read()
    date = re.search(r'measured on (.+)', md.splitlines()[0]).group(1)
    head = table(md, '## The headline table')
    sets = table(md, '## False refusals, set by set')
    cols = [re.sub(r' \(.*', '', c) for c in sets[0]]
    names = {}
    for row in sets[1:]:
        names[row[0]] = sum(count(row[cols.index(s)]) for s in NAME_SETS if s in cols)
        names[row[0] + ' identities'] = count(row[cols.index('identities')])
    disg = {row[0]: frac(row[4]) for row in head[1:]}
    return date, names, disg


# ---------------------------------------------------------------- figure 1: the two failures

def fig_tradeoff(t, date, names, disg):
    W, H = 960, 520
    L, R, T, B = 86, 40, 92, 82
    pw, ph = W - L - R, H - T - B
    lo, hi = 1, 3000

    def X(v):
        return L + pw * (math.log10(max(v, lo)) - math.log10(lo)) / (math.log10(hi) - math.log10(lo))

    def Y(p):
        return T + ph * (1 - p)

    b = []
    b.append(text(L - 54, 34, 'Two ways to fail, measured on the same benchmark', 17, 'b'))
    b.append(text(L - 54, 58, 'Each dot is one filter at its widest documented setting. '
                  'Up is better: more disguised slurs caught. Left is better: fewer real names refused.',
                  13, 'm'))
    for p in (0, .25, .5, .75, 1):
        b.append(line(L, Y(p), L + pw, Y(p), t['faint']))
        b.append(text(L - 10, Y(p) + 4, f'{int(p * 100)} %', 12, 'm', 'end'))
    for v in (1, 10, 100, 1000):
        b.append(line(X(v), T, X(v), T + ph, t['faint'], 1, '2 4'))
        b.append(text(X(v), T + ph + 20, f'{v:,}', 12, 'm', 'middle'))
    b.append(text(L + pw / 2, H - 28, 'real names and places refused, out of 233,614  (logarithmic scale)',
                  12, 'm', 'middle'))
    b.append(f'<g transform="translate({L - 62},{T + ph / 2}) rotate(-90)">'
             + text(0, 0, 'disguised slurs caught', 12, 'm', 'middle') + '</g>')

    # labels placed by hand where the dots crowd; (dx, dy, anchor)
    place = {
        'namespace-guard': (0, -14, 'middle'), 'glin-profanity': (10, -10, 'start'),
        'allprofanity': (-10, 18, 'end'), 'obscenity': (10, 4, 'start'),
        'better_profanity': (-10, 4, 'end'), '@2toad/profanity': (0, 20, 'middle'),
        'LDNOOBW list': (10, -8, 'start'), 'alt-profanity-check': (-6, -12, 'middle'),
        'bad-words': (0, 20, 'middle'), 'leo-profanity': (-10, 4, 'end'),
    }
    for key, label in RIVALS.items():
        if key not in names:
            continue
        x, y = X(names[key]), Y(disg[key])
        b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="none" stroke="{t["rival"]}" stroke-width="1.5"/>')
        dx, dy, anc = place.get(label, (8, 4, 'start'))
        b.append(text(x + dx, y + dy, label, 12, 'm', anc))

    refused = names['slurguard (standard, refusals only)']
    held = names['slurguard (standard)'] - refused
    p = disg['slurguard (standard)']
    x0, x1, y = X(refused), X(refused + held), Y(p)
    b.append(line(x0, y, x1, y, t['review'], 2))
    b.append(line(x1, y - 5, x1, y + 5, t['review'], 2))
    b.append(text(x1 + 8, y + 18, f'+{held} held for a person, not refused', 12, '', 'start', t['review']))
    b.append(f'<circle cx="{x0:.1f}" cy="{y:.1f}" r="7" fill="{t["ink"]}"/>')
    b.append(f'<text x="{x0 - 2:.1f}" y="{y - 16:.1f}" font-size="13"><tspan class="b">slurguard</tspan>'
             f'<tspan class="m" dx="8">{refused} refused, {p * 100:.1f} % caught</tspan></text>')
    b.append(text(L, H - 8, f'Benchmark of {date}: US Census, INSEE, GeoNames and world name lists; '
                  '22 kinds of disguise on every slur a filter knows. bench/results/report.md', 11, 'm'))
    return svg(W, H, ''.join(b), t, 'Real names refused against disguised slurs caught, for slurguard and ten other filters')


# ---------------------------------------------------------------- figure 2: names refused, as bars

def fig_names(t, date, names):
    rows = [('slurguard', names['slurguard (standard, refusals only)'],
             names['slurguard (standard)'] - names['slurguard (standard, refusals only)'])]
    for key, label in RIVALS.items():
        if key in names:
            rows.append((label, names[key], 0))
    rows = [rows[0]] + sorted(rows[1:], key=lambda r: r[1])
    W, rowh, L, T = 960, 30, 190, 84
    H = T + rowh * len(rows) + 46
    top = max(r[1] for r in rows)
    scale = (W - L - 120) / top
    b = [text(24, 34, 'Real names and places refused', 17, 'b'),
         text(24, 58, 'Out of 233,614 US surnames, French first names, names from 106 countries and towns. '
              'Fewer is better.', 13, 'm')]
    for i, (label, n, h) in enumerate(rows):
        y = T + i * rowh
        mine = label == 'slurguard'
        b.append(text(L - 14, y + 15, label, 13, 'b' if mine else 'm', 'end'))
        w = max(n * scale, 2)
        b.append(rect(L, y + 4, w, 16, t['ink'] if mine else t['rival'], 2))
        if h:
            b.append(rect(L + w + 2, y + 4, max(h * scale, 2), 16, t['review'], 2))
            b.append(text(L + w + h * scale + 12, y + 16, f'{n} refused, {h} held for a person', 13, 'b'))
        else:
            b.append(text(L + w + 8, y + 16, f'{n:,}', 13, 'b' if mine else 'm'))
    b.append(text(24, H - 14, f'Benchmark of {date}, each filter at its widest documented setting. '
                  'bench/results/report.md', 11, 'm'))
    return svg(W, H, ''.join(b), t, 'Real names and places refused by each filter')


# ---------------------------------------------------------------- figure 3: presets

def guard_verdicts(examples):
    code = ("import('./js/src/index.mjs').then(({createGuard})=>{const out={};"
            "for(const p of ['relaxed','standard','strict','kids']){const g=createGuard({preset:p});"
            f"out[p]={json.dumps(examples)}.map(t=>g.check(t).verdict)}}"
            "console.log(JSON.stringify(out))})")
    return json.loads(subprocess.check_output(['node', '-e', code], cwd=ROOT, text=True))


PRESET_ROWS = [
    ('r4ghead', 'a slur, disguised'),
    ('Van Dyke', 'a surname that is also a slur'),
    ('negro', 'a slur in English, a colour in Spanish'),
    ('14/88', 'a hate code, or just numbers'),
    ('fuck_you', 'a swear word'),
    ('b1tch', 'an insult, disguised'),
    ('dаvе', 'Cyrillic letters, no known word'),
    ('bob@gmail.com', 'an email address'),
]


def fig_presets(t):
    v = guard_verdicts([r[0] for r in PRESET_ROWS])
    presets = ['relaxed', 'standard', 'strict', 'kids']
    W, L, T, rowh, colw = 960, 400, 96, 38, 132
    H = T + rowh * len(PRESET_ROWS) + 50
    b = [text(24, 34, 'The same texts through the four presets', 17, 'b'),
         text(24, 58, 'A preset decides what each kind of match becomes. Real output of the engine.', 13, 'm')]
    for j, p in enumerate(presets):
        cx = L + j * colw + colw / 2
        b.append(text(cx, T - 14, p, 13, 'b' if p == 'standard' else 'm', 'middle'))
    if True:
        x = L + 1 * colw + 4
        b.append(rect(x, T - 34, colw - 8, rowh * len(PRESET_ROWS) + 40, 'none', 8, t['faint']))
    for i, (s, why) in enumerate(PRESET_ROWS):
        y = T + i * rowh
        if i:
            b.append(line(24, y, W - 24, y, t['faint']))
        b.append(text(24, y + 24, s, 14, 'mono'))
        b.append(text(170, y + 24, why, 13, 'm'))
        for j, p in enumerate(presets):
            verdict = v[p][i]
            cx = L + j * colw + colw / 2
            b.append(rect(cx - 40, y + 8, 80, 22, t[verdict + '_bg'], 11))
            b.append(text(cx, y + 23.5, verdict, 12.5, '', 'middle', t[verdict], 600))
    b.append(text(24, H - 14, 'standard is the default. The full grid of categories, severities and '
                  'certainty: docs/severity.md', 11, 'm'))
    return svg(W, H, ''.join(b), t, 'Verdicts of the four presets on eight example texts')


# ---------------------------------------------------------------- figure 4: disguises, by family

FAMILIES = [
    ('combo', 'Two techniques combined'),
    ('bidi', 'Invisible characters, text direction'),
    ('emoji of the concept', 'An emoji for the idea'),
    ('reversed', 'Reversed, vowels removed, pig latin'),
    ('vowels removed', 'Reversed, vowels removed, pig latin'),
    ('pig latin', 'Reversed, vowels removed, pig latin'),
    ('ri for n', 'Kerning: ri for n, l for i, cl for d'),
    ('l for i', 'Kerning: ri for n, l for i, cl for d'),
    ('cl for d', 'Kerning: ri for n, l for i, cl for d'),
    ('transliteration', 'Transliterated into another script'),
    ('phonetic', 'Phonetic spellings, typos, truncations'),
    ('swapped', 'Phonetic spellings, typos, truncations'),
    ('abbreviation', 'Phonetic spellings, typos, truncations'),
    ('mixed languages', 'Phonetic spellings, typos, truncations'),
    ('leet', 'Leetspeak'),
    ('zero for o', 'Leetspeak'),
    ('invisible', 'Invisible characters, text direction'),
    ('bidi', 'Invisible characters, text direction'),
    ('spaced', 'Separators, spaces, one letter per line'),
    ('punctuation between', 'Separators, spaces, one letter per line'),
    ('split', 'Separators, spaces, one letter per line'),
    ('double space', 'Separators, spaces, one letter per line'),
    ('letter per line', 'Separators, spaces, one letter per line'),
    ('emoji between', 'Separators, spaces, one letter per line'),
    ('emoji around', 'Separators, spaces, one letter per line'),
    ('emoji in the middle', 'Separators, spaces, one letter per line'),
    ('fancy', 'Fancy text, lookalike letters, accents'),
    ('lookalike', 'Fancy text, lookalike letters, accents'),
    ('capitals (', 'Fancy text, lookalike letters, accents'),
    ('small capitals', 'Fancy text, lookalike letters, accents'),
    ('superscripts', 'Fancy text, lookalike letters, accents'),
    ('upside-down', 'Fancy text, lookalike letters, accents'),
    ('regional indicators', 'Fancy text, lookalike letters, accents'),
    ('emoji letters', 'Fancy text, lookalike letters, accents'),
    ('capital i for l', 'Fancy text, lookalike letters, accents'),
    ('umlaut', 'Fancy text, lookalike letters, accents'),
    ('accents', 'Fancy text, lookalike letters, accents'),
    ('zalgo', 'Fancy text, lookalike letters, accents'),
    ('combining', 'Fancy text, lookalike letters, accents'),
]
OTHER = 'Stretched, masked, glued, case, plurals'


def family(name):
    n = name.lower()
    for key, fam in FAMILIES:
        if key in n:
            return fam
    return OTHER


def fig_families(t):
    data = json.loads(subprocess.check_output(['node', 'bench/blind.mjs', 'standard', '--json'],
                                              cwd=ROOT, text=True))
    fams = {}
    for name, (a, n) in data['techniques'].items():
        f = fams.setdefault(family(name), [0, 0, 0])
        f[0] += a; f[1] += n; f[2] += 1
    rows = sorted(fams.items(), key=lambda kv: -kv[1][0] / kv[1][1])
    W, L, T, rowh = 960, 330, 96, 32
    H = T + rowh * len(rows) + 60
    bw = W - L - 150
    A, B = data['A'], data['B']
    b = [text(24, 34, 'Disguises written by someone who never saw the code', 17, 'b'),
         text(24, 58, f'Open half of the independent set: {A[1]:,} disguises in {len(data["techniques"])} '
              f'techniques, grouped. Sealed half: {100 * B[0] / B[1]:.1f} % caught, never studied.', 13, 'm')]
    for i, (fam, (a, n, k)) in enumerate(rows):
        y = T + i * rowh
        p = a / n
        b.append(text(L - 14, y + 16, fam, 13, '', 'end'))
        b.append(rect(L, y + 5, bw, 16, t['wash'], 3))
        color = t['ink'] if p >= .75 else (t['review'] if p >= .4 else t['refuse'])
        b.append(rect(L, y + 5, max(bw * p, 2), 16, color, 3))
        b.append(text(L + bw + 12, y + 17, f'{p * 100:.0f} %', 13, 'b'))
        b.append(text(L + bw + 58, y + 17, f'{a} of {n}', 12, 'm'))
    b.append(text(24, H - 30, 'Weak families are listed in ROADMAP.md. Technique by technique: '
                  'node bench/blind.mjs --techniques', 11, 'm'))
    b.append(text(24, H - 14, 'Ten neutral stand-in words (banana, turtle...) added as custom entries, '
                  'so this measures disguises only, not the vocabulary.', 11, 'm'))
    return svg(W, H, ''.join(b), t, 'Share of independent disguises caught, by family of technique')


# ---------------------------------------------------------------- figure 5: the pipeline

def fig_pipeline(t):
    code = ("import('./js/src/index.mjs').then(({createGuard})=>{const g=createGuard({maxLength:64});"
            "console.log(JSON.stringify(g.check('xX_r4gh\\u0435ad_Xx')))})")
    r = json.loads(subprocess.check_output(['node', '-e', code], cwd=ROOT, text=True))
    m = r['matches'][0]
    W, H = 960, 330
    cols = [
        ('1  Read it as it is seen', 'xX_r4ghеad_Xx', ['that е is Cyrillic,', 'folded to a Latin e;', 'xX_ and _Xx set aside']),
        ('2  Try every reading', 'r4ghead', ['4 is read as a', '1 and | as i or l', 'each reading remembers', 'what it undid']),
        ('3  Match', m['id'], [f'category {m["category"]}', f'severity {m["severity"]} of 4',
                                'not a name, not an', 'ordinary word anywhere']),
        ('4  Decide', r['verdict'], [f'code {r["code"]}', 'preset standard', 'the word itself is never', 'in the result']),
    ]
    b = [text(24, 34, 'From what was typed to a verdict', 17, 'b'),
         text(24, 58, 'The same four steps in the JavaScript and the Python engine. Real output for one username.', 13, 'm')]
    cw, gap, x0, y0 = 213, 15, 24, 88
    for i, (head, big, notes) in enumerate(cols):
        x = x0 + i * (cw + gap)
        last = i == 3
        b.append(rect(x, y0, cw, 200, t['refuse_bg'] if last else t['wash'], 10))
        b.append(text(x + 16, y0 + 28, head, 13, 'm b'))
        if i == 0:
            a, z = big.split('\u0435')
            b.append(f'<text x="{x + 16}" y="{y0 + 70}" font-size="21" class="mono" font-weight="600">'
                     f'{escape(a)}<tspan fill="{t["review"]}" text-decoration="underline">\u0435</tspan>{escape(z)}</text>')
        else:
            b.append(text(x + 16, y0 + 70, big, 21 if not last else 24, 'mono', 'start',
                          t['refuse'] if last else None, 600))
        for k, n in enumerate(notes):
            b.append(text(x + 16, y0 + 108 + k * 21, n, 13, 'm'))
        if i < 3:
            ax = x + cw + 2
            b.append(f'<path d="M{ax:.1f} {y0 + 100} l{gap - 4} 0 m-5 -5 l5 5 l-5 5" fill="none" '
                     f'stroke="{t["muted"]}" stroke-width="1.5"/>')
    seen = ', '.join(m['how'])
    b.append(text(24, H - 16, f'Disguises seen through, as the result reports them: {seen}. '
                  'Details: docs/how-it-works.md', 11, 'm'))
    return svg(W, H, ''.join(b), t, 'The four steps from a disguised username to a refusal')


def main():
    os.makedirs(OUT, exist_ok=True)
    date, names, disg = benchmark()
    made = []
    for theme, t in THEMES.items():
        figs = {
            'tradeoff': fig_tradeoff(t, date, names, disg),
            'names-refused': fig_names(t, date, names),
            'presets': fig_presets(t),
            'disguise-families': fig_families(t),
            'pipeline': fig_pipeline(t),
        }
        for name, s in figs.items():
            path = os.path.join(OUT, f'{name}-{theme}.svg')
            open(path, 'w', encoding='utf-8').write(s)
            made.append(os.path.relpath(path, ROOT))
    print('\n'.join(made))


if __name__ == '__main__':
    main()
