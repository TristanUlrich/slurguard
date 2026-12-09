"""Sentence rules: threats and the like, read word by word after the disguises are undone.

Text mode only. The rules are data (data/sources/phrases.json, built into core.json as "phrases");
this module is the small interpreter that reads them. js/src/phrases.mjs is the same interpreter,
line for line: both must return the same matches for every text. See that file for the grammar.
"""
import re

MAX_PHRASE_WORDS = 1024
MAX_PHRASE_MATCHES = 32
# steps of the matcher: at most STEPS_PER_TRY per rule and starting word, STEPS_PER_TEXT in all per
# language (a text built to make it search stops being read, it does not slow the server)
STEPS_PER_TRY, STEPS_PER_TEXT = 2000, 12000
NEG_WINDOW = 6
# the en dash and the long dash, written by code point (they also cut a clause)
DASHES = chr(0x2013) + chr(0x2014)
_LAUGH = re.compile('[\U0001F602\U0001F923\U0001F606\U0001F61C\U0001F61D\U0001F61B\U0001F609\U0001F643'
                    '\U0001F480\U0001F62D\U0001F604\U0001F601\U0001F60F]')
_CLAUSE = re.compile('[.!?;:\n,()\\[\\]{}…|]')
_SENTENCE = re.compile('[.!?\n…]')


def _parse(s):
    if s == '^':
        return {'k': 'anchor'}
    if s == '%doubt':
        return {'k': 'doubt'}
    if s[0] == '~':
        n, _, not_ = s[1:].partition('-')
        return {'k': 'gap', 'max': int(n), 'not': not_ or None}
    lo, hi, name = 1, 1, s
    if name.endswith('?'):
        lo, name = 0, name[:-1]
    else:
        star = name.find('*')
        if star > 0:
            lo, hi, name = 0, int(name[star + 1:]), name[:star]
    if name[0] == '@':
        return {'k': 'pat', 'name': name[1:], 'opt': lo == 0}
    if '|' in name:
        return {'k': 'alt', 'names': [(bool(re.match('[A-Z]', n)), n) for n in name.split('|')], 'min': lo, 'max': hi}
    return {'k': 'class' if re.match('[A-Z]', name) else 'lit', 'name': name, 'min': lo, 'max': hi}


def _first_of(seq, patterns, depth):
    """What the first word of a sequence can be: (classes, lits, any)."""
    classes, lits = set(), set()
    if depth > 8:
        return classes, lits, True
    for i, el in enumerate(seq):
        k = el['k']
        if k in ('anchor', 'doubt'):
            continue
        if k == 'gap':
            return classes, lits, True
        if k == 'pat':
            rest = seq[i + 1:]
            anyf = False
            for alt in patterns.get(el['name'], []):
                c, l, a = _first_of(alt + rest, patterns, depth + 1)
                classes |= c
                lits |= l
                anyf = anyf or a
            if anyf:
                return classes, lits, True
            if not el['opt']:
                return classes, lits, False
            continue
        if k == 'alt':
            for is_cls, n in el['names']:
                (classes if is_cls else lits).add(n)
        else:
            (classes if k == 'class' else lits).add(el['name'])
        if el['min'] > 0:
            return classes, lits, False
    return classes, lits, True   # everything optional: a match could start anywhere


def compile_phrases(raw):
    langs = []
    for lang in sorted(raw or {}):
        src = raw[lang]
        if not isinstance(src, dict) or not src.get('rules'):
            continue
        classes = {k: set(v) for k, v in (src.get('classes') or {}).items()}
        # word -> the classes it belongs to, so that each word of a text is looked up once
        index = {}
        for k, words in classes.items():
            for w in words:
                index.setdefault(w, []).append(k)
        patterns = {k: [[_parse(e) for e in alt] for alt in alts] for k, alts in (src.get('patterns') or {}).items()}
        rules = [{'id': r['id'], 'category': r['category'], 'severity': r.get('severity', 4),
                  'seq': [_parse(e) for e in r['seq']], 'notNext': r.get('notNext')} for r in src['rules']]
        # the words a rule can start with: it is tried only from those
        for r in rules:
            r['first'] = _first_of(r['seq'], patterns, 0)
        langs.append({'lang': lang, 'classes': classes, 'index': index, 'patterns': patterns, 'rules': rules})
    return langs


def _fits_mask(m, word):
    """A masked reading (f*cking) fits a word of the class with the same length and the same
    visible letters; at least half its letters must be visible."""
    if len(m) != len(word):
        return False
    seen = 0
    for a, b in zip(m, word):
        if a == '*':
            continue
        if a != b:
            return False
        seen += 1
    return 2 * seen >= len(m)


