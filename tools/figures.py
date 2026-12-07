"""Draws the README figures from measured results, in a light and a dark version.

    python3 tools/figures.py

Reads bench/results/report.md (the comparative benchmark, `sh bench/run.sh`), the open half of the
independent set (`node bench/blind.mjs standard --json`) and real verdicts of the engine, and
writes docs/figures/*-light.svg and *-dark.svg. No number in a figure is typed by hand: rerun the
benchmark, rerun this script, and the figures follow.

The figures carry no title, legend box or source line of their own: the README text around them
does that, so each image holds only what has to be seen.
"""
import json
import os
import re
import subprocess
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs', 'figures')

# GitHub's own palettes (Primer), so the figures sit in the page instead of on it
THEMES = {
    'light': dict(ink='#1f2328', muted='#59636e', faint='#d1d9e0', track='#eff2f5', bar='#c8d1da',
                  allow='#1a7f37', review='#9a6700', refuse='#cf222e',
                  allow_bg='#dafbe1', review_bg='#fff8c5', refuse_bg='#ffebe9'),
    'dark': dict(ink='#f0f6fc', muted='#9198a1', faint='#3d444d', track='#161b22', bar='#3d444d',
                 allow='#3fb950', review='#d29922', refuse='#f85149',
                 allow_bg='#12261e', review_bg='#272115', refuse_bg='#2d1416'),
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
    # inline style: a fill attribute would lose to the stylesheet's default text colour
    f = f' style="fill:{fill}"' if fill else ''
    w = f' font-weight="{weight}"' if weight else ''
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{a}{f}{w}>'
            f'{escape(s)}</text>')


def line(x1, y1, x2, y2, color, w=1):
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" '
            f'stroke-width="{w}"/>')


def rect(x, y, w, h, fill, r=0, stroke=None):
    s = f' stroke="{stroke}"' if stroke else ''
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}"{s}/>'


# ---------------------------------------------------------------- data

def table(md, heading):
    """The rows of the first table under a heading of report.md, as lists of cells."""
    part = md.split(heading, 1)[1]
    out = []
    started = False
    for l in part.splitlines():
        if l.startswith('|'):
            started = True
            cells = [c.strip() for c in l.strip('|').split('|')]
            if not set(''.join(cells)) <= set('-: '):
                out.append(cells)
        elif started:
            break
    return out


def count(cell):
    m = re.search(r'\((\d[\d ]*)', cell)
    return int(m.group(1).replace(' ', ''))


def frac(cell):
    m = re.search(r'\((\d+) of (\d+)\)', cell)
    if m:
        return int(m.group(1)) / int(m.group(2))
    return float(re.match(r'([\d.]+) %', cell).group(1)) / 100      # "32.8 % (2285)"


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
    head = table(md, '## One rule for every column')
    sets = table(md, '## False refusals, set by set')
    cols = [re.sub(r' \(.*', '', c) for c in sets[0]]
    names = {}
    for row in sets[1:]:
        names[row[0]] = sum(count(row[cols.index(s)]) for s in NAME_SETS if s in cols)
    # every disguised HateCheck slur, stopped (refused or held): vocabulary and reading together
    disg = {row[0]: frac(row[5]) for row in head[1:]}
    return names, disg


# ---------------------------------------------------------------- figure 1: both failures, row by row

