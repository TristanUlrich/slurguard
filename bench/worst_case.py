"""Worst-case timing on adversarial input, Python side (bench/worst_case.mjs is the JavaScript side).

360 texts, fixed seed: 12 families built from the most expensive characters (separators,
multi-symbol letters, lookalikes, ambiguous symbols, invisible characters, letters drawn above,
right-to-left overrides, masks, upside-down letters, disguised entries), 15 texts per family, at
64 and at 4,096 characters. Each text is timed three times; its best time counts. The report gives,
per length, the slowest text and the median, and the median time of an ordinary name (the first
2,000 surnames of bench/data/cases.json, or a short built-in list without it). With --climb, three
hill climbs of that many seconds each start from the slowest 64-character text and look for a
slower one against this engine.

    python3 bench/worst_case.py                    # time the Python engine
    python3 bench/worst_case.py --climb 120        # and hill-climb
    python3 bench/worst_case.py --texts out.json   # also write the texts for worst_case.mjs
"""
import json
import os
import random
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'python'))
import slurguard  # noqa: E402

T = slurguard._BASE
r = random.Random(20261206)
TERMS = [e['term'] for e in T.data['entries'] if ' ' not in e['term'] and 4 <= len(e['term']) <= 12][:4000]
LOOK = sorted(T.conf)
LEET = sorted(T.leet)
SEQ = sorted(T.data.get('sequences') or {})
ABOVE = sorted(T.combining)
SEP = list('.-_ /\\|~+')
AMBIG = ['1', '|', 'I', '\u0399', '\u00a3', '!']
INVIS = ['\u200b', '\u200c', '\u200d', '\u2060', '\u00ad', '\ufe0f']
FLIP = sorted(T.flipped)
RTL = ['\u202e', '\u202c', '\u2066', '\u2069']


def leetify(w):
    rev = {}
    for k, v in T.leet.items():
        for c in v:
            rev.setdefault(c, []).append(k)
    return ''.join(r.choice(rev[c]) if c in rev and r.random() < .6 else c for c in w)


def family(kind, n):
    out = []
    while len(out) < n:
        if kind == 0:      # letters cut by separators
            w = r.choice(TERMS)
            out += [c + r.choice(SEP) for c in leetify(w)]
        elif kind == 1:    # letters drawn with several symbols
            out.append(r.choice(SEQ))
        elif kind == 2:    # lookalikes from other scripts
            out.append(r.choice(LOOK))
        elif kind == 3:    # ambiguous symbols (each one doubles the readings)
            out.append(r.choice(AMBIG + LEET))
        elif kind == 4:    # invisible characters between letters of an entry
            for c in r.choice(TERMS):
                out += [c, r.choice(INVIS)]
        elif kind == 5:    # small letters drawn above
            out += [r.choice('abcdefghijklmnopqrstuvwxyz'), r.choice(ABOVE)]
        elif kind == 6:    # right-to-left overrides around reversed entries
            out += [r.choice(RTL)] + list(r.choice(TERMS)[::-1])
        elif kind == 7:    # masks inside entries
            w = list(r.choice(TERMS))
            w[r.randrange(len(w))] = r.choice('*#?')
            out += w
        elif kind == 8:    # disguised entries glued together, no spaces
            out += list(leetify(r.choice(TERMS)))
        elif kind == 9:    # the same, spaced
            out += list(leetify(r.choice(TERMS))) + [' ']
        elif kind == 10:   # everything mixed
            out.append(r.choice(SEP + LOOK[:200] + AMBIG + LEET + SEQ + ABOVE + INVIS + list('aeilnost')))
        else:              # one word that multiplies its readings: upside-down letters, ambiguous
            # symbols, masks, letters drawn above, multi-symbol letters, entries inside (the shape
            # of the slowest texts a hill climb found against the engine)
            if r.random() < .25:
                out += list(r.choice(TERMS))
            else:
                out.append(r.choice(FLIP + AMBIG + ['*', '*', '\u00d7'] + ABOVE[:4] + SEQ[:12] + LOOK[:100]))
    return ''.join(out)[:n]


def texts():
    res = []
    for n in (64, 4096):
        for kind in range(12):
            for _ in range(15):
                res.append(family(kind, n))
    return res


def ordinary():
    p = os.path.join(HERE, 'data', 'cases.json')
    if os.path.exists(p):
        cases = json.load(open(p, encoding='utf-8'))
        return [c['text'] for c in cases if c.get('set') == 'us-surnames'][:2000]
    return ['Smith', 'Johnson', 'Williams', 'Garcia', 'Nguyen', 'Martin', 'Dubois', 'Kowalski']


def best(g, s, k=3):
    b = None
    for _ in range(k):
        t0 = time.perf_counter()
        g.check(s)
        d = time.perf_counter() - t0
        b = d if b is None or d < b else b
    return b


def climb(g, start, seconds, seed):
    """Hill climb: mutate the text (a character, an entry pasted in, a piece copied elsewhere) and
    keep the mutation when the engine gets slower. Finds what the fixed families miss."""
    rr = random.Random(seed)
    pool = FLIP + ['‮', '‬'] + ABOVE[:6] + AMBIG + LEET + SEQ[:10] + sorted(T.styled_map)[:20] + \
        list('*#?.-_ ') + INVIS[:3] + LOOK[:50] + list('aeinorstgdk')
    n = len(start)
    cur, cost = start, min(best(g, start, 1) for _ in range(2))
    end = time.time() + seconds
    while time.time() < end:
        s = list(cur)
        op = rr.random()
        i = rr.randrange(n)
        if op < .4:
            s[i] = rr.choice(pool)
        elif op < .7:
            s[i:i + 12] = list(rr.choice(TERMS))
        else:
            k = rr.randint(1, 8)
            j = rr.randrange(n)
            s[j:j + k] = s[i:i + k]
        s = ''.join(s)[:n].ljust(n, 'a')
        c = min(best(g, s, 1) for _ in range(2))
        if c > cost:
            cur, cost = s, c
    return cur


def main():
    xs = texts()
    g = slurguard.create_guard('standard')
    for s in xs[:20]:
        g.check(s)                  # warm the per-character memo
    climbed = []
    if '--climb' in sys.argv:
        secs = float(sys.argv[sys.argv.index('--climb') + 1])
        short = [s for s in xs if len(s) == 64]
        start = max(short, key=lambda s: best(g, s, 1))
        climbed = [climb(g, start, secs, seed) for seed in (1, 2, 3)]
    if '--texts' in sys.argv:
        json.dump({'adversarial': xs, 'climbed': climbed, 'ordinary': ordinary()},
                  open(sys.argv[sys.argv.index('--texts') + 1], 'w', encoding='utf-8'), ensure_ascii=False)
    for n in (64, 4096):
        ts = [best(g, s) for s in xs if len(s) == n]
        print('%5d chars: slowest %.1f ms, median %.1f ms (%d texts)'
              % (n, max(ts) * 1000, statistics.median(ts) * 1000, len(ts)))
    if climbed:
        print('   64 chars, hill-climbed: slowest %.1f ms (%d texts)' % (max(best(g, s) for s in climbed) * 1000, len(climbed)))
    names = ordinary()
    for s in names:
        g.check(s)
    ts = [best(g, s, 5) for s in names]
    print('ordinary name: median %.0f us (%d names)' % (statistics.median(ts) * 1e6, len(ts)))


if __name__ == '__main__':
    main()