def _classes_of(L, w):
    """The classes of a word for one language, computed once before the rules run."""
    c = set()
    for r in w['rs']:
        c.update(L['index'].get(r, ()))
    for m in w['masked']:
        for k, words in L['classes'].items():
            if k not in c and any(_fits_mask(m, x) for x in words):
                c.add(k)
    return c


def _has(L, cls, w):
    return cls in w['cls']


def _is(w, lit):
    return lit in w['rs']


def layout(words, tail):
    """Where the clauses and sentences of the words are, which words are quoted, which sentences
    are questions. words: [{rs, masked, start, end, sep}], sep being the original text before."""
    clause = sentence = 0
    quote = False
    sent_q = {}
    for n, w in enumerate(words):
        sep = w['sep']
        if n > 0:
            if _CLAUSE.search(sep) or ' - ' in sep or any(d in sep for d in DASHES):
                clause += 1
            if _SENTENCE.search(sep):
                sent_q[sentence] = '?' in sep
                sentence += 1
        for ch in sep:
            if ch == '"' or ch == '„':
                quote = not quote
            elif ch == '“' or ch == '«':
                quote = True
            elif ch == '”' or ch == '»':
                quote = False
        w['clause'], w['sentence'], w['quote'] = clause, sentence, quote
    sent_q[sentence] = '?' in tail
    for w in words:
        w['question'] = bool(sent_q.get(w['sentence']))


def _neg_before(L, words, s):
    k, n = s - 1, 0
    while k >= 0 and n < NEG_WINDOW:
        w = words[k]
        if w['clause'] != words[s]['clause'] or _has(L, 'CONJ', w):
            break
        if _has(L, 'NEG', w):
            return True
        if _is(w, 't') and k > 0 and _has(L, 'AUXN', words[k - 1]):
            return True
        k -= 1
        n += 1
    return False


def _joke_denied(L, words, k):
    """"not a joke", "no joke", "im not kidding": a joke word denied by the words just before it."""
    j = k - 1
    while j >= 0 and j >= k - 2 and words[j]['clause'] == words[k]['clause']:
        if _has(L, 'JOKENEG', words[j]):
            return True
        j -= 1
    return False


def _counter_speech(L, words, s, end, quoted):
    """Counter-speech: a word that condemns what was said (class COUNTER: racist, inhumane,
    reported), in the sentence of the match or the one after it, not denied by a negation just
    before it ("not racist") and not cut from the match by a "but" (class BUT). Returns 0 (none), 1
    (condemned) or 2 (condemned and someone else's words: quoted, or a word of REPORT in the
    sentence, not cut by a "but"; or a saying denied before the match: "I never said that")."""
    if 'COUNTER' not in L['classes']:
        return 0
    sent = words[s]['sentence']

    def but_between(a, b):
        return any(_has(L, 'BUT', words[j]) for j in range(a + 1, b))
    counter, said = False, quoted
    for k, w in enumerate(words):
        if (w['sentence'] != sent and w['sentence'] != sent + 1) or s <= k < end:
            continue
        if not counter and _has(L, 'COUNTER', w) and not (k < s and but_between(k, s)):
            denied = False
            j = k - 1
            while j >= 0 and j >= k - 3 and words[j]['clause'] == w['clause']:
                if _has(L, 'NEG', words[j]):
                    denied = True
                    break
                j -= 1
            if not denied:
                counter = True
        if (not said and w['sentence'] == sent and _has(L, 'REPORT', w)
                and not (k < s and but_between(k, s)) and not (k >= end and but_between(end - 1, k))):
            said = True
        # "I never said that", "je n'ai jamais dit que", "maine kabhi nahi kaha ki": a saying denied just
        # before the match (three words at most between them) takes it back, condemning word or not
        if s - 4 <= k < s and w['sentence'] == sent and _has(L, 'REPORT', w) and not but_between(k, s):
            j = k - 1
            while j >= 0 and j >= k - 3 and words[j]['clause'] == w['clause']:
                if _has(L, 'NEG', words[j]):
                    return 2
                j -= 1
    return (2 if said else 1) if counter else 0


def _anchor_ok(L, words, pos, clause):
    """^: only interjections between the start of the clause and pos (words[k]['open'], set once per
    text, says that every word before k in its clause is an interjection)."""
    return pos == 0 or words[pos - 1]['clause'] != clause or (words[pos - 1]['open'] and _has(L, 'INTERJ', words[pos - 1]))