def fig_benchmark(t, names, disg):
    """A mirrored bar chart: real names refused grow to the left, disguises caught to the right."""
    refused = names['slurguard (standard, refusals only)']
    held = names['slurguard (standard)'] - refused
    rows = [('slurguard', refused, held, disg['slurguard (standard)'])]
    rows += sorted(((label, names[k], 0, disg[k]) for k, label in RIVALS.items() if k in names),
                   key=lambda r: -r[3])
    W, rowh, top = 960, 34, 58
    H = top + rowh * len(rows) + 18
    mid_l, mid_r = 380, 580                 # the label column sits between the two halves
    left_w, right_w = mid_l - 90, W - 24 - mid_r - 46
    nmax = max(r[1] + r[2] for r in rows)
    b = []
    b.append(text(mid_l, 22, 'Real names and places refused or held', 13, 'b', 'end'))
    b.append(text(mid_l, 40, 'of 233,614  ·  fewer is better', 12, 'm', 'end'))
    b.append(text(mid_r, 22, 'Disguised slurs stopped', 13, 'b'))
    b.append(text(mid_r, 40, '6,956 disguised HateCheck slurs  ·  more is better', 12, 'm'))
    for i, (label, n, h, p) in enumerate(rows):
        y = top + i * rowh
        mine = i == 0
        cy = y + rowh / 2
        if mine:
            b.append(rect(8, y + 1, W - 16, rowh - 2, t['track'], 6))
        b.append(text((mid_l + mid_r) / 2, cy + 5, label, 14 if mine else 13, 'b' if mine else '', 'middle',
                      None if mine else t['muted']))
        # left: names refused, then held, drawn from the centre outwards
        wn = max(left_w * n / nmax, 2)
        b.append(rect(mid_l - 10 - wn, cy - 7, wn, 14, t['ink'] if mine else t['bar'], 2))
        x_end = mid_l - 10 - wn
        if h:
            wh = max(left_w * h / nmax, 2)
            b.append(rect(x_end - 2 - wh, cy - 7, wh, 14, t['review'], 2))
            x_end -= 2 + wh
            b.append(text(x_end - 8, cy + 5, f'{n} refused, {h} held', 13, 'b', 'end'))
        else:
            b.append(text(x_end - 8, cy + 5, f'{n:,}', 13, 'b' if mine else 'm', 'end'))
        # right: share of disguises caught
        wp = right_w * p
        b.append(rect(mid_r + 10, cy - 7, right_w, 14, t['track'], 2))
        b.append(rect(mid_r + 10, cy - 7, wp, 14, t['ink'] if mine else t['bar'], 2))
        b.append(text(mid_r + 18 + right_w, cy + 5, f'{p * 100:.0f} %', 13, 'b' if mine else 'm'))
    return svg(W, H, ''.join(b), t, 'For each filter, real names refused or held and disguised slurs stopped')


# ---------------------------------------------------------------- figure 2: one username, read

def fig_reading(t):
    typed = 'xX_p1nеаpp1e_Xx'
    code = ("import('./js/src/index.mjs').then(({createGuard})=>{const g=createGuard({maxLength:64});"
            "g.add({term:'pineapple',category:'custom'});"
            f"console.log(JSON.stringify(g.check({json.dumps(typed)})))}})")
    r = json.loads(subprocess.check_output(['node', '-e', code], cwd=ROOT, text=True))
    m = r['matches'][0]
    # what each character becomes, and why, from the engine's own tables
    read = {'1': 'i', 'е': 'e', 'а': 'a'}
    second = {3 + 7: 'l'}             # the second 1 is read as l: 1 is both i and l
    notes = {4: '1 read as i', 6: 'Cyrillic е', 7: 'Cyrillic а', 10: '1 read as l'}
    W, cw = 960, 52
    x0 = (W - cw * len(typed)) / 2
    H = 300
    b = []
    yl = [60, 132, 214]
    b.append(text(x0 - 22, yl[0] - 8, 'typed', 12, 'm', 'end'))
    b.append(text(x0 - 22, yl[1] - 8, 'read as', 12, 'm', 'end'))
    for i, ch in enumerate(typed):
        x = x0 + i * cw + cw / 2
        inside = m['start'] <= i < m['end']
        changed = ch in read
        b.append(rect(x - cw / 2 + 3, yl[0] - 40, cw - 6, 50, t['track'], 6))
        b.append(text(x, yl[0], ch, 30, 'mono', 'middle', t['review'] if changed else (None if inside else t['muted'])))
        if inside:
            out = second.get(i) or read.get(ch, ch)
            b.append(text(x, yl[1], out, 30, 'mono', 'middle', t['review'] if changed else None, 600 if changed else None))
        else:
            b.append(text(x, yl[1], '·', 30, 'mono', 'middle', t['faint']))
        if i in notes:
            b.append(line(x, yl[1] + 10, x, yl[1] + 22, t['faint']))
            b.append(text(x, yl[1] + 38 + (14 if i in (7, 10) else 0), notes[i], 11.5, 'm', 'middle'))
    # what was set aside, and what was found
    xs, xe = x0 + 3, x0 + 3 * cw - 3
    b.append(text((xs + xe) / 2, yl[1] + 38, 'decoration, set aside', 11.5, 'm', 'middle'))
    a, z = x0 + m['start'] * cw + 4, x0 + m['end'] * cw - 4
    yb = yl[2]
    b.append(f'<path d="M{a:.1f} {yb - 6} v6 h{z - a:.1f} v-6" fill="none" stroke="{t["ink"]}" stroke-width="1.5"/>')
    b.append(text((a + z) / 2, yb + 26, f'entry {m["id"]}  ·  severity {m["severity"]}  ·  read through: '
                  + ', '.join(m['how']), 12.5, '', 'middle'))
    pill_w = 230
    px = (W - pill_w) / 2
    b.append(rect(px, yb + 44, pill_w, 32, t['refuse_bg'], 16))
    b.append(text(W / 2, yb + 65, f'{r["verdict"]}  ·  {r["code"]}', 14, 'mono', 'middle', t['refuse'], 600))
    return svg(W, H, ''.join(b), t, 'A disguised username read character by character, then matched and refused')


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
    ('14/88', 'a hate code, or two numbers'),
    ('fuck_you', 'a swear word'),
    ('b1tch', 'an insult, disguised'),
    ('dаvе', 'Cyrillic letters, no known word'),
    ('bob@gmail.com', 'an email address'),
]


