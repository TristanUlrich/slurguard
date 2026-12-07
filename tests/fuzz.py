"""Generate random texts (fixed seed) to stress both engines:
mixed alphabets, invisible characters, digits, symbols, emoji, very long or trap texts.

    python3 tests/fuzz.py > /tmp/x.json
"""
import json
import os
import sys
import random

r = random.Random(20261202)
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
data = (sys.path.insert(0, os.path.join(ROOT, 'tools')) or __import__('built_data').load_all())
terms = [e['term'] for e in data['entries']]
lookalikes = list(data['confusables'].keys())
POOL = (list('abcdefghijklmnopqrstuvwxyz ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789@$!|+(<*#?._-/\'')
        + lookalikes + ['​', '‍', '­', '⁦', '́', '̶', '️', '🅰', '🇳', 'ⓐ', 'ß', 'İ', 'ﬁ',
                    'ǅ', '𝒂', 'ｆ', '卐', '🙂', '\U0001F3F4\U000E0067\U000E0062\U000E007F', '\t', '\n'])
out = []
for k in range(20000):
    kind = k % 4
    if kind == 0:
        s = ''.join(r.choice(POOL) for _ in range(r.randint(1, 24)))
    elif kind == 1:                                   # a real term, damaged at random
        t = list(r.choice(terms))
        for _ in range(r.randint(0, 4)):
            i = r.randrange(len(t) + 1)
            t.insert(i, r.choice(POOL))
        s = ''.join(t)
    elif kind == 2:                                   # a term glued between two pieces
        s = ''.join(r.choice(POOL) for _ in range(r.randint(0, 6))) + r.choice(terms) + ''.join(r.choice(POOL) for _ in range(r.randint(0, 6)))
    else:
        s = r.choice(terms).upper() if r.random() < .5 else ' '.join(r.choice(terms) for _ in range(r.randint(1, 5)))
    out.append(s)
# flags, symbols that hold letters, emoji that stand for letters, addresses (red team of 7 December
# 2026): a second generator, so the texts above stay the same
r2 = random.Random(20261207)
RI = [chr(0x1F1E6 + i) for i in range(26)]
EXTRA = RI * 3 + ['™', '℠', '№', '℡', '©', '®', '@', '❗', '❕', '⚽', '🔴', '⭕', '📧', '❌', '│', '┼', 'ǫ', 'ǫ', 'ㅣ', ' ', '.']
for k in range(4000):
    t = list(r2.choice(terms))
    for _ in range(r2.randint(1, 4)):
        t.insert(r2.randrange(len(t) + 1), ''.join(r2.choice(EXTRA) for _ in range(r2.randint(1, 4))))
    out.append(''.join(t))
# trap cases: very long, repetitive, endless addresses
out += ['a' * 50000, '1' * 9000, 'a.' * 5000 + '@', 'x@' + 'a.' * 4000, '+1 ' * 3000, '​' * 10000 + 'nigger',
        'n' + '́' * 5000 + 'igger', '1' * 100 + 'nigger', '', ' ', '\x00', '퟿']
print(json.dumps(out, ensure_ascii=False))