def _pattern_ends(L, words, name, pos, clause, memo, budget):
    """Every way a pattern can end from word pos, in the order a depth-first search meets them, each
    once: [(end, doubt), ...]. Kept per text (memo), so the rules that start the same way ("I will",
    "those people like you") read it once. Not kept when the step budget ran out on the way."""
    key = (name, pos, clause)
    known = memo.get(key)
    if known is not None:
        return known
    out = []
    for alt in L['patterns'].get(name, []):
        _all_ends(L, words, alt, 0, pos, clause, False, out, memo, budget)
    if budget[0] >= 0:
        memo[key] = out
    return out


def _all_ends(L, words, seq, i, pos, clause, doubt, out, memo, budget):
    budget[0] -= 1
    if budget[0] < 0:
        return
    if i == len(seq):
        if (pos, doubt) not in out:
            out.append((pos, doubt))
        return
    el = seq[i]
    k = el['k']
    if k == 'anchor':
        if _anchor_ok(L, words, pos, clause):
            _all_ends(L, words, seq, i + 1, pos, clause, doubt, out, memo, budget)
        return
    if k == 'doubt':
        _all_ends(L, words, seq, i + 1, pos, clause, True, out, memo, budget)
        return
    if k == 'pat':
        for e, d in _pattern_ends(L, words, el['name'], pos, clause, memo, budget):
            _all_ends(L, words, seq, i + 1, e, clause, doubt or d, out, memo, budget)
        if el['opt']:
            _all_ends(L, words, seq, i + 1, pos, clause, doubt, out, memo, budget)
        return
    lo = 0 if k == 'gap' else el['min']
    hi = el['max']
    p = pos
    c = 0
    while c <= hi:
        if c >= lo:
            _all_ends(L, words, seq, i + 1, p, clause, doubt, out, memo, budget)
        if c == hi or not _step(L, words, el, p, clause):
            break
        p += 1
        c += 1


def _step(L, words, el, p, clause):
    """Whether word p can be taken by element el (a class, a word, a choice, or a gap)."""
    w = words[p] if p < len(words) else None
    if w is None or w['clause'] != clause:
        return False
    k = el['k']
    if k == 'gap':
        return not (_has(L, 'NEG', w) or (el['not'] and _has(L, el['not'], w)))
    if k == 'class':
        return _has(L, el['name'], w)
    if k == 'alt':
        return any(_has(L, n, w) if is_cls else _is(w, n) for is_cls, n in el['names'])
    return _is(w, el['name'])


def _fit(L, words, seq, i, pos, clause, doubt, memo, budget):
    """Depth-first: the first way the sequence fits, from word pos. Returns (end, doubt) or None."""
    budget[0] -= 1
    if budget[0] < 0:
        return None
    if i == len(seq):
        return (pos, doubt)
    el = seq[i]
    k = el['k']
    if k == 'anchor':
        return _fit(L, words, seq, i + 1, pos, clause, doubt, memo, budget) if _anchor_ok(L, words, pos, clause) else None
    if k == 'doubt':
        return _fit(L, words, seq, i + 1, pos, clause, True, memo, budget)
    if k == 'pat':
        for e, d in _pattern_ends(L, words, el['name'], pos, clause, memo, budget):
            r = _fit(L, words, seq, i + 1, e, clause, doubt or d, memo, budget)
            if r:
                return r
        return _fit(L, words, seq, i + 1, pos, clause, doubt, memo, budget) if el['opt'] else None
    lo = 0 if k == 'gap' else el['min']
    hi = el['max']
    p = pos
    c = 0
    while c <= hi:
        if c >= lo:
            r = _fit(L, words, seq, i + 1, p, clause, doubt, memo, budget)
            if r:
                return r
        if c == hi or not _step(L, words, el, p, clause):
            break
        p += 1
        c += 1
    return None
    if i == len(seq):
        return (pos, doubt)
    el = seq[i]
    k = el['k']
    if k == 'anchor':
        return _fit(L, words, seq, i + 1, pos, clause, doubt, budget) if _anchor_ok(L, words, pos, clause) else None
    if k == 'doubt':
        return _fit(L, words, seq, i + 1, pos, clause, True, budget)
    if k == 'pat':
        rest = seq[i + 1:]
        for alt in L['patterns'].get(el['name'], []):
            r = _fit(L, words, alt + rest, 0, pos, clause, doubt, budget)
            if r:
                return r
        return _fit(L, words, seq, i + 1, pos, clause, doubt, budget) if el['opt'] else None
    lo = 0 if k == 'gap' else el['min']
    hi = el['max']
    p = pos
    c = 0
    while c <= hi:
        if c >= lo:
            r = _fit(L, words, seq, i + 1, p, clause, doubt, budget)
            if r:
                return r
        if c == hi:
            break
        w = words[p] if p < len(words) else None
        if w is None or w['clause'] != clause:
            break
        if k == 'gap':
            ok = not (_has(L, 'NEG', w) or (el['not'] and _has(L, el['not'], w)))
        elif k == 'class':
            ok = _has(L, el['name'], w)
        elif k == 'alt':
            ok = any(_has(L, n, w) if is_cls else _is(w, n) for is_cls, n in el['names'])
        else:
            ok = _is(w, el['name'])
        if not ok:
            break
        p += 1
        c += 1
    return None