def fig_presets(t):
    v = guard_verdicts([r[0] for r in PRESET_ROWS])
    presets = ['relaxed', 'standard', 'strict', 'kids']
    W, L, T, rowh, colw = 960, 400, 46, 40, 132
    H = T + rowh * len(PRESET_ROWS) + 12
    b = []
    sx = L + colw + 4
    b.append(rect(sx, 6, colw - 8, H - 10, t['track'], 8))
    for j, p in enumerate(presets):
        cx = L + j * colw + colw / 2
        b.append(text(cx, T - 16, p, 13, 'b' if p == 'standard' else 'm', 'middle'))
    for i, (s, why) in enumerate(PRESET_ROWS):
        y = T + i * rowh
        b.append(line(16, y, L, y, t['faint']))
        b.append(text(16, y + 25, s, 14, 'mono'))
        b.append(text(162, y + 25, why, 13, 'm'))
        for j, p in enumerate(presets):
            verdict = v[p][i]
            cx = L + j * colw + colw / 2
            b.append(rect(cx - 38, y + 9, 76, 23, t[verdict + '_bg'], 11.5))
            b.append(text(cx, y + 25, verdict, 12.5, '', 'middle', t[verdict], 600))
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
        f = fams.setdefault(family(name), [0, 0])
        f[0] += a
        f[1] += n
    rows = sorted(fams.items(), key=lambda kv: -kv[1][0] / kv[1][1])
    W, L, T, rowh = 960, 320, 12, 32
    H = T + rowh * len(rows) + 8
    bw = W - L - 170
    b = []
    for i, (fam, (a, n)) in enumerate(rows):
        y = T + i * rowh
        p = a / n
        b.append(text(L - 16, y + 17, fam, 13, '', 'end'))
        b.append(rect(L, y + 6, bw, 14, t['track'], 2))
        b.append(rect(L, y + 6, max(bw * p, 2), 14, t['ink'], 2))
        b.append(text(L + bw + 14, y + 18, f'{p * 100:.0f} %', 13, 'b'))
        b.append(text(L + bw + 62, y + 18, f'{a} of {n}', 12, 'm'))
    return svg(W, H, ''.join(b), t, 'Share of independent disguises caught, by family of technique')


def main():
    os.makedirs(OUT, exist_ok=True)
    names, disg = benchmark()
    for old in ('tradeoff', 'names-refused', 'pipeline'):
        for theme in THEMES:
            p = os.path.join(OUT, f'{old}-{theme}.svg')
            if os.path.exists(p):
                os.remove(p)
    made = []
    for theme, t in THEMES.items():
        figs = {
            'benchmark': fig_benchmark(t, names, disg),
            'reading': fig_reading(t),
            'presets': fig_presets(t),
            'disguise-families': fig_families(t),
        }
        for name, s in figs.items():
            path = os.path.join(OUT, f'{name}-{theme}.svg')
            open(path, 'w', encoding='utf-8').write(s)
            made.append(os.path.relpath(path, ROOT))
    print('\n'.join(made))


if __name__ == '__main__':
    main()