def exclamations(langs, words):
    """The words used as an exclamation ("putain, je suis nul", "kurwa, przegrałem", "fuck, I lost"):
    a swear word of the class SWEAR at the start of its clause (after interjections only), not
    followed by a word of SWEARNOT ("putain de", "fuck you"), in a sentence that addresses no one
    (no word of YOU or YOUR). Swearing at oneself or at the game is not insulting a person."""
    out = set()
    for L in langs:
        if 'SWEAR' not in L['classes']:
            continue
        for w in words:
            w['cls'] = _classes_of(L, w)
        for k, w in enumerate(words):
            w['open'] = k == 0 or w['clause'] != words[k - 1]['clause'] or (
                words[k - 1]['open'] and _has(L, 'INTERJ', words[k - 1]))
        addressed = {w['sentence'] for w in words if _has(L, 'YOU', w) or _has(L, 'YOUR', w)}
        for k, w in enumerate(words):
            nxt = words[k + 1] if k + 1 < len(words) else None
            if not _has(L, 'SWEAR', w) or not w['open'] or w['sentence'] in addressed:
                continue
            if nxt is not None and nxt['clause'] == w['clause'] and _has(L, 'SWEARNOT', nxt):
                continue
            out.add(k)
    return out


def phrase_matches(langs, words, text):
    """The rule matches in a text, with whether each is in doubt. One per rule and starting word."""
    out = []
    if not words:
        return out
    for L in langs:
        for w in words:
            w['cls'] = _classes_of(L, w)
        for k, w in enumerate(words):
            w['open'] = k == 0 or w['clause'] != words[k - 1]['clause'] or (
                words[k - 1]['open'] and _has(L, 'INTERJ', words[k - 1]))
        steps = STEPS_PER_TEXT
        memo = {}
        # where each class and each word stands, so that a rule is tried only where it can start
        at_cls, at_lit = {}, {}
        for n, w in enumerate(words):
            for c in w['cls']:
                at_cls.setdefault(c, []).append(n)
            for r_ in w['rs']:
                at_lit.setdefault(r_, []).append(n)
        for rule in L['rules']:
            classes, lits, anyf = rule['first']
            if anyf:
                starts = range(len(words))
            else:
                found = set()
                for c in classes:
                    found.update(at_cls.get(c, ()))
                for l in lits:
                    found.update(at_lit.get(l, ()))
                starts = sorted(found)
            after = 0   # the next match of this rule starts after this one
            for s in starts:
                if len(out) >= MAX_PHRASE_MATCHES or steps <= 0:
                    break
                if s < after:
                    continue
                clause = words[s]['clause']
                budget = [min(STEPS_PER_TRY, steps)]
                r = _fit(L, words, rule['seq'], 0, s, clause, False, memo, budget)
                steps -= min(STEPS_PER_TRY, steps) - max(budget[0], 0)
                if not r or r[0] <= s:
                    continue
                end, doubt = r
                nn = rule['notNext']
                if nn and end < len(words) and words[end]['clause'] == clause and _has(L, nn, words[end]):
                    continue
                if _neg_before(L, words, s):
                    continue
                sent = words[s]['sentence']
                if words[s]['question']:
                    doubt = True
                quoted = any(words[k]['quote'] for k in range(s, end))
                if quoted:
                    doubt = True
                # condemned someone else's words: not a threat; condemned only: held at most
                cs = _counter_speech(L, words, s, end, quoted)
                if cs == 2:
                    continue
                if cs == 1:
                    doubt = True
                k = s - 1
                while k >= 0 and words[k]['sentence'] == sent:
                    if _has(L, 'REPORT', words[k]):
                        doubt = True
                        break
                    k -= 1
                for k, w in enumerate(words):
                    if (w['sentence'] != sent and w['sentence'] != sent + 1) or s <= k < end:   # not a word of the match itself
                        continue
                    if (_has(L, 'GAME', w) or _has(L, 'JOKE', w)) and not _joke_denied(L, words, k):
                        doubt = True
                        break
                # laughing emoji in the sentence or just after it
                a = words[s]['start']
                b = len(text)
                for w in words:
                    if w['sentence'] > sent + 1:
                        b = w['start']
                        break
                if _LAUGH.search(text[a:b]):
                    doubt = True
                out.append({'rule': rule, 'lang': L['lang'], 'from': s, 'to': end, 'doubt': doubt})
                after = end
    return out
