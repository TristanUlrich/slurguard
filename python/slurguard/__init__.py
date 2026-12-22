"""slurguard: keeps slurs out of usernames and short public text, sees through
disguised letters, and holds a name it is unsure of for a person instead of refusing it.

MIT licence. Zero dependencies. This is the Python port of js/slurguard.mjs: both
read the same data file and give the same verdict on every case of the shared test
table and of the public bench.

    from slurguard import create_guard
    guard = create_guard(preset="standard")
    guard.check("some name")["verdict"]      # "allow", "review" or "refuse"
"""
import bisect
import copy
import json
import os
import re
import sys
import unicodedata
from collections.abc import Mapping

from ._phrases import MAX_PHRASE_WORDS, compile_phrases, exclamations, layout as _phrase_layout, phrase_matches

__all__ = ['create_guard', 'check', 'is_allowed', 'PRESETS', 'Guard', 'SlurguardError', 'available_languages']

# mask: show the text with the words hidden (text mode only; a name cannot be shown half-hidden, so
# a mask rule refuses it in name mode)
RANK = {'allow': 0, 'mask': 1, 'review': 2, 'refuse': 3}
# the actions a setting other than a category rule may take (ambiguous, evasive, phraseDoubt)
_ACTION3 = ('allow', 'review', 'refuse')
MAX_INPUT = 4096          # code points; past this only the beginning is judged
MAX_CENSOR = 65536        # characters censor() accepts in one call
CENSOR_WINDOW = 64        # characters read on each side of a cut between two pieces in censor()
MIN_ANYWHERE = 5          # below this, a run of letters hides in too many words


def _glued_sure(v, c):
    """A short hate word glued to a usual word (kikekiller) is refused when the entry is
    hand-written, without doubt and of the gravest level (same rule as gluedSure in JS)."""
    e = c['entry']
    return (v.get('tag') == 'glued-words' and not v.get('pair') and e.get('category') in _HATE_CODE
            and (e.get('severity') if e.get('severity') is not None else 4) >= 4
            and not e.get('ambiguous') and not e.get('requires_locale') and not e.get('polysemous')
            and not e.get('ordinary_in') and not e.get('foreign_doubt')
            and not re.match(r'^(wikt|veille|native|custom)\.', str(c['id'])))

MAX_VARIANTS = 8          # leetspeak readings tried per word
MIN_GLUED_PHRASE = 9      # a slogan this long is sought inside words too
MAX_HITS_PER_ENTRY = 32   # occurrences of one entry worth reporting
TYPO_MIN = 6              # letters; a typo is only forgiven in a slur this long or longer
LONG_TOKEN = 64           # letters; past this a word gets one reading only
TURN = {'u': 'n', 'n': 'u', 'p': 'd', 'd': 'p', 'b': 'q', 'q': 'b'}
SCRIPTS = ('LATIN', 'CYRILLIC', 'GREEK', 'ARMENIAN', 'CHEROKEE')
_VOWELS = re.compile('[aeiouy]')
_ONLY_AZ = re.compile('^[a-z]*$')
_RTL_END = {0x202C, 0x202D, 0x202A, 0x2069}


_DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
_cache = {}


def _load(name):
    """A data file from slurguard/data/, read once."""
    if name not in _cache:
        with open(os.path.join(_DATA_DIR, name), encoding='utf-8') as f:
            _cache[name] = json.load(f)
    return _cache[name]


def available_languages():
    """The languages with a vocabulary pack (Wiktionary), as codes."""
    return list(_load('core.json').get('packs', []))


def _entries_for(languages):
    """The core plus every pack, or plus only the packs of these languages."""
    core = _load('core.json')
    out = list(core['entries'])
    for lang in (languages or core.get('packs', [])):
        if lang in core.get('packs', []):
            out += _load(os.path.join('packs', lang + '.json'))['entries']
    return out


try:
    DATA = _load('core.json')
except FileNotFoundError:          # data not built yet: tools/build_data.py imports this module first
    DATA = None
if DATA is not None and 'unicode' not in DATA:   # data built by an older version: rebuild it
    DATA = None


# Unicode, as frozen in the data (tools/unicode_table.mjs): letters, numbers, marks, invisible
# characters, scripts and normalisation are read from the same table in both engines, never from
# the runtime, whose Unicode version differs (Python 3.9 knows Unicode 13, Node 22 Unicode 16).
_U = None
SCRIPT_NAMES = ('latin', 'cyrillic', 'greek', 'armenian', 'cherokee')


def _in_ranges(cp, r):
    lo, hi = 0, len(r) - 1
    while lo <= hi:
        m = (lo + hi) >> 1
        if cp < r[m][0]:
            hi = m - 1
        elif cp > r[m][1]:
            lo = m + 1
        else:
            return True
    return False


def _is_letter(c):
    return _in_ranges(ord(c), _U['L'])


def _is_digit(c):
    return _in_ranges(ord(c), _U['N'])


def _is_mark(c):
    return _in_ranges(ord(c), _U['M'])


# ------------------------------------------------------------------ the language of a message

def _compile_guess(words):
    """Each common word, with the languages it belongs to and its weight in each (one over the number
    of languages that share it: "de" says little, "nicht" says German)."""
    df = {}
    for ws in (words or {}).values():
        for w in dict.fromkeys(ws):
            df[w] = df.get(w, 0) + 1
    m = {}
    for lang, ws in (words or {}).items():
        for w in dict.fromkeys(ws):
            m.setdefault(w, []).append((lang, 1 / df[w]))
    return m


# A script that is one language here (code point ranges, the same in the JavaScript engine)
_GUESS_SCRIPTS = [([(0x3040, 0x30FF)], None),
                  ([(0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFAFF), (0x20000, 0x2A6DF)], 'zh'),
                  ([(0x1100, 0x11FF), (0x3130, 0x318F), (0xAC00, 0xD7AF)], 'ko'),
                  ([(0x0900, 0x097F)], 'hi'), ([(0x0590, 0x05FF)], 'he'), ([(0x0370, 0x03FF), (0x1F00, 0x1FFF)], 'el'),
                  ([(0x0E00, 0x0E7F)], 'th'), ([(0x10A0, 0x10FF)], 'ka')]
_GUESS_ARABIC = [(0x0600, 0x06FF), (0x0750, 0x077F), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)]
_GUESS_CYRILLIC = [(0x0400, 0x04FF)]


def _guess_in(cp, rs):
    return any(a <= cp <= b for a, b in rs)


def _guess_script(text):
    """The languages a name's script says, or None: a name has too few words to vote, but its script alone
    names a language (Chinese, Korean, Hindi...) or a few (Arabic or Persian). Latin and Cyrillic say
    nothing, Japanese kana neither (Japanese has no words of its own here), Greek neither (its letters
    disguise Latin ones: a Latin name with an omicron is no Greek name)."""
    arabic = False
    for ch in text:
        cp = ord(ch)
        if cp < 0x0370:
            continue
        for rs, lang in _GUESS_SCRIPTS:
            if _guess_in(cp, rs):
                return [lang] if lang and lang != 'el' else None
        if _guess_in(cp, _GUESS_ARABIC):
            arabic = True
    return ['ar', 'fa'] if arabic else None


def _guess_language(text, t):
    """The languages a message may be written in, or None when its words do not say: a script of one
    language decides alone; otherwise the common words vote. A first language with one whole word's
    weight and half as much again as the second is the guess (with its close neighbours); short of
    that, half a word's weight names the first language, and the second too when it scores alike."""
    s = unicodedata.normalize('NFC', text).lower()
    arabic = cyrillic = False
    for ch in s:
        cp = ord(ch)
        if cp < 0x0370:
            continue
        for rs, lang in _GUESS_SCRIPTS:
            if _guess_in(cp, rs):
                return [lang] if lang else None
        if _guess_in(cp, _GUESS_ARABIC):
            arabic = True
        elif _guess_in(cp, _GUESS_CYRILLIC):
            cyrillic = True
    score = {}
    word = []
    for ch in s + ' ':
        if _is_letter(ch):
            word.append(ch)
            continue
        if word:
            for lang, v in t.guess.get(''.join(word), ()):
                score[lang] = score.get(lang, 0) + v
            word = []
    r = sorted(score.items(), key=lambda x: (-x[1], x[0]))

    def clear(q):
        return len(q) > 0 and (len(q) < 2 or q[0][1] >= 1.5 * q[1][1])
    if arabic or cyrillic:
        ok = ['ar', 'fa'] if arabic else ['ru', 'uk', 'bg', 'sr', 'mk']
        r = [x for x in r if x[0] in ok]
        return [r[0][0] if clear(r) else ok[0]]
    if not r or r[0][1] < 0.5:
        return None
    # a clear first language with one whole word's weight; otherwise half a word's weight is enough, and
    # two languages that score alike are both woken (waking silences nothing)
    if not clear(r) or r[0][1] < 1:
        return [x[0] for x in r[:2] if x[1] >= r[0][1] / 1.5]
    # Galician and Catalan share most of their words with Spanish (and Portuguese)
    return _GUESS_NEIGHBOURS.get(r[0][0], [r[0][0]])


_GUESS_NEIGHBOURS = {'gl': ['gl', 'es', 'pt'], 'ca': ['ca', 'es']}

# Codes that name one language for our words: the dictionary files words under Serbo-Croatian (sh),
# Bokmal and Nynorsk (nb, nn) or an Arabic dialect (arz, ary...), a project declares hr, no or ar
_LANG_FAMILIES = [
    ['sh', 'hr', 'sr', 'bs', 'cnr'], ['no', 'nb', 'nn'], ['fa', 'pes', 'prs'], ['zh', 'cmn'], ['tl', 'fil'],
    ['he', 'iw'], ['ms', 'zsm'],
    ['ar', 'arb', 'arz', 'apc', 'ajp', 'ary', 'acm', 'afb', 'aeb', 'ayl', 'arq', 'acw', 'acx', 'acy', 'adf',
     'aec', 'apd', 'ars', 'abv', 'acq', 'auz', 'avl', 'ayh', 'ayn', 'ayp', 'pga', 'shu', 'ssh', 'abh', 'aao'],
]
_LANG_FAMILY = {l: f for f in _LANG_FAMILIES for l in f}


def _with_families(langs):
    """A list of languages with the other codes of each one's family."""
    out = []
    for l in langs:
        for x in _LANG_FAMILY.get(l, [l]):
            if x not in out:
                out.append(x)
    return out


def _fold1(ch):
    """NFKC, lowercase, NFD of one character, as frozen in the data."""
    return _U['map'].get(ch, ch)


def _folded(s):
    return ''.join(_fold1(ch) for ch in s)


def _digit_value(cp):
    z = _U['digits']
    lo, hi = 0, len(z) - 1
    while lo <= hi:
        m = (lo + hi) >> 1
        if cp < z[m]:
            hi = m - 1
        elif cp > z[m] + 9:
            lo = m + 1
        else:
            return cp - z[m]
    return -1


def _deletions(s):
    """The strings one letter shorter: two words one letter apart share one of these."""
    return list(dict.fromkeys(s[:k] + s[k + 1:] for k in range(len(s))))


def _one_off(a, b):
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        d = [k for k in range(len(a)) if a[k] != b[k]]
        return len(d) == 1 or (len(d) == 2 and d[1] == d[0] + 1 and a[d[0]] == b[d[1]] and a[d[1]] == b[d[0]])
    sh, lo = (a, b) if len(a) < len(b) else (b, a)
    return any(lo[:k] + lo[k + 1:] == sh for k in range(len(lo)))


def _script_of(ch):
    cp = ord(ch)
    for name in SCRIPT_NAMES:
        if _in_ranges(cp, _U['scripts'][name]):
            return name
    return 'other'


class _Tables:
    def __init__(self, data):
        global _U
        _U = data['unicode']
        self.data = data
        self.conf = dict(data['confusables'])
        self.fold = dict(data['fold'])
        self.leet = {k: list(v) for k, v in data['leet'].items()}
        self.spelled = dict(data.get('spelled') or {})
        self.flipped = set(data['flipped'])
        self.masks = set(data['masks'])
        self.upside = dict(data.get('upside_down') or {})
        self.combining = dict(data.get('combining_letters') or {})
        self.whole = data.get('whole_script') or {'rough': {}, 'translit': {}, 'keyboard': {}}
        seq = data.get('sequences') or {}
        # letters drawn with several symbols, longest first, grouped by their first symbol
        self.sequences = {}
        for k in sorted(seq, key=len, reverse=True):
            self.sequences.setdefault(k[0], []).append((k, seq[k]))
        self.glue = sorted(data.get('glue') or [], key=len, reverse=True)
        self.glue_end = sorted(data.get('glue_end') or [], key=len, reverse=True)
        self.pict = [tuple(r) for r in data.get('pictographic') or []]
        self.invisible_extra = set(data['invisible_extra'])
        self.il = dict(data.get('il_like') or {})
        self.styled_map = dict(data.get('styled') or {})
        self.twin = dict(data.get('latin_to_cyrillic') or {})
        self.sfold = dict(data.get('script_fold') or {})
        self.silent = set(data.get('silent') or [])
        self.flags = set(data.get('flags') or [])
        self.breaks = set(data.get('edge_breaks') or '')
        # sentence rules (threats...), read in text mode only: see _phrases.py
        self.phrases = compile_phrases(data.get('phrases'))
        self.guess = _compile_guess(data.get('guess'))
        self.memo = {}


_BASE = _Tables(DATA) if DATA else None


def _is_pict(cp, t):
    """Is this code point an emoji (Extended_Pictographic)? From the frozen table in the data."""
    lo, hi = 0, len(t.pict) - 1
    while lo <= hi:
        m = (lo + hi) >> 1
        a, b = t.pict[m]
        if cp < a:
            hi = m - 1
        elif cp > b:
            lo = m + 1
        else:
            return True
    return False


def _is_invisible(cp, ch, t):
    # format characters, fillers, variation selectors, and control characters other than tab and
    # line breaks (a backspace shown by some screens erases the letter before it)
    return (_in_ranges(cp, _U['Cf']) or cp in t.invisible_extra
            or 0xFE00 <= cp <= 0xFE0F or 0xE0100 <= cp <= 0xE01EF
            or (_in_ranges(cp, _U['Cc']) and cp not in (9, 10, 13)))


def _exact_form(s, t):
    """A spelling as written, accents kept, with only the disguise undone: compatibility forms
    (fullwidth, mathematical letters), lookalikes from another script, invisible characters and
    separators. "pédé" written in fullwidth or as "p.é.d.é" is still written exactly; "pede" is not."""
    out = []
    for d in _folded(s):
        if _is_mark(d):
            out.append(d)
            continue
        if _is_invisible(ord(d), d, t) or not (_is_letter(d) or _is_digit(d)):
            continue
        out.append(t.conf.get(d, d) if _is_letter(d) and _script_of(d) != 'latin' else d)
    return unicodedata.normalize('NFC', ''.join(out))


def _char_info(ch, t):
    info = t.memo.get(ch)
    if info is not None:
        return info
    cp = ord(ch)
    if cp in t.silent:
        info = {'invisible': True, 'emoji': True, 'out': []}      # the Arabic tatweel: a stretch, not a letter
    elif _is_invisible(cp, ch, t):
        info = {'invisible': True, 'out': []}
    elif _is_pict(cp, t) and ch not in t.conf and ch not in t.leet and not any(
            _is_letter(x) or _is_digit(x) for x in _fold1(ch)):
        # an emoji between letters is skipped like a separator that is not there ("pine🔥apple"),
        # without counting as a hidden character: emoji in names are ordinary
        info = {'invisible': True, 'emoji': True, 'out': []}
    else:
        compat = _fold1(ch)
        if len(compat) == 3 and compat[0] == '(' and compat[2] == ')' and _is_letter(compat[1]):
            compat = compat[1]          # ⒜ is a letter in parentheses
        out = []
        # a lookalike is recognised as typed, before any folding: the Greek capital Ν looks like N,
        # its small form ν like v; the lunate sigma ϲ looks like c, its compatibility form ς does not
        direct = t.conf.get(ch) if cp > 0x7F else None
        if direct is not None:
            parts = [(next((d for d in compat if not _is_mark(d)), ch), direct.lower())]
        else:
            parts = [(d, None) for d in compat]
        st = t.styled_map.get(ch)
        for d, given in parts:
            # a small letter drawn above the previous one (U+0363 to U+036F): a letter, or a
            # decoration (zalgo uses them); read both ways, see _readings()
            above = t.combining.get(d)
            if given is None and above is None and (_is_mark(d) or _is_invisible(ord(d), d, t)):
                continue        # nothing invisible survives normalisation
            mapped = given if given is not None else above if above is not None else t.conf.get(d)
            if mapped is None:
                mapped = t.fold.get(d)
            if mapped is None:
                v = _digit_value(ord(d))
                mapped = str(v) if v >= 0 and not ('0' <= d <= '9') else d      # ٣ and ३ are 3
            for c in mapped:
                sl = _is_letter(d)
                out.append({
                    'c': c, 's': t.sfold.get(d, _AR_SPELL.get(d, d)), 'sf': d in t.sfold, 'flipped': d in t.flipped,
                    'az': 'a' <= c <= 'z', 'L': _is_letter(c), 'D': _is_digit(c), 'd09': '0' <= c <= '9',
                    'SL': sl, 'sym': c in t.leet or c in t.masks or bool(st), 'mask': c in t.masks, 'leet': c in t.leet,
                    'script': _script_of(d) if sl else None,
                    # a capital I (or a lookalike of it) is drawn like a small l; a letter that a
                    # fancy-text font uses for another letter (ƚ: an l with a bar, a t in a font)
                    # reads both ways
                    'alt': t.il.get(ch) or ([c] + [l for l in st[0] if l != c]
                                            if st and 'a' <= c <= 'z' and any(l != c for l in st[0]) else None),
                    'above': above is not None,
                    # letters of the fancy-text fonts that copy-paste sites offer (卩 for p, ᑎ for n)
                    'st': st or None,
                    # a symbol that holds letters (™, ©): at the edge of a word, also read as a break
                    'brk': ch in t.breaks,
                })
        info = {'invisible': False, 'styled': _in_ranges(cp, _U['K']) and _is_letter(ch), 'out': out,
                'pict': _is_pict(cp, t)}
    if len(t.memo) < 50000:
        t.memo[ch] = info
    return info


_FLAG = {'invisible': True, 'emoji': True, 'out': []}


def _is_ri(cp):
    return 0x1F1E6 <= cp <= 0x1F1FF


def _ri_pair(a, b):
    """The two letters of a pair of regional indicators, "FR" for the flag of France."""
    return chr(a - 0x1F1E6 + 65) + chr(b - 0x1F1E6 + 65)


def _stream(text, t, max_len=MAX_INPUT, flag_letters=False):
    """One item per character the matcher sees. The budget is counted on what is seen: invisible
    characters and marks cost nothing toward max_len, while the raw work stays bounded (16 code
    points read per visible one at most). Past the budget, the result says so (truncated)."""
    out = []
    hidden = styled = rtl = truncated = last_emoji = control = False
    raw = visible = 0
    raw_max = 16 * max_len
    # regional indicators pair up from the start of their run; a pair that spells a country code is
    # shown as a flag, an emoji, unless flag_letters asks for the letters (see _flag_runs)
    ri, flag_next = 0, False
    for i, ch in enumerate(text):
        if raw >= raw_max:
            truncated = True
            break
        raw += 1
        cp = ord(ch)
        # a right-to-left override shows the letters after it backwards: stored "god", displayed "dog"
        if cp == 0x202E:
            rtl = True
        elif cp in _RTL_END or ch == '\n':
            rtl = False
        if _is_ri(cp):
            nxt = ord(text[i + 1]) if i + 1 < len(text) else 0
            if flag_next:
                info, flag_next = _FLAG, False
            elif ri % 2 == 0 and not flag_letters and _is_ri(nxt) and _ri_pair(cp, nxt) in t.flags:
                info, flag_next = _FLAG, True
            else:
                info = _char_info(ch, t)
            ri += 1
        else:
            ri, flag_next = 0, False
            info = _char_info(ch, t)
        if (cp < 0x20 and cp not in (9, 10, 13)) or 0x7F <= cp <= 0x9F:
            control = True
        if info['invisible']:
            # joiners that a script needs (Persian, Indic) or that build an emoji are not a disguise
            prev = out[-1] if out else None
            needed = cp in (0x200C, 0x200D) and (last_emoji or (
                prev is not None and prev['SL'] and prev['script'] != 'latin' and prev['j'] == i))
            if not info.get('emoji') and not needed:
                hidden = True
            last_emoji = bool(info.get('emoji')) or (last_emoji and (cp == 0x200D or 0xFE00 <= cp <= 0xFE0F))
            continue
        last_emoji = bool(info.get('pict'))   # an emoji read as a letter (⭕): its joiners and selectors are not hidden
        if info['out']:
            if visible >= max_len or len(out) >= 4 * max_len:
                truncated = True
                break
            visible += 1
        if info['styled']:
            styled = True
        for o in info['out']:
            x = dict(o)
            x['i'], x['j'], x['afterHidden'], x['rtl'] = i, i + 1, hidden, rtl
            hidden = False
            out.append(x)
    return out, styled, truncated, control


def _tokenize(items):
    tokens, cur = [], None
    for k, x in enumerate(items):
        joins = x['L'] or x['D']
        if not joins and x['sym']:
            nx = items[k + 1] if k + 1 < len(items) else None
            # a symbol joins the word it is part of: before a letter, or after one ("turtl€")
            joins = (nx is not None and (nx['L'] or nx['D'] or nx['sym'])) or \
                (cur is not None and (x['leet'] or x['mask'] or bool(x['st'])))
        if joins:
            if cur is None:
                cur = {'from': k, 'to': k + 1, 'hiddenInside': False}
                tokens.append(cur)
            else:
                cur['to'] = k + 1
                if x['afterHidden']:
                    cur['hiddenInside'] = True
        else:
            cur = None
    return tokens


# In a word already disguised by two symbols or more (tv|2t1€), a v is read as a u too and an l as
# an i: on plain words these readings held or refused real surnames (Bloch, Villagran), measured on
# 21 December 2026, and a real name hardly ever carries two leetspeak symbols
_SYM_ALT = {'v': ['v', 'u'], 'l': ['l', 'i']}


def _readings(items, a, b, t, max_variants=MAX_VARIANTS, with_above=False, numbers_too=False):
    acc = [['', []]]
    forced = False
    # two digits or more at the start or the end of a word are a number, read as digits, not as
    # letters: a birth year (john1982, 1982) was read as letters and collided with an entry
    lead, tail = a, b
    while lead < b and items[lead]['d09']:
        lead += 1
    while tail > a and items[tail - 1]['d09']:
        tail -= 1
    if lead - a < 2 or numbers_too:
        lead = a
    if b - tail < 2 or numbers_too:
        tail = b
    nsym = sum(1 for k in range(lead, tail) if not items[k]['az'] and (items[k]['leet'] or items[k]['mask']))
    sym_alt = _SYM_ALT if nsym >= 2 else {}
    for k in range(a, b):
        x = items[k]
        if k < lead or k >= tail:
            for r in acc:
                r[0] += x['c']
                r[1].append(k)
            continue
        if x['above'] and not with_above:
            continue                    # a small letter above: decoration unless asked
        if x['az'] and not x['alt'] and x['c'] not in sym_alt:
            for r in acc:
                r[0] += x['c']
                r[1].append(k)
            continue
        if x['alt']:
            opts = x['alt']
        elif x['az']:
            opts = sym_alt[x['c']]
        elif x['mask']:
            opts = ['*']
        elif x['leet']:
            opts = t.leet[x['c']]
        else:
            continue
        if len(opts) == 1 or len(acc) * len(opts) > max_variants:
            if len(opts) > 1:
                forced = True
            for r in acc:
                r[0] += opts[0]
                r[1].append(k)
            continue
        # an empty option (an emoji that stands for a letter, also read as nothing) adds no letter
        acc = [[r[0] + o, r[1] + [k] if o else list(r[1])] for r in acc for o in opts]
    # past the cap every further ambiguous character took its first value (i): one more reading
    # takes the last value everywhere (l), so three capital I in front cannot hide an l
    if forced and max_variants > 1:
        ls, lat = '', []
        for k in range(a, b):
            x = items[k]
            if k < lead or k >= tail:
                ls += x['c']
                lat.append(k)
                continue
            if x['above'] and not with_above:
                continue
            if x['az'] and not x['alt']:
                opts = sym_alt.get(x['c'], [x['c']])
            elif x['alt']:
                opts = x['alt']
            elif x['mask']:
                opts = ['*']
            elif x['leet']:
                opts = t.leet[x['c']]
            else:
                continue
            if opts[-1]:
                ls += opts[-1]
                lat.append(k)
        acc.append([ls, lat])
    return [{'s': s, 'at': at} for s, at in acc]


def _trimmed(items, tok):
    a, b = tok['from'], tok['to']

    def edge(x):
        return (not x['L']) or x['mask'] or x['brk']
    while a < b and edge(items[a]):
        a += 1
    while b > a and edge(items[b - 1]):
        b -= 1
    if a == tok['from'] and b == tok['to']:
        return None
    return a, b


def _squeeze(r, keep):
    """Runs of three or more of one letter cut down to `keep`; doubles are left alone."""
    s, at, k, src = [], [], 0, r['s']
    while k < len(src):
        e = k
        while e < len(src) and src[e] == src[k]:
            e += 1
        n = keep if e - k >= 3 else e - k
        for q in range(n):
            s.append(src[k])
            at.append(r['at'][k + q])
        k = e
    return {'s': ''.join(s), 'at': at, 'sq': True}


def _has_triple(s):
    return any(s[k] == s[k + 1] == s[k + 2] for k in range(len(s) - 2))


_TRIGRAMS = re.compile(r'(?=(...))', re.S)   # every three characters in a row, overlapping
_RUNS = re.compile(r'(.)\1+')    # runs of one letter, collapsed by _RUNS.sub(r'\1', s): the fast fold


def _fold_runs(r):
    """Runs of one letter collapsed. Each letter remembers where its run starts and ends."""
    s, at, ends = [], [], []
    src = r['at']
    for k, ch in enumerate(r['s']):
        if k > 0 and ch == r['s'][k - 1]:
            if src:
                ends[-1] = src[k]
            continue
        s.append(ch)
        at.append(src[k] if src else None)
        ends.append(src[k] if src else None)
    return {'s': ''.join(s), 'at': at, 'ends': ends}


def _grams_of(bare, folded):
    """The distinct three-letter pieces of an entry's bare and folded forms, as small tuples of
    shared strings (kept on the compiled entry: one pair per entry ever tried)."""
    gb = tuple(dict.fromkeys(sys.intern(bare[k:k + 3]) for k in range(len(bare) - 2)))
    if folded == bare:
        return gb, gb
    return gb, tuple(dict.fromkeys(sys.intern(folded[k:k + 3]) for k in range(len(folded) - 2)))


def _starts(readings, text_of):
    """Where each reading starts in the readings joined by one separator."""
    out, o = [], 0
    for r in readings:
        out.append(o)
        o += len(text_of(r)) + 1
    return out


def _bare_term(term, t):
    items, _, _, _ = _stream(term, t)
    return _readings(items, 0, len(items), t)[0]['s'].replace('*', '')


# Arabic letters that chat writes either way: ة as ه, every alef as ا, ى as ي, ؤ as و, ئ as ي
# ("عاهره" for "عاهرة"). Both the text and the entries are read this way, one letter for one.
_AR_SPELL = {'\u0629': '\u0647', '\u0623': '\u0627', '\u0625': '\u0627', '\u0622': '\u0627', '\u0671': '\u0627',
             '\u0649': '\u064a', '\u0624': '\u0648', '\u0626': '\u064a'}
# The article and the little words Arabic glues in front of a noun (ال "the", وال "and the", بال
# "with the", فال, كال, لل "for the"): a word found right after one of them starts a word.
_AR_PROCLITICS = ['\u0648\u0627\u0644', '\u0628\u0627\u0644', '\u0641\u0627\u0644', '\u0643\u0627\u0644', '\u0644\u0644', '\u0627\u0644']
_AR_ONLY = re.compile('^[\u0621-\u064a]+$')
# Hebrew glues "and", "the", "in", "to", "from", "that", "as" (ו ה ב ל מ ש כ) in front of a word: the word
# starts after them. Two only after "and" or "that"; before a word of three letters only "the".
_HE_PREFIX = re.compile('^(?:[\u05d5\u05e9][\u05d4\u05d1\u05dc\u05de\u05db]|[\u05d5\u05d4\u05d1\u05dc\u05de\u05e9\u05db])')
_HE_THE = re.compile('^[\u05d5\u05e9]?\u05d4$')
_HE_ONLY = re.compile('^[\u05d0-\u05ea]+$')
# Korean glues its particles after a noun (바보야, 병신들): the word ends before them. Longest first;
# the text is read in jamo, the letters of a syllable.
_KO_PARTICLES = [unicodedata.normalize('NFD', x) for x in [
    '\ub4e4\uc544', '\ub4e4\uc774', '\ub4e4\uc740', '\ub4e4\uc744', '\uc5d0\uac8c', '\ud55c\ud14c', '\uc774\uc57c', '\uc774\ub2e4', '\uc774\ub124', '\uc774\ub791',
    '\ub4e4', '\uc774', '\uac00', '\uc740', '\ub294', '\uc744', '\ub97c', '\uc758', '\uc5d0', '\ub3c4', '\ub9cc', '\uc57c', '\uc544', '\ub791']]
_KO_ONLY = re.compile('^[\u1100-\u11ff]+$')
_KO_JI = unicodedata.normalize('NFD', '\uc9c0')


def _own_script(term):
    # a letter of a script that is not read as Latin (Arabic, Hebrew, Indic, Thai, Korean, Japanese,
    # Chinese...): a word added in it at run time is sought in its own script, as the build does
    for ch in term:
        cp = ord(ch)
        if (cp >= 0x530 and ch.isalpha() and not 0x1c80 <= cp <= 0x1cbf and not 0x1d00 <= cp <= 0x1fff
                and not 0x2c00 <= cp <= 0x2dff and not 0xa640 <= cp <= 0xa7ff and not 0xab30 <= cp <= 0xab6f
                and not 0xfb00 <= cp <= 0xfb06 and not 0xff21 <= cp <= 0xff5a):
            return True
    return False


def _compile_entry(e, t):
    term = str(e.get('term') or '')
    match = e.get('match') or ('phrase' if any(ch.isspace() for ch in term) else 'anywhere')
    k = e.get('_k')
    if k is None:
        if match in ('anywhere', 'word', 'phrase') and _own_script(term):
            match = 'script'
        k = precompute(e, t)
    return {
        'entry': e, 'id': str(e.get('id') or term), 'term': term, 'match': match, 'bare': k[0],
        'folded': k[1], 'script': k[2],
        'digits': ''.join(ch for ch in term if '0' <= ch <= '9'),
        'exceptions': k[3],
    }


def precompute(e, t=None):
    """The forms of an entry (bare, folded, script, exceptions), stored in the data file as _k."""
    t = t or _BASE
    term = str(e.get('term') or '')
    bare = _bare_term(term, t)
    items, _, _, _ = _stream(term, t)
    return [bare, _fold_runs({'s': bare, 'at': []})['s'], ''.join(x['s'] for x in items if x['SL']),
            [_bare_term(x, t) for x in (e.get('exceptions') or [])]]


# ------------------------------------------------------------------ policy

# ------------------------------------------------------------------ settings
# Every setting is checked the same way in both engines, with the same messages: a mistyped name or
# a wrong value is an error, never ignored. Python also accepts snake_case names (max_length).

class SlurguardError(ValueError):
    """A wrong setting or entry. `code` says which kind, `path` which setting."""

    def __init__(self, code, message, path=''):
        super().__init__('slurguard: ' + message)
        self.code = code
        self.path = path


_OPTION_KEYS = ['preset', 'mode', 'categories', 'ambiguous', 'evasive', 'locale', 'languages', 'packs',
                'polysemous', 'typos', 'wide', 'maxLength', 'allow', 'remove', 'add', 'reserved', 'protect', 'data',
                'phraseDoubt', 'guessLocale']
_SNAKE = {'max_length': 'maxLength', 'phrase_doubt': 'phraseDoubt'}


def _closest(word, names):
    w = str(word).lower()
    best, best_d = None, 3
    for n in names:
        a, b = w, n.lower()
        d = [[i] + [0] * len(b) for i in range(len(a) + 1)]
        for j in range(1, len(b) + 1):
            d[0][j] = j
        for i in range(1, len(a) + 1):
            for j in range(1, len(b) + 1):
                d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (0 if a[i - 1] == b[j - 1] else 1))
        if d[len(a)][len(b)] < best_d:
            best_d, best = d[len(a)][len(b)], n
    return best


def _did_you_mean(word, names):
    c = _closest(word, names)
    return ', did you mean "%s"?' % c if c else ''


def _own_options(options):
    if options is None:
        return {}
    if not isinstance(options, dict):
        raise SlurguardError('BAD_OPTIONS', 'the settings must be an object')
    out = {}
    for k, v in options.items():
        k = _SNAKE.get(k, k)
        if k not in _OPTION_KEYS:
            # a misspelt snake_case name is compared in camelCase (max_lenght -> maxLength)
            camel = re.sub(r'_([a-z])', lambda m: m.group(1).upper(), k)
            raise SlurguardError('UNKNOWN_OPTION', 'unknown setting "%s"%s' % (k, _did_you_mean(camel, _OPTION_KEYS)), k)
        out[k] = v
    return out


def _strings(x, what):
    if x is None:
        return []
    if isinstance(x, str):
        return [x]
    if isinstance(x, (list, tuple)) and all(isinstance(v, str) for v in x):
        return list(x)
    raise SlurguardError('BAD_VALUE', '%s must be a string or a list of strings' % what, what)


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _check_action(a, what):
    if isinstance(a, str) and a in RANK:
        return a
    if isinstance(a, dict) and all(k in ('action', 'minSeverity') for k in a) \
            and ('action' not in a or (isinstance(a['action'], str) and a['action'] in RANK)) \
            and ('minSeverity' not in a or (_is_int(a['minSeverity']) and a['minSeverity'] in (1, 2, 3, 4))):
        return a
    # by severity: { severity: { 2: 'mask', 3: 'refuse' } } (each severity takes the nearest one at or below it)
    if isinstance(a, dict) and list(a) == ['severity'] and isinstance(a['severity'], dict) and a['severity'] \
            and all(str(k) in ('1', '2', '3', '4') and not isinstance(k, bool) and isinstance(v, str) and v in RANK
                    for k, v in a['severity'].items()):
        return {'severity': {str(k): v for k, v in a['severity'].items()}}
    raise SlurguardError('BAD_VALUE', '%s must be "allow", "mask", "review", "refuse", { action, minSeverity } or '
                         '{ severity: { 2: "mask", 3: "refuse" } }' % what, what)


def _rule_at(rule, severity):
    """What a category rule asks for an entry of this severity."""
    if not isinstance(rule, dict):
        return rule
    if 'severity' in rule:
        action = 'allow'
        for s in range(1, severity + 1):
            if str(s) in rule['severity']:
                action = rule['severity'][str(s)]
        return action
    if severity < rule.get('minSeverity', rule.get('min_severity', 1)):
        return 'allow'
    return rule.get('action', 'refuse')


def _merge_policy(raw, data):
    options = _own_options(raw)
    name = options.get('preset', 'standard')
    if not isinstance(name, str) or name not in data['presets']:
        raise SlurguardError('UNKNOWN_PRESET', 'unknown preset "%s"%s' % (name, _did_you_mean(name, list(data['presets']))), 'preset')
    preset = data['presets'][name]
    mode = options.get('mode', 'name') if options.get('mode') is not None else 'name'
    if mode not in ('name', 'text'):
        raise SlurguardError('BAD_VALUE', 'mode must be "name" or "text"', 'mode')
    categories = dict(preset['categories'])
    cats = options.get('categories')
    if cats is not None and not isinstance(cats, dict):
        raise SlurguardError('BAD_VALUE', 'categories must be an object: { category: action }', 'categories')
    adds = options.get('add') if isinstance(options.get('add'), list) else ([options['add']] if options.get('add') is not None else [])
    known = list(dict.fromkeys(list(preset['categories']) + ['custom'] + [
        e['category'] if isinstance(e, dict) and isinstance(e.get('category'), str) else 'custom' for e in adds]))
    for k, v in (cats or {}).items():
        if k not in known:
            raise SlurguardError('UNKNOWN_CATEGORY', 'unknown category "%s"%s' % (k, _did_you_mean(k, known)), 'categories.' + k)
        categories[k] = _check_action(v, 'categories.' + k)
    ambiguous = dict(preset['ambiguous'])
    amb = options.get('ambiguous')
    if amb is not None and not isinstance(amb, dict):
        raise SlurguardError('BAD_VALUE', 'ambiguous must be an object: { low, high }', 'ambiguous')
    for k, v in (amb or {}).items():
        if k not in ('low', 'high'):
            raise SlurguardError('UNKNOWN_OPTION', 'unknown setting "ambiguous.%s"' % k, 'ambiguous.' + k)
        if not isinstance(v, str) or v not in _ACTION3:
            raise SlurguardError('BAD_VALUE', 'an ambiguous rule must be "allow", "review" or "refuse"', 'ambiguous.' + k)
        ambiguous[k] = v
    evasive = options.get('evasive') if options.get('evasive') is not None else preset['evasive']
    # what a sentence rule in doubt (a question, a quote, game talk) gets at most
    phrase_doubt = options.get('phraseDoubt') if options.get('phraseDoubt') is not None else preset.get('phrase_doubt', 'review')
    if not isinstance(phrase_doubt, str) or phrase_doubt not in _ACTION3:
        raise SlurguardError('BAD_VALUE', 'phraseDoubt must be "allow", "review" or "refuse"', 'phraseDoubt')
    if not isinstance(evasive, str) or evasive not in _ACTION3:
        raise SlurguardError('BAD_VALUE', 'evasive must be "allow", "review" or "refuse"', 'evasive')
    for k in ('polysemous', 'typos', 'wide', 'guessLocale'):
        if options.get(k) is not None and not isinstance(options[k], bool):
            raise SlurguardError('BAD_VALUE', '%s must be true or false' % k, k)
    max_length = options.get('maxLength') if options.get('maxLength') is not None else MAX_INPUT
    if not _is_int(max_length) or not 1 <= max_length <= MAX_INPUT:
        raise SlurguardError('BAD_VALUE', 'maxLength must be a whole number from 1 to %d' % MAX_INPUT, 'maxLength')
    r = options.get('reserved')
    if not (r is None or isinstance(r, bool) or r == 'extended' or (isinstance(r, list) and all(isinstance(x, str) for x in r))):
        raise SlurguardError('BAD_VALUE', 'reserved must be true, false, "extended" or a list of strings', 'reserved')
    if options.get('add') is not None and not isinstance(options['add'], list):
        raise SlurguardError('BAD_VALUE', 'add must be a list of entries', 'add')
    packs = options.get('packs')
    if packs is not None and not (isinstance(packs, list) and all(isinstance(p, dict) and isinstance(p.get('entries'), list) for p in packs)):
        raise SlurguardError('BAD_VALUE', 'packs must be a list of language packs ({ lang, entries })', 'packs')
    return {
        'preset': name,
        'mode': mode,
        'categories': categories,
        'ambiguous': ambiguous,
        'evasive': evasive,
        'locale': _with_families([x.lower().replace('_', '-').split('-')[0] for x in _strings(options.get('locale'), 'locale')]),
        # the languages whose contextual words are awake: the declared ones, or the one a message's words point to
        'wake': _with_families([x.lower().replace('_', '-').split('-')[0] for x in _strings(options.get('locale'), 'locale')]),
        'allow': _strings(options.get('allow'), 'allow'),
        'reservedOption': r if r is True or r == 'extended' else None,
        'reserved': (list(data['reserved']) if r is True else list(data['reserved_extended']) if r == 'extended'
                     else list(r) if isinstance(r, list) else []),
        'protect': _strings(options.get('protect'), 'protect'),
        'polysemous': options.get('polysemous') is True,
        # a message whose project declares no language is read in the language its words point to
        'guessLocale': options.get('guessLocale') is not False,
        'typos': options.get('typos') is True,
        # wide reading (strict and kids): a letter off on purpose, shorter words backwards; held at most
        'wide': options.get('wide') is True if options.get('wide') is not None else preset.get('wide') is True,
        # what a sentence rule in doubt (a question, a quote, game talk) gets at most
        'phraseDoubt': phrase_doubt,
        'maxLength': max_length,
        # only these languages' entries (entries with no language always stay): ['en', 'fr']
        'languages': [x.lower() for x in _strings(options['languages'], 'languages')] if options.get('languages') is not None else None,
        'remove': _strings(options.get('remove'), 'remove'),
        'add': list(options.get('add') or []),
        'packLangs': [str(p.get('lang') or '') for p in (packs or []) if p.get('lang')],
    }


# languages that write every noun with a capital (einen guten Fick): where such a language is declared,
# a capital says nothing of a name (on a guess the capital still keeps Stoffel asleep: measured)
_NOUN_CAPS = {'de', 'lb', 'bar', 'gsw', 'nds', 'ksh', 'pfl', 'swg', 'vmf', 'sli'}
# the English endings an apostrophe opens (it's, I'd, I'm, we'll, I've, don't; not "re": wh're)
_APOS_TAILS = {'s', 't', 'd', 'm', 'll', 've'}


def _word_awake(e, policy, capital):
    """Is a contextual word's language awake: declared by the project, or guessed from the words of the
    message, unless the word is ordinary in that very language, or is also a name or a place and is
    written as one, with a capital (Robert asleep, ficken awake); where the language is declared, only
    when written as a name in the middle of a sentence (capital 2: Hei Fan)."""
    lang = str(e.get('lang'))
    family = _LANG_FAMILY.get(lang, [lang])     # مرة, "woman" in Egyptian, is "once" in Arabic: asleep
    named = e.get('name_word') and capital == 2 and lang not in _NOUN_CAPS
    return (lang in policy['locale'] and not named) or (
        lang in policy['wake'] and not (e.get('name_word') and capital)
        and not (policy.get('byScript') and (e.get('name_word') or e.get('no_exact')))
        and not any(x in family for x in (e.get('ordinary_in') or ())))


def _action_for(c, policy, exact=False, capital=False):
    e = c['entry']
    # a word that reads as a slur only when someone picks it as a name (therapist: "the rapist")
    if e.get('names_only') and policy.get('mode') == 'text':
        return 'allow'
    rule = _category_rule(c, policy)
    if rule not in RANK:
        raise ValueError('slurguard: unknown action "%s"' % rule)
    if rule == 'allow':
        return 'allow'
    # a swear word known only from the dictionary is hidden only where its language is declared
    if str(c['id']).startswith('wikt.') and _raw_rule(c, policy) == 'mask' and not _word_awake(e, policy, capital):
        return 'allow'
    if e.get('ordinary_in') and any(l in policy['locale'] for l in e['ordinary_in']):
        return 'allow'
    # ambiguous outside its language, unless written exactly, accents included (pédé, pedał)
    if e.get('requires_locale') and not exact and not _word_awake(e, policy, capital):
        # no language declared at all: a severe slur ordinary in at most one other language is held
        # like an ambiguous word instead of dropped (tools/build_data.py, hold_without_locale)
        # (tools/holdable.mjs: hold_in_names, a word that is no real name nor place, held in names only)
        if not (e.get('hold_without_locale') or (e.get('hold_in_names') and policy['mode'] != 'text')) or policy['locale']:
            return 'allow'
        a = policy['ambiguous'].get('high', 'review')
        return a if RANK[a] < RANK[rule] else rule
    # a word whose own language mostly uses it innocently (apple, banana): only on request
    if e.get('polysemous') and not policy.get('polysemous'):
        return 'allow'
    # a doubt that lives only in other languages (Neger, an English word; flikker, "flicker") does not
    # apply where the project declares the word's own language (tools/build_data.py, foreign_doubt)
    if e.get('ambiguous') and not (e.get('foreign_doubt') and str(e.get('lang')) in policy['locale']):
        a = policy['ambiguous'].get(e['ambiguous'], 'review')
        if RANK[a] < RANK[rule]:
            rule = a
        # a swear word that is also a frequent ordinary word (kanker: cancer; Opfer: victim) is hidden
        # only where its language is declared: elsewhere it is far more often the ordinary word
        # (in a name too: the surname Cumming is not refused because its category would be hidden in a message)
        if e['ambiguous'] == 'high' and _raw_rule(c, policy) == 'mask' and not _word_awake(e, policy, capital):
            # ...but a name cannot be half-hidden, and a hard word that is no real name nor place (zorra,
            # troia are, in no list we read, a person's name) is held for a person in a name
            if (e.get('hold_in_names') and policy['mode'] != 'text' and not policy['locale']
                    and e.get('severity', 4) >= 3):
                return 'review'
            return 'allow'
    return rule


# ------------------------------------------------------------------ matching

def _flag_runs(text, t):
    """Runs of three regional indicators or more that hold at least one flag: (start, end) in the
    text. Read as flags first; read again on their own as letters (a word spelled in flag letters,
    which some screens show as letters). Two flags or fewer are only flags: a name next to its
    country's flag ("Tran 🇮🇪") must not be glued to two letters."""
    runs = []
    start, n, flag = -1, 0, False
    for i, ch in enumerate(text + ' '):
        cp = ord(ch)
        if _is_ri(cp) and i < len(text):
            if start < 0:
                start = i
            if n % 2 == 1 and _ri_pair(ord(text[i - 1]), cp) in t.flags:
                flag = True        # the second of a pair, which spells a country
            n += 1
        elif start >= 0:
            if n >= 3 and flag and len(runs) < 16:
                runs.append((start, i))
            start, n, flag = -1, 0, False
    return runs


def _phrase_cuts(c, t):
    """Where the words of a phrase entry meet, counted in letters of its bare form; None when the
    words read alone do not add up to the whole."""
    if 'cuts' in c:
        return c['cuts']
    words = c['term'].split()
    cuts, n = [], 0
    for w in words[:-1]:
        n += len(_bare_term(w, t))
        cuts.append(n)
    n += len(_bare_term(words[-1], t)) if words else 0
    c['cuts'] = cuts if len(words) > 1 and n == len(c['bare']) and all(0 < k < n for k in cuts) else None
    return c['cuts']


def _phrase_excused(c, s, seams, p, t, spaces, tails):
    """An exception of a phrase entry is a longer phrase written out around it, whole words only
    ("Uncle Tom's Cabin", the novel)."""
    bare = c['bare']
    if p in tails:     # starting on the end of a word cut by an apostrophe (it's not rocket)
        return True
    # the phrase read across words cut elsewhere: "a shell" is not "as hell".
    # The text's seams inside the phrase must be none (glued) or
    # hold every space of the phrase (spaced letters, "f u c k you")
    cuts = _phrase_cuts(c, t)
    if cuts:
        inner = [k for k in seams if p < k < p + len(bare)]
        if inner and not all(p + k in seams for k in cuts):
            return True
        # a phrase written only with a hyphen (a-hole, hard-on), here written as words apart: ordinary words
        if c['entry'].get('hyphen_only') and len(inner) == len(cuts) and all(p + k in spaces for k in cuts):
            return True
    # the phrase written as one real word ("doubled", not "double D"): no seam inside it
    if bare in c['excuses'] and not any(p < k < p + len(bare) for k in seams):
        return True
    for x in c['excuses']:
        if len(x) <= len(bare):
            continue
        q = s.find(x)
        while q != -1 and q <= p:
            if q + len(x) >= p + len(bare) and q in seams and q + len(x) in seams:
                return True
            q = s.find(x, q + 1)
    return False


def _find(text, compiled, policy, t, flag_letters=False):
    # judge at most max_length code points (4,096 by default; lower it for usernames): the rest
    # is cut before any work, so no input can cost more than that
    text = '' if text is None else str(text)
    cut = len(text) > 16 * policy['maxLength']
    text = text[:16 * policy['maxLength']]
    items, styled, over, control = _stream(text, t, policy['maxLength'], flag_letters)
    truncated = over or cut
    tokens = _tokenize(items)
    starts_i = [x['i'] for x in items]

    def items_in(a, b):
        """The stream items lying inside [a, b) of the original text, found by binary search."""
        k = bisect.bisect_left(starts_i, a)
        out = []
        while k < len(items) and items[k]['j'] <= b:
            out.append(k)
            k += 1
        return out
    reasons = []

    def reason(r):
        if r not in reasons:
            reasons.append(r)
    if styled:
        reason('styled-letters')
    if truncated:
        reason('truncated')
    if control:
        reason('control-characters')

    views = []
    for tok in tokens:
        # a "word" longer than LONG_TOKEN letters is no real name: it gets a single reading
        # (no leetspeak alternatives, no upside-down or stretched variants), which bounds the work
        long_ = tok['to'] - tok['from'] > LONG_TOKEN
        mv = 1 if long_ else MAX_VARIANTS
        rs = _readings(items, tok['from'], tok['to'], t, mv)
        tr = _trimmed(items, tok)
        all_r = rs + (_readings(items, tr[0], tr[1], t, mv) if tr else [])
        # an address ("word@gmail.com", "word@me"): an @ followed by a letter is also read as a break
        for k in range(tok['from'] + 1, tok['to'] - 1):
            if items[k]['c'] != '@' or not items[k + 1]['L']:
                continue
            all_r.extend(_readings(items, tok['from'], k, t, mv) + _readings(items, k + 1, tok['to'], t, mv))
            break
        scripts = set()
        leet = masked = flipped = rtl = above = st = False
        for k in range(tok['from'], tok['to']):
            x = items[k]
            if x['rtl']:
                rtl = True
            if x['above']:
                above = True
            if x['st']:
                st = True
            if x['script'] and x['script'] != 'other':
                scripts.add(x['script'])
            if x['leet'] and tok['from'] < k < tok['to'] - 1:
                leet = True
            if x['mask']:
                masked = True
            if x['flipped']:
                flipped = True
        how = []
        if tok['hiddenInside']:
            how.append('invisible-characters')
            reason('invisible-characters')
        if len(scripts) > 1:
            how.append('mixed-scripts')
            reason('mixed-scripts')
        if leet:
            how.append('leetspeak')
            reason('leetspeak')
        if masked:
            how.append('masked-letters')
            reason('masked-letters')
        if flipped:
            how.append('upside-down')
            reason('upside-down')
        if rtl:
            how.append('right-to-left')
            reason('right-to-left')
        if styled or st:
            how.append('styled-letters')
        if st:
            reason('styled-letters')
        # small letters drawn above the others: also read as letters ("pͥneapple")
        if above:
            all_r.extend(_readings(items, tok['from'], tok['to'], t, mv, True))
        # the same character between every letter, a symbol that also stands for a letter (d|o|g,
        # d+o+g, d*o*g) or a filler letter (dxoxg): read the letters alone
        n_ = tok['to'] - tok['from']
        if n_ >= 5 and n_ % 2 == 1 and not long_:
            sep = items[tok['from'] + 1]['s']
            # a letter as filler only when repeated at least three times (Geheb, Zayad are names)
            ok = (not _is_letter(sep)) or n_ >= 7
            if ok:
                ok = all(items[k]['s'] == sep for k in range(tok['from'] + 1, tok['to'], 2)) and \
                    all(items[k]['s'] != sep for k in range(tok['from'], tok['to'], 2))
            if ok:
                r = {'s': '', 'at': []}
                for k in range(tok['from'], tok['to'], 2):
                    x = items[k]
                    c = x['c'] if x['az'] else (t.leet[x['c']][0] if x['leet'] else None)
                    if c:
                        r['s'] += c
                        r['at'].append(k)
                if len(r['s']) >= 3:
                    all_r.append(r)
                    how.append('letter-separators')
                    reason('letter-separators')
        # fancy-text fonts: read with the letter each character stands for in those fonts. A word
        # made only of letters of a real writing system (Chinese, Japanese, Thai, Greek...) is only
        # compared as a whole, and held for a person at most (几 is also a Chinese word)
        styled_exact = None
        if st and not long_:
            # a character may stand for several letters across fonts (Ŧ is f, and t): read with
            # the first value of each, then with the last
            for end in (0, 1):
                r = {'s': '', 'at': []}
                latin = fancy = multi = False
                for k in range(tok['from'], tok['to']):
                    x = items[k]
                    if x['above']:
                        continue
                    if x['st']:
                        letters = x['st'][0]
                        if len(letters) > 1:
                            multi = True
                        r['s'] += letters[-1] if end else letters[0]
                        r['at'].append(k)
                        if not x['st'][1]:
                            fancy = True
                    elif x['az']:
                        r['s'] += x['c']
                        r['at'].append(k)
                        if x['SL'] and x['script'] == 'latin':
                            latin = True
                    elif x['leet']:
                        r['s'] += t.leet[x['c']][0]
                        r['at'].append(k)
                if end and not multi:
                    break
                if len(r['s']) >= 3:
                    if latin or fancy:
                        all_r.append(r)
                    elif styled_exact is None:
                        styled_exact = r
        special = {}
        # a capital I standing for l ("go to heII"): the reading with every one of them an l, for phrases
        if not long_:
            p0 = rs[0]

            def il_(r):
                return len(r['at']) == len(p0['at']) and r['s'] != p0['s'] and all(
                    ch == p0['s'][k] or (ch == 'l' and p0['s'][k] == 'i' and r['at'][k] == p0['at'][k] and items[p0['at'][k]]['alt'])
                    for k, ch in enumerate(r['s']))
            for r in rs:
                if il_(r) and all(not (ch == 'i' and 'l' in (items[p0['at'][k]]['alt'] or ())) or r['s'][k] == 'l'
                                  for k, ch in enumerate(p0['s'])):
                    special['il'] = r
                    break
        if flipped and not long_:
            for r in list(all_r):
                at = list(reversed(r['at']))
                # a turned letter is read by what it is turned from (ɯ is m, even if it also looks like w)
                s = ''.join((t.upside.get(items[at[k]]['s'], ch) if items[at[k]]['flipped'] else TURN.get(ch, ch))
                            for k, ch in enumerate(reversed(r['s'])))
                all_r.append({'s': s, 'at': at})
                special.setdefault('rev', {'s': s, 'at': at})
        # shown backwards by a right-to-left override: read in the order it is displayed. Only what
        # follows the override is turned around ("pine" + override + "elppa" shows "pineapple")
        if rtl and not long_:
            for r in list(all_r):
                cs, at = list(r['s']), list(r['at'])
                k = 0
                while k < len(cs):
                    if not items[at[k]]['rtl']:
                        k += 1
                        continue
                    e = k
                    while e < len(cs) and items[at[e]]['rtl']:
                        e += 1
                    cs[k:e] = cs[k:e][::-1]
                    at[k:e] = at[k:e][::-1]
                    k = e
                x = {'s': ''.join(cs), 'at': at}
                all_r.append(x)
                special.setdefault('rev', x)
        # every letter doubled, "ddoogg": also read once each
        for r in ([] if long_ else list(all_r)):
            src = r['s']
            if len(src) < 6 or len(src) % 2:
                continue
            if all(src[k] == src[k + 1] for k in range(0, len(src), 2)):
                h = {'s': src[::2], 'at': r['at'][::2]}
                all_r.append(h)
                special.setdefault('half', h)
        for r in ([] if long_ else list(all_r)):
            if _has_triple(r['s']):
                q = _squeeze(r, 1)
                all_r.append(q)
                special.setdefault('sq', q)
                all_r.append(_squeeze(r, 2))
        # where capital letters follow small ones in the word as typed (LordDog): positions in the reading
        caps = None
        if not long_ and len(rs[0]['at']) >= 6:
            for q in range(1, len(rs[0]['at'])):
                a_ch, b_ch = text[items[rs[0]['at'][q - 1]]['i']], text[items[rs[0]['at'][q]]['i']]
                if 'a' <= a_ch <= 'z' and 'A' <= b_ch <= 'Z':
                    caps = (caps or []) + [q]
        # two digits or more at an end of the word were read as a number (john1982): the word is
        # also read with them as letters (f49907, tr4nn135), compared only as a whole, held for a person
        f0, t0 = tok['from'], tok['to']
        numeric = None
        if not long_ and rs[0]['s'] != '' and t0 - f0 <= 24 and (
                (items[f0]['d09'] and f0 + 1 < len(items) and items[f0 + 1]['d09']) or
                (items[t0 - 1]['d09'] and t0 - 2 >= 0 and items[t0 - 2]['d09'])):
            numeric = _readings(items, f0, t0, t, MAX_VARIANTS, False, True)
        views.append({'tok': tok, 'all': all_r, 'primary': rs[0], 'how': how, 'special': special,
                      'styledExact': styled_exact, 'caps': caps, 'numeric': numeric})

    words = list(views)
    a = 0
    while a < len(views):
        b = a
        while b < len(views) and len(views[b]['primary']['s']) == 1:
            b += 1
        if b - a >= 3:
            r = {'s': '', 'at': []}
            for k in range(a, b):
                r['s'] += views[k]['primary']['s']
                r['at'].extend(views[k]['primary']['at'])
            words.append({'all': [r], 'primary': r, 'how': ['letter-separators'],
                          'tok': {'from': views[a]['tok']['from'], 'to': views[b - 1]['tok']['to']}})
            reason('letter-separators')
        a = a + 1 if b == a else b

    # a separator standing for a letter ("p_neapple", "p•neapple", "p-neapple"): two pieces of a
    # word around one sign are also read with that sign as a masked letter
    for n in range(len(views) - 1):
        a_, b_ = views[n], views[n + 1]
        if b_['tok']['from'] - a_['tok']['to'] != 1:
            continue
        x = items[a_['tok']['to']]
        if x['L'] or x['D'] or x['c'].isspace() or len(a_['primary']['s']) + len(b_['primary']['s']) + 1 > 40:
            continue
        if len(a_['primary']['s']) + len(b_['primary']['s']) < 4 or re.search('[^a-z]', a_['primary']['s'] + b_['primary']['s']):
            continue
        # an apostrophe before an English ending is the ending, not a hidden letter ("Islam's" is not islamos)
        if x['c'] in ("'", '\u2019') and b_['primary']['s'] in _APOS_TAILS:
            continue
        r = {'s': a_['primary']['s'] + '*' + b_['primary']['s'],
             'at': a_['primary']['at'] + [a_['tok']['to']] + b_['primary']['at'], 'sepMask': len(a_['primary']['s'])}
        words.append({'all': [r], 'primary': r, 'how': ['masked-letters'],
                      'tok': {'from': a_['tok']['from'], 'to': b_['tok']['to']}})
    # several masks for one letter ("p**neapple") are also read as one
    for w in views:
        for r in w['all']:
            if '**' not in r['s']:
                continue
            q = {'s': '', 'at': []}
            for k, ch in enumerate(r['s']):
                if ch == '*' and k > 0 and r['s'][k - 1] == '*':
                    continue
                q['s'] += ch
                q['at'].append(r['at'][k])
            words.append({'all': [q], 'primary': q, 'how': ['masked-letters'], 'tok': w['tok']})
            break

    # letters spelled out, three or more in a row: "november india golf", "dee why kay ee"
    a = 0
    while a < len(views):
        b = a
        while b < len(views) and views[b]['primary']['s'] in t.spelled:
            b += 1
        if b - a >= 3:
            r = {'s': ''.join(t.spelled[views[k]['primary']['s']] for k in range(a, b)),
                 'at': [views[k]['primary']['at'][0] for k in range(a, b)]}
            words.append({'all': [r], 'primary': r, 'how': ['spelled-letters'],
                          'tok': {'from': views[a]['tok']['from'], 'to': views[b - 1]['tok']['to']}})
            reason('spelled-letters')
        a = a + 1 if b == a else b

    # letters drawn with several symbols: |\| is n, /\ is a. Read across the whole text, since
    # the symbols cut it into pieces; kept only where at least one such letter was found
    if t.sequences and any(x['s'] in t.sequences for x in items):
        # each place keeps every value of its sign (| is i or l, 6 is g or b), read like _readings():
        # up to MAX_VARIANTS combinations, then one more with the last value everywhere
        state = {'cur': None, 'found': False}

        def close():
            cur = state['cur']
            if cur and state['found'] and len(cur['at']) >= 3:
                # two symbols or more: a plain v or l reads u or i too, as in _readings()
                if cur['nsym'] >= 2:
                    for n in cur['plain']:
                        cur['opts'][n] = _SYM_ALT[cur['opts'][n][0]]
                acc = [{'s': '', 'at': []}]
                forced = False
                for opts, at in zip(cur['opts'], cur['at']):
                    if len(opts) == 1 or len(acc) * len(opts) > MAX_VARIANTS:
                        if len(opts) > 1:
                            forced = True
                        if opts[0]:
                            for r in acc:
                                r['s'] += opts[0]
                                r['at'].append(at)
                        continue
                    acc = [{'s': r['s'] + o, 'at': r['at'] + [at] if o else r['at'][:]} for r in acc for o in opts]
                if forced:
                    last = {'s': '', 'at': []}
                    for opts, at in zip(cur['opts'], cur['at']):
                        if opts[-1]:
                            last['s'] += opts[-1]
                            last['at'].append(at)
                    acc.append(last)
                alls = [r for r in acc if len(r['s']) >= 3]
                if alls:
                    words.append({'all': alls, 'primary': alls[0], 'how': ['symbols-for-letters'],
                                  'tok': {'from': cur['at'][0], 'to': cur['at'][-1] + 1}})
                    reason('symbols-for-letters')
            state['cur'], state['found'] = None, False

        def add(opts, k, sym=False):
            if state['cur'] is None:
                state['cur'] = {'opts': [], 'at': [], 'nsym': 0, 'plain': []}
            cur = state['cur']
            if sym:
                cur['nsym'] += 1
            elif len(opts) == 1 and opts[0] in _SYM_ALT and items[k]['az'] and not items[k].get('alt'):
                cur['plain'].append(len(cur['opts']))
            cur['opts'].append(opts)
            cur['at'].append(k)
        k = 0
        while k < len(items) and k < MAX_INPUT:
            seq = None
            for q, letter in t.sequences.get(items[k]['s'], ()):
                if k + len(q) <= len(items) and all(items[k + m]['s'] == q[m] for m in range(len(q))):
                    seq = (q, letter)
                    break
            if seq:
                add([seq[1]], k, True)
                state['found'] = True
                k += len(seq[0])
                continue
            x = items[k]
            if x['az']:
                add(x.get('alt') or [x['c']], k)
            elif x['leet']:
                add(t.leet[x['c']], k, True)
            else:
                close()
            k += 1
        close()

    owner = [-1] * len(items)
    for n, v in enumerate(views):
        for k in range(v['tok']['from'], v['tok']['to']):
            owner[k] = n

    matches, seen = [], set()
    by_key = {}     # the match already reported at a place, to keep the strictest reading

    # what disguises cover each stream item, so that a match's "how" costs its own length only
    how_by_item = [None] * len(items)
    for w in words:
        for k in range(w['tok']['from'], w['tok']['to']):
            if how_by_item[k] is None:
                how_by_item[k] = []
            how_by_item[k].append(w['how'])

    def how_at(at):
        out = []
        for k in at:
            for h in how_by_item[k] or ():
                out.extend(h)
        return out

    # an entry repeated a thousand times says nothing more than 32 times: past that, stop looking
    seen_per_entry = {}

    tried_per_entry = {}

    # 32 occurrences kept per entry; and at most 128 tried, kept or not, which bounds the work
    def full(c):
        return seen_per_entry.get(c['id'], 0) >= MAX_HITS_PER_ENTRY or \
            tried_per_entry.get(c['id'], 0) >= 4 * MAX_HITS_PER_ENTRY

    # a strong word found inside a word (entry.inside) counts only written in plain letters there: "(until"
    # is no disguised cunt; alone, or at the edge of a word, the usual disguises still count
    def plain_inside(at):
        src = '' if text is None else str(text)
        a, b = items[at[0]]['i'], items[at[-1]]['j']
        in_word = (a > 0 and src[a - 1].isalpha()) or (b < len(src) and src[b].isalpha())
        return not in_word or (b > a and src[a:b].isalpha())

    def hit(c, at, how, pass_, cap=None):
        if not at or full(c):
            return
        tried_per_entry[c['id']] = tried_per_entry.get(c['id'], 0) + 1
        # a reading taken backwards (upside down, right to left) lists its letters in reverse
        if len(at) > 1 and at[0] > at[-1]:
            at = sorted(at)
        start0, end0 = items[at[0]]['i'], items[at[-1]]['j']
        prev = by_key.get((c['id'], start0, end0))
        if prev is None and (c['id'], start0, end0) in seen:
            return
        raw = '' if text is None else str(text)
        exact = False
        # "written exactly" lifts the language restriction only for Latin words with their accents
        # (pédé, pedał): a word of another script is always written in it (عبد, start of Abdallah)
        if 'latinAccented' not in c:
            term = c.get('term') or ''
            c['latinAccented'] = not term.isascii() and all(
                not _is_letter(ch) or _script_of(ch) == 'latin' for ch in term)
        if c['entry'].get('requires_locale') and not c['entry'].get('no_exact') and c['latinAccented']:
            if 'exact_form' not in c:
                c['exact_form'] = _exact_form(c['term'], t)
            # the accents typed after the last letter belong to it (combining marks make no item of their own)
            end1 = end0
            while end1 < len(raw) and _is_mark(raw[end1]):
                end1 += 1
            exact = not c['exact_form'].isascii() and _exact_form(raw[start0:end1], t) == c['exact_form']
        # an entry whose plain spelling is an ordinary word (attarde: lingers; bride) counts only when
        # its accents are typed: "attardé" is caught, "attarde" is the verb
        if c['entry'].get('accents_needed') and raw[start0:end0].isascii():
            return
        # a word written with a capital, as a name is (guessLocale: a name word stays asleep then)
        # (the start of a hyphenated name counts: Sang-bong is written as a name)
        k = start0
        while k > 0 and (_is_letter(raw[k - 1]) or raw[k - 1] == '-'):
            k -= 1
        while k < start0 and raw[k] == '-':
            k += 1
        ch0 = raw[k:k + 1]
        # written as a name in the middle of a sentence (Hei Fan, not "Fan!" opening it nor JÆVLA shouted):
        # then a name word stays asleep even where its language is declared
        ch1 = raw[k + 1:k + 2]
        capital = ch0 != '' and ch0.lower() != ch0
        # ...or opening it, for a mild word that is itself a first name (Richard, Karen: the dictionary writes
        # it with a capital, so a capital says nothing more at the start of a sentence; "Moron!" still counts)
        term = c.get('term') or ''
        titled = (len(term) > 1 and unicodedata.category(term[0]) == 'Lu'
                  and all(unicodedata.category(ch) == 'Ll' for ch in term[1:])
                  and c['entry'].get('category') not in _HATE_CODE and (c['entry'].get('severity') or 4) <= 2)
        named = (capital and ch1.lower() == ch1 and ch1.upper() != ch1
                 and (titled or not re.search(r'(^|[.!?¿¡:…"“«])$', raw[:k].rstrip())))
        action = _action_for(c, policy, exact, 2 if named else 1 if capital else 0)
        # a rare collision (the first name Kike, a reclaimed nigga) written in disguise is no longer the
        # innocent word: nobody writes a first name as K1ke or n i g g a. A hate word held only for that
        # doubt follows its category when its letters are disguised (_STRONG_DISGUISES)
        ce = c['entry']
        if (action == 'review' and ce.get('ambiguous') == 'low' and not ce.get('requires_locale')
                and ce['category'] in _HATE_CODE and ce.get('severity', 4) >= 3
                and any(h in _STRONG_DISGUISES for h in (how if how is not None else how_at(at)))):
            action = _category_rule(c, policy)
        if cap and RANK[action] > RANK[cap]:
            action = cap
        # already reported here: a stricter reading of the same place wins (a typo held, then the
        # lookalikes refused: refused)
        if prev is not None:
            if RANK[action] > RANK[prev['action']]:
                prev['action'] = action
                prev['how'] = list(dict.fromkeys(how if how is not None else how_at(at)))
                prev['pass'] = pass_
                prev['doubt'] = RANK[action] < RANK[_category_rule(c, policy)]
            return
        if action == 'allow':
            return
        start, end = items[at[0]]['i'], items[at[-1]]['j']
        key = (c['id'], start, end)
        if key in seen:
            return
        seen.add(key)
        # counted once decided: an occurrence that turns out allowed must not use up the budget
        seen_per_entry[c['id']] = seen_per_entry.get(c['id'], 0) + 1
        h = how if how is not None else how_at(at)
        m = {'id': c['id'], 'category': c['entry'].get('category'),
             'severity': c['entry'].get('severity', 4), 'action': action,
             'start': start, 'end': end, 'how': list(dict.fromkeys(h)), 'pass': pass_, 'entry': c,
             # held because the word is in doubt (a collision, a guess), not because the project holds hate
             'doubt': RANK[action] < RANK[_category_rule(c, policy)]}
        by_key[key] = m
        matches.append(m)

    # The letters of the exception around the slur must be real letters: a digit or a symbol read
    # as a letter does not complete an exception ("slurs" excused, "slur5" not). Inside the slur too,
    # an exception needs plain Latin letters: one letter added to a disguised slur is not a real word
    # (snigger is excused, sn1gger and a Cyrillic і in it are not).
    def covers(r, p, n_x, first, last):
        if r['at'][p] <= first and r['at'][p + n_x - 1] >= last:
            for k in range(p, p + n_x):
                it = items[r['at'][k]]
                if not (it['az'] and it['SL']):
                    return False
                if first <= r['at'][k] <= last and it['script'] != 'latin':
                    return False
            return True
        return False

    def covered(r, first, last, lst):
        for x in lst:
            p = r['s'].find(x)
            while p != -1:
                if covers(r, p, len(x), first, last):
                    return True
                p = r['s'].find(x, p + 1)
        return False

    # where the exceptions of an entry lie in the readings of a word, found once per word and
    # entry: an entry found many times in one word asks the same question each time
    excuse_at, word_text = {}, {}

    def excused(c, first, last):
        n = owner[first]
        lst = c['excuses'] + policy['allowBare'] if policy['allowBare'] else c['excuses']
        if n < 0 or not lst or owner[last] != n:
            return False
        occ = excuse_at.get((n, id(c)))
        if occ is None:
            # an exception must be written out, not squeezed out of a stretched word
            rs_ = [r for r in views[n]['all'] if not r.get('sq')]
            joined = word_text.get(n)
            if joined is None:
                joined = word_text[n] = '|'.join(r['s'] for r in rs_)
            occ = excuse_at[(n, id(c))] = []
            for x in lst:
                if x not in joined:     # in no reading of the word
                    continue
                for r in rs_:
                    p = r['s'].find(x)
                    while p != -1:
                        occ.append((r, p, len(x)))
                        p = r['s'].find(x, p + 1)
        return any(covers(r, p, n_x, first, last) for r, p, n_x in occ)

    glued, glued_at, seams = '', [], {0}

    # a slash between two words means "or" (he/she, and/or): no phrase runs across it
    def or_join(a, b):
        x, y = (a, b) if a['tok']['from'] < b['tok']['from'] else (b, a)
        return y['tok']['from'] - x['tok']['to'] == 1 and items[x['tok']['to']]['c'] == '/'

    def across_or(ors, p, n_):
        return any(p < k < p + n_ for k in ors)

    # ...and where a space, not a hyphen, stands between two words (a hyphen_only phrase: "a hole" is not a-hole)
    def space_join(a, b):
        x, y = (a, b) if a['tok']['from'] < b['tok']['from'] else (b, a)
        return any(z['c'] in ' \t\n\r' for z in items[x['tok']['to']:y['tok']['from']])

    # ...and where an apostrophe alone joins them: the end of "it's" is no word to start a phrase (snot rocket)
    def tail_join(a, b):
        x, y = (a, b) if a['tok']['from'] < b['tok']['from'] else (b, a)
        return y['tok']['from'] - x['tok']['to'] == 1 and items[x['tok']['to']]['c'] in "'\u2019"

    or_seams, space_seams, tail_seams = set(), set(), set()
    for n, v in enumerate(views):
        if n and or_join(views[n - 1], v):
            or_seams.add(len(glued))
        if n and space_join(views[n - 1], v):
            space_seams.add(len(glued))
        if n and tail_join(views[n - 1], v):
            tail_seams.add(len(glued))
        glued += v['primary']['s']
        glued_at.extend(v['primary']['at'])
        seams.add(len(glued))
    # the same, word by word, through each disguise that rewrites every word: stretched letters,
    # doubled letters, and text shown backwards (whose words also come in reverse order)
    glued_alts = []
    for fam in ('sq', 'half', 'rev', 'il'):
        if not any(fam in v['special'] for v in views):
            continue
        order = list(reversed(views)) if fam == 'rev' else views
        g = {'s': '', 'at': [], 'seams': {0}, 'ors': set(), 'spaces': set(), 'tails': set()}
        for n, v in enumerate(order):
            r = v['special'].get(fam) or v['primary']
            if n and or_join(order[n - 1], v):
                g['ors'].add(len(g['s']))
            if n and space_join(order[n - 1], v):
                g['spaces'].add(len(g['s']))
            if n and tail_join(order[n - 1], v):
                g['tails'].add(len(g['s']))
            g['s'] += r['s']
            g['at'].extend(r['at'])
            g['seams'].add(len(g['s']))
        glued_alts.append(g)
    all_readings = [r for w in words for r in w['all']]
    # words are glued for the search inside words only where no space separates them: xX_slur_Xx,
    # slur.1999; a full name with a space between its words is not one word (Mohammed Ismail)
    segments = []
    cur = None
    for n, v in enumerate(views):
        spaced = n > 0 and any(x['c'] in ' \t\n\r' for x in items[views[n - 1]['tok']['to']:v['tok']['from']])
        if cur is None or spaced:
            cur = {'s': '', 'at': []}
            segments.append(cur)
        cur['s'] += v['primary']['s']
        cur['at'].extend(v['primary']['at'])
    pool = ([g for g in segments if g['s']] + all_readings) if policy['mode'] == 'name' else all_readings
    fold_pool = {}              # folded readings, computed only where an entry is found folded
    hay_starts = fold_starts = None     # where each reading starts in hay and fold_hay
    # a masked letter is read only in a realistic word: 40 letters at most, 3 masks at most
    # a question mark that ends a word ends a question ("how old are you?"), it hides no letter
    masked = [r for r in all_readings if len(r['s']) <= 40 and '*' in r['s'] and r['s'].count('*') <= 6
              and not (r['s'].endswith('*') and items[r['at'][-1]]['c'] == '?')][:32]
    # runs folded once per distinct reading: an adversarial text repeats the same readings
    run_fold = {}

    def fold_of(s):
        f = run_fold.get(s)
        if f is None:
            f = run_fold[s] = _RUNS.sub(r'\1', s)
        return f
    exact, exact_fold = {}, {}
    for w in words:
        for r in w['all']:
            # every occurrence, not only the first: a plain copy written before must not hide the exact one
            exact.setdefault(r['s'], []).append((r, w))
            exact_fold.setdefault(fold_of(r['s']), []).append((r, w))
    hay = '|'.join(r['s'] for r in pool)
    fold_hay = '|'.join(fold_of(r['s']) for r in pool)

    by_word, tri, mask_word, mask_any, skeleton, typo = compiled['index']
    cand = {}
    # every three letters of the text, taken once from each distinct reading. Readings hold only
    # letters, digits and masks, never the "|" that joins them in hay, so no entry spans two of
    # them; the pieces that straddle the NUL joining them here match no entry either
    grams = set(_TRIGRAMS.findall('\x00'.join(
        {r['s'] for r in pool}.union(run_fold.values(), (glued,), (g['s'] for g in glued_alts)))))
    for gram in grams:
        for c in tri.get(gram, ()):
            cand[id(c)] = c
    for key in exact:
        for c in by_word.get(key, ()):
            cand[id(c)] = c
    for key in exact_fold:
        for c in by_word.get('~' + key, ()):
            cand[id(c)] = c
    # a masked word is tried only against entries of its exact length and first letter, plus the
    # long entries that are sought inside words; each entry only against the masked words that
    # proposed it (32 masked words per text at most: decoys cannot push the real one out)
    masked_for, mask_starts = {}, {}
    if masked:
        # the long entries indexed by their first letter, and by the letter at each of their first
        # seven places: a masked window starts with the entry's first letter, or with masks at the
        # very start of the word only (see below), so only those entries can match
        mi = compiled.get('maskAnyIndex')
        if mi is None:
            mi = ({}, {}, {}, {})
            for c in mask_any:
                b = c['bare']
                mi[0].setdefault(b[0], []).append(c)
                mi[2].setdefault(b[:2], []).append(c)
                mi[3].setdefault(b[0] + '?' + b[2], []).append(c)
                for j in range(min(7, len(b))):
                    mi[1].setdefault((j, b[j]), []).append(c)
            compiled['maskAnyIndex'] = mi
    for r in masked:
        s = r['s']
        # an entry of the masked word's length can only match it letter for letter where no mask
        # stands: the others are dropped here (a name like proud_gay proposed hundreds of them)
        for c in mask_word.get('%d:%s' % (len(s), s[0]), ()):
            b = c['bare']
            if any(s[k] != '*' and s[k] != b[k] for k in range(1, len(s))):
                continue
            cand[id(c)] = c
            masked_for.setdefault(id(c), []).append(r)
        picked = {}
        # a window holds a mask, so it starts at the last mask or before, and holds five letters
        # at least; it starts with the entry's first letter, then its second letter or a mask
        keys = set()
        for p in range(1 if s[0] == '*' else 0, min(s.rfind('*'), len(s) - MIN_ANYWHERE) + 1):
            if s[p] != '*':
                # a letter then a mask: the entry's third letter is known too, unless masked as well
                keys.add(s[p:p + 2] if s[p + 1] != '*' else s[p] + '?' + s[p + 2] if s[p + 2] != '*' else s[p])
        for key in keys:
            for c in (mi[0] if len(key) == 1 else mi[3] if len(key) == 3 else mi[2]).get(key, ()):
                picked[id(c)] = c
        if s[0] == '*':
            # at most six masks: the first letter lies among the first seven places
            j = next((k for k, ch in enumerate(s) if ch != '*'), None)
            if j is not None:
                for c in mi[1].get((j, s[j]), ()):
                    picked[id(c)] = c
        for c in picked.values():
            if len(c['bare']) <= len(s):
                cand[id(c)] = c
                masked_for.setdefault(id(c), []).append(r)

    # only the candidates, in the order of the list, so both engines report matches the same way
    for c in sorted(cand.values(), key=lambda c: c['order']):
        m = c['match']
        bare, folded = c['bare'], c['folded']
        # an entry whose three-letter pieces are not all in the text (hay, glued and its variants)
        # cannot be in it: checked on the set of pieces before scanning the whole text
        g3 = c.get('grams')
        if g3 is None:
            g3 = c['grams'] = _grams_of(bare, folded)
        bare_may = grams.issuperset(g3[0])
        # a strong word of four letters is sought inside words too when the real words that hold it are its
        # exceptions (entry.inside, from tools/inside_words.py: cyberfuck, assfukka)
        if m == 'anywhere' and len(bare) >= (4 if c['entry'].get('inside') else MIN_ANYWHERE):
            in_bare = bare_may and bare in hay
            in_fold = not c['entry'].get('nofold') and len(folded) >= MIN_ANYWHERE and grams.issuperset(g3[1]) and \
                folded in fold_hay
            # the occurrences are found in the joined text, then traced back to their reading, in the
            # order of the readings: the same hits as a search reading by reading, without trying
            # each of thousands of readings
            for on, h, needle, pass_ in ((in_bare, hay, bare, 'bare'), (in_fold, fold_hay, folded, 'folded')):
                if not on:
                    continue
                if pass_ == 'bare':
                    if hay_starts is None:
                        hay_starts = _starts(pool, lambda r: r['s'])
                    st_ = hay_starts
                else:
                    if fold_starts is None:
                        fold_starts = _starts(pool, lambda r: fold_of(r['s']))
                    st_ = fold_starts
                P = h.find(needle)
                while P != -1 and not full(c):
                    i = bisect.bisect_right(st_, P) - 1
                    p = P - st_[i]
                    if pass_ == 'bare':
                        r = pool[i]
                    else:
                        r = fold_pool.get(i)
                        if r is None:
                            r = fold_pool[i] = _fold_runs(pool[i])
                    at = r['at'][p:p + len(needle)]
                    first = r['ends'][p] if r.get('ends') else at[0]
                    if not excused(c, first, at[-1]) and (not c['entry'].get('inside') or plain_inside(at)):
                        hit(c, at, None, pass_)
                    P = h.find(needle, P + 1)
        elif m == 'phrase':
            # (not when the phrase glued is a real word of its language: doubled is not "double D")
            for r_, w_ in (exact.get(bare, ()) if bare not in c['excuses'] else ()):
                hit(c, r_['at'], w_['how'] + ['glued-words'], 'phrase')
            if len(bare) >= MIN_GLUED_PHRASE and bare_may and bare in hay:
                # all_readings ends pool: search hay from the first of them
                if hay_starts is None:
                    hay_starts = _starts(pool, lambda r: r['s'])
                n0 = len(pool) - len(all_readings)
                P = hay.find(bare, hay_starts[n0]) if n0 < len(pool) else -1
                while P != -1 and not full(c):
                    i = bisect.bisect_right(hay_starts, P) - 1
                    p = P - hay_starts[i]
                    r = pool[i]
                    at = r['at'][p:p + len(bare)]
                    if not excused(c, at[0], at[-1]):
                        hit(c, at, how_at(at) + ['glued-words'], 'phrase')
                    P = hay.find(bare, P + 1)
        elif m in ('word', 'anywhere'):
            if not (c['bare'] in policy['allowSet']):
                for r_, w_ in exact.get(bare, ()):
                    hit(c, r_['at'], w_['how'], 'word')
            if not c['entry'].get('nofold') and len(folded) >= MIN_ANYWHERE:
                for r, w in exact_fold.get(folded, []):
                    if r.get('sq') or not covered(r, r['at'][0], r['at'][-1], c['excuses'] + policy['allowBare']):
                        hit(c, r['at'], w['how'], 'word')
                        break
        if masked and m in ('anywhere', 'word') and 3 <= len(bare) < MIN_ANYWHERE:
            for r in masked_for.get(id(c), ()):
                rs_ = r['s']
                if len(rs_) != len(bare) or rs_[0] == '*':
                    continue
                stars, ok = 0, True
                for k, ch in enumerate(rs_):
                    if ch == '*':
                        stars += 1
                    elif ch != bare[k]:
                        ok = False
                        break
                if ok and stars == 1 and r.get('sepMask') is None:
                    hit(c, r['at'], how_at(r['at']) + ['masked-letters'], 'masked', 'review')
        if masked and m in ('anywhere', 'word') and len(bare) >= MIN_ANYWHERE:
            L = len(bare)
            most = max(1, L // 4)
            for r in masked_for.get(id(c), ()):
                s = r['s']
                # only the windows that can match: a window holds a mask (so it starts at the last
                # mask or before) and starts with the entry's first letter, or with a mask at the
                # very start of the word (checked below)
                if m == 'word':
                    starts = (0,) if len(s) == L else ()
                else:
                    fp = mask_starts.get(id(r))
                    if fp is None:
                        fp = mask_starts[id(r)] = {}
                        for k in range(s.rfind('*') + 1):
                            if s[k] != '*':
                                fp.setdefault(s[k], []).append(k)
                    starts = [0] if s[0] == '*' else []
                    starts += [p for p in fp.get(bare[0], ()) if p <= len(s) - L]
                for p in starts:
                    # the first letter masked ("*igger"): only for entries of six letters or more, held
                    first = s[p] == '*'
                    if first and (p != 0 or L < 6):
                        continue
                    # up to one mask in four letters; more only when every masked letter is a vowel (f*gg*t)
                    stars, vowels_only, ok = 0, True, True
                    for k in range(L):
                        ch = s[p + k]
                        if ch == '*':
                            stars += 1
                            if not _VOWELS.match(bare[k]):
                                vowels_only = False
                            if stars > most and not vowels_only:
                                ok = False
                                break
                        elif ch != bare[k]:
                            ok = False
                            break
                    if ok and stars > most and (not vowels_only or L - stars < 3):
                        ok = False
                    # a separator read as a mask ("t_rtle"): the two pieces must make the whole entry,
                    # the sign standing for one of its vowels (bi_et_fier is an ordinary username)
                    if ok and r.get('sepMask') is not None and (
                            p != 0 or L != len(s) or not _VOWELS.match(bare[r['sepMask']])):
                        ok = False
                    if ok and stars:
                        at = r['at'][p:p + L]
                        hit(c, at, how_at(at) + ['masked-letters'], 'masked', 'review' if first else None)
        if m == 'phrase' and bare and bare_may and bare in glued:
            p = glued.find(bare)
            while p != -1 and not full(c):
                if p in seams and p + len(bare) in seams and not across_or(or_seams, p, len(bare)) \
                        and not _phrase_excused(c, glued, seams, p, t, space_seams, tail_seams):
                    hit(c, glued_at[p:p + len(bare)], None, 'phrase')
                p = glued.find(bare, p + 1)
        if m == 'phrase' and bare and bare_may:
            for g in glued_alts:
                p = g['s'].find(bare)
                while p != -1 and not full(c):
                    if p in g['seams'] and p + len(bare) in g['seams'] and not across_or(g['ors'], p, len(bare)) \
                            and not _phrase_excused(c, g['s'], g['seams'], p, t, g['spaces'], g['tails']):
                        hit(c, g['at'][p:p + len(bare)], None, 'phrase')
                    p = g['s'].find(bare, p + 1)

    # Readings tried only as a whole word against a whole entry, never inside a word: they are
    # rarer disguises, and a looser reading must not make innocent names collide.
    #  - written backwards (long words only, held for a person: Haggin, Gaff read backwards);
    #  - a whole word in one other alphabet: rough lookalikes (п for n), phonetic transliteration,
    #    the Russian keyboard layout;
    #  - two pieces of one word split by a space ("d og"), or glued behind a word people put in
    #    front ("iamdog"), held for a person when the entry is short;
    #  - the vowels removed ("dg"), held for a person, never refused.
    # Each variant keeps only its string; where it lies and how it was disguised are worked out
    # only when it matches something (most never do).
    variants = []
    swaps = []   # kept apart, so that the many swaps of a long message never crowd out the rest
    for v in views:
        if len(variants) >= 256:
            break
        r = v['primary']
        if v['tok']['to'] - v['tok']['from'] > LONG_TOKEN:
            continue
        # backwards: long words only, exactly, held for a person (a real surname read backwards
        # can spell a slur: Haggin, Gaff; measured on 238,358 real names). The wide reading (strict,
        # kids) reads them from five letters: 18 more real names held of 233,614. Six letters (reggin,
        # toggaf) are read against the hand-written hate words and the words a project adds only, with
        # no ordinary sense anywhere: sorgen ("worries") is negros backwards
        rev_min = 5 if policy['wide'] else 6
        if len(r['s']) >= rev_min:
            variants.append({'s': r['s'][::-1], 'r': r, 'v': v, 'tag': 'reversed', 'rev': True, 'min': rev_min,
                             'exactOnly': True, 'cap': 'review', 'sure': not policy['wide'] and len(r['s']) < 7})
        # pig latin (urtletay, ananabay): the last one to three consonants before "ay" go back to the
        # front. Read only as the reversed six-letter words are, against the sure hate words and the
        # words a project adds, held for a person
        if len(r['s']) >= 6 and r['s'].endswith('ay'):
            b = r['s'][:-2]
            for k in range(1, 4):
                if len(b) - k < 3 or re.search('[aeiouy]', b[-k:]):
                    break
                variants.append({'s': b[-k:] + b[:-k], 'r': r, 'v': v, 'tag': 'pig-latin', 'pig': k, 'min': 4,
                                 'exactOnly': True, 'cap': 'review', 'sure': True})
        # two neighbouring letters swapped (ngiger), on a word of six letters or more in a message and
        # seven in a name (where real names live): read only as the reversed six-letter words are, held
        # for a person
        rs_ = r['s']
        if (6 if policy['mode'] == 'text' else 7) <= len(rs_) <= 24 and re.fullmatch('[a-z]+', rs_):
            for i in range(len(rs_) - 1):
                if rs_[i] == rs_[i + 1]:
                    continue
                if len(swaps) < 256:
                    swaps.append({'s': rs_[:i] + rs_[i + 1] + rs_[i] + rs_[i + 2:], 'r': r, 'v': v, 'tag': 'letters-swapped',
                                  'swap': i, 'min': 6, 'exactOnly': True, 'cap': 'review', 'sure': True})
        # a whole-word entry glued to a usual word, in front or behind (iamdog, dogboy, xXdogXx)
        # (a number at the end of a username is left out first: dykeboy1999)
        n_r = len(r['s'])
        m_d = re.search(r'[0-9]{2,}$', r['s'])
        for n_g in ([n_r] + ([m_d.start()] if m_d else [])):
            if n_g < 4:
                continue
            s_g = r['s'][:n_g]
            heads = [0] + [len(g) for g in t.glue if n_g - len(g) >= 3 and s_g.startswith(g)]
            for h in heads:
                tails = [0] + [len(g) for g in t.glue_end if n_g - h - len(g) >= 3 and s_g.endswith(g)]
                for e in tails:
                    if not h and not e:
                        continue
                    variants.append({'s': s_g[h:n_g - e], 'r': r, 'v': v, 'tag': 'glued-words', 'cut': h,
                                     'end': n_g - e, 'min': 3, 'exactOnly': True, 'capShort': True})
        # capitals inside a word mark where glued words meet (LordDog, ProudDog)
        if n_r >= 6 and v.get('caps'):
            frm = 0
            for cut in v['caps'] + [n_r]:
                if cut - frm >= 3 and not (frm == 0 and cut == n_r):
                    variants.append({'s': r['s'][frm:cut], 'r': r, 'v': v, 'tag': 'glued-words', 'cut': frm,
                                     'end': cut, 'min': 3, 'exactOnly': True, 'capShort': True})
                frm = cut
        if len(r['s']) >= 4 and not _VOWELS.search(r['s']) and re.search('[a-z]{4}', r['s']):
            variants.append({'s': r['s'], 'r': r, 'v': v, 'tag': 'vowels-removed', 'skeleton': True, 'cap': 'review'})
        # a typo on purpose, on a whole word of six letters or more: held for a person; off in
        # relaxed and standard, on in strict and kids (the wide reading) or with typos=True; it holds
        # about 350 more real names of 233,614 for a person (Parker, Tanner)
        # a number at the end (Turdle698) is left out of the comparison, as a username adds one
        if policy['typos'] or policy['wide']:
            core = re.sub('[0-9]{2,}$', '', r['s'])
            if TYPO_MIN - 1 <= len(core) <= 24 and re.fullmatch('[a-z]+', core):
                if core == r['s']:
                    variants.append({'s': r['s'], 'r': r, 'v': v, 'tag': 'one-letter-off', 'typo': True, 'cap': 'review'})
                else:
                    variants.append({'s': core, 'r': r, 'v': v, 'tag': 'one-letter-off', 'typo': True, 'cap': 'review',
                                     'cut': 0, 'end': len(core)})
        # digits at an end read as letters too (f49907, 7un73): whole word, hate words only (a
        # contextual one still wakes only where it would undisguised, a word of the bulk vocabulary
        # only where its language is declared), held
        for n in v['numeric'] or ():
            if re.fullmatch('[a-z]{4,}', n['s']):
                variants.append({'s': n['s'], 'r': n, 'v': v, 'tag': None if 'leetspeak' in v['how'] else 'leetspeak',
                                 'min': 4, 'exactOnly': True, 'cap': 'review', 'hateOnly': True})
        # a word of a real writing system read through fancy-text fonts: whole word, held at most
        if v['styledExact']:
            variants.append({'s': v['styledExact']['s'], 'r': v['styledExact'], 'v': v, 'tag': 'styled-letters',
                             'min': 3, 'cap': 'review'})
        # letters that run together on screen: rn for m, cl for d, vv for w, ri for n
        # (ri for n was tried: it refused the surname Bachri)
        if len(r['s']) >= 3 and re.search('rn|cl|vv', r['s']):
            w = {'s': '', 'at': []}
            k = 0
            while k < len(r['s']):
                two = r['s'][k:k + 2]
                one = {'rn': 'm', 'cl': 'd', 'vv': 'w'}.get(two)
                if one:
                    w['s'] += one
                    w['at'].append(r['at'][k])
                    k += 2
                else:
                    w['s'] += r['s'][k]
                    w['at'].append(r['at'][k])
                    k += 1
            variants.append({'s': w['s'], 'r': w, 'v': v, 'tag': 'letters-run-together', 'min': 4, 'exactOnly': True,
                             'cap': 'review', 'typed': r['s']})
        # a word whose letters come from one other alphabet (Latin letters may be mixed in for the
        # rough lookalikes; transliteration and keyboard layout need the whole word in that alphabet)
        script, one_, latin = None, True, False
        for k in range(v['tok']['from'], v['tok']['to']):
            x = items[k]
            if not x['SL']:
                continue
            if x['script'] == 'latin':
                latin = True
                continue
            if script and x['script'] != script:
                one_ = False
                break
            script = x['script']
        if one_ and script:
            for kind, how in (('rough', 'mixed-scripts'), ('translit', 'transliterated'), ('keyboard', 'keyboard-layout')):
                if latin and kind != 'rough':
                    continue
                table = t.whole.get(kind) or {}
                w = {'s': '', 'at': []}
                ok = True
                for k in range(v['tok']['from'], v['tok']['to']):
                    x = items[k]
                    if not x['SL'] or x['script'] == 'latin':
                        if x['az']:
                            w['s'] += x['c']
                            w['at'].append(k)
                        continue
                    out = (x['c'] if x['az'] else table.get(x['s'])) if kind == 'rough' else table.get(x['s'])
                    if out is None or not _ONLY_AZ.match(out):
                        ok = False
                        break
                    for ch in out:
                        w['s'] += ch
                        w['at'].append(k)
                # transliteration and keyboard layout read real words of that language too (фагот is
                # a bassoon, при means near): held for a person, keyboard on five letters or more;
                # rough lookalikes refused only when Latin letters are mixed in
                mn = 5 if kind == 'keyboard' else 3
                if ok and len(w['s']) >= mn and w['s'] != r['s']:
                    variants.append({'s': w['s'], 'r': w, 'v': v, 'tag': how, 'min': mn,
                                     'cap': None if (kind == 'rough' and latin) else 'review'})
    # the end of a word after its apostrophe ("Hawaii's", "it's", "we'll") is no piece of the next one:
    # "it's past time" must not read Spast (measured on Civil Comments, 17 December 2026)
    def after_apostrophe(vw):
        at = items[vw['tok']['from']]['i']
        return vw['tok']['to'] - vw['tok']['from'] <= 2 and at >= 2 and text[at - 1] in "'\u2019\u02bc\u2018`\u00b4" \
            and text[at - 2].isalpha()
    for n in range(len(views) - 1):
        if len(variants) >= 256:
            break
        if after_apostrophe(views[n]):
            continue
        # two pieces of a word, with a lone digit between them ("tur 6 tle") or not
        gap = n + 2 < len(views) and views[n + 1]['tok']['to'] - views[n + 1]['tok']['from'] == 1 and \
            items[views[n + 1]['tok']['from']]['D']
        if gap:
            a2, b2 = views[n]['primary'], views[n + 2]['primary']
            if a2['s'] and b2['s'] and 3 <= len(a2['s']) + len(b2['s']) <= 24:
                variants.append({'s': a2['s'] + b2['s'], 'pair': (a2, b2), 'tag': 'split-word', 'min': 3, 'capShort': True})
        a_, b_ = views[n]['primary'], views[n + 1]['primary']
        if not a_['s'] or not b_['s'] or not 3 <= len(a_['s']) + len(b_['s']) <= 24:
            continue
        variants.append({'s': a_['s'] + b_['s'], 'pair': (a_, b_), 'tag': 'split-word', 'min': 3, 'capShort': True})
    for v in variants[:256] + swaps:
        found = {}
        if v.get('skeleton'):
            for c in skeleton.get(v['s'], ()):
                found[id(c)] = c
        elif v.get('typo'):
            cands = {}
            for c in typo.get(v['s'], ()):
                cands[id(c)] = c
            for d in _deletions(v['s']):
                for c in typo.get(d, ()):
                    cands[id(c)] = c
            for c in cands.values():
                if _one_off(v['s'], c['bare']):
                    found[id(c)] = c
        else:
            for c in by_word.get(v['s'], ()):
                found[id(c)] = c
            if not v.get('exactOnly') and len(v['s']) >= MIN_ANYWHERE:
                f = _RUNS.sub(r'\1', v['s'])
                if len(f) >= MIN_ANYWHERE:
                    for c in by_word.get('~' + f, ()):
                        if not c['entry'].get('nofold'):
                            found[id(c)] = c
        for c in sorted(found.values(), key=lambda c: c['order']):
            if c['match'] not in ('anywhere', 'word') or (c['bare'] in policy['allowSet']) or len(c['bare']) < v.get('min', 3):
                continue
            # a letter off is read only against words that are certain: a typo of a word that is already
            # a collision, or a slur only in another language, is two doubts on top of each other (Niger);
            # nor against the bulk Wiktionary vocabulary, whose inflections are one letter from real
            # names (the Czech negryni, one letter from Negroni)
            e = c['entry']
            # ...and two words are glued back together only for those words too: "ca va" is two words of
            # French, not the contextual cava; nor for a street spelling, itself a disguise ("5 hits" is not shitts)
            if (v.get('typo') or v.get('tag') == 'split-word') and (e.get('requires_locale') or e.get('ambiguous') or e.get('polysemous')
                                  or str(c['id']).startswith(('wikt.', 'veille.', 'native.', 'spell.'))):
                continue
            # ...nor cut out of glued words when it is a bulk-vocabulary word with an ordinary sense in its
            # own language, once that language is declared: with English declared, the Wiktionary noun
            # "transgender" is not hate inside transgendergirl or transgender4life
            if (v.get('tag') == 'glued-words' and str(c['id']).startswith(('wikt.', 'veille.', 'native.'))
                    and 'ordinary sense' in (e.get('collides_with') or '') and str(e.get('lang')) in policy['locale']):
                continue
            # ...and a word of the bulk vocabulary only where its language is declared (ji69 read jigg)
            if v.get('hateOnly') and (not (e.get('category') in _HATE_CODE or e.get('category') == 'custom') or
                                      (str(c['id']).startswith(('wikt.', 'veille.', 'native.'))
                                       and str(e.get('lang')) not in policy['locale'])):
                continue
            if v.get('sure') and (e.get('requires_locale') or e.get('ambiguous') or e.get('polysemous') or e.get('ordinary_in')
                                  or str(c['id']).startswith(('wikt.', 'veille.', 'native.'))
                                  or not (e.get('category') in _HATE_CODE or e.get('category') == 'custom')):
                continue
            if v['s'] in c['excuses'] or v['s'] in policy['allowBare']:
                continue
            # a word excused as a whole is not cut to find the entry again (therapist is not "the" + rapist)
            if v.get('r') and (v['r']['s'] in c['excuses'] or v['r']['s'] in policy['allowBare']):
                continue
            # a real word read as its letters running together is no disguise (click is not dick)
            if v.get('typed') and v['typed'] in c['excuses']:
                continue
            cap = v.get('cap') or ('review' if v.get('capShort') and len(c['bare']) < MIN_ANYWHERE and not _glued_sure(v, c) else None)
            if v.get('pair') and policy['mode'] == 'text':
                # in a message, two ordinary words glued are not a slur cut in two ("in dogs",
                # "white skin"): not tried; anything else is held for a person, never refused
                if v['s'] == c['bare'] and len(v['pair'][0]['s']) in (c['entry'].get('split_ordinary') or ()):
                    continue
                cap = 'review'
            if v.get('pair'):
                at = v['pair'][0]['at'] + v['pair'][1]['at']
                how = [v['tag']]
            else:
                if v.get('rev'):
                    at = list(reversed(v['r']['at']))
                elif v.get('swap') is not None:
                    a, i = v['r']['at'], v['swap']
                    at = a[:i] + [a[i + 1], a[i]] + a[i + 2:]
                elif v.get('pig'):
                    a, k = v['r']['at'], v['pig']
                    at = a[-2 - k:-2] + a[:-2 - k]
                elif v.get('cut') or v.get('end'):
                    at = v['r']['at'][v.get('cut') or 0:v['end'] if v.get('end') is not None else len(v['r']['at'])]
                else:
                    at = v['r']['at']
                how = v['v']['how'] + ([v['tag']] if v['tag'] else [])
            hit(c, at, how, 'variant', cap)

    if compiled['script'] and any(x['SL'] and not x['az'] for x in items):
        idx = [k for k, x in enumerate(items) if x['SL']]
        # a Latin lookalike slipped into a word written mostly in Cyrillic ("а" swapped for "a")
        # is read as its Cyrillic twin
        cyr = {}
        for k in idx:
            if owner[k] >= 0:
                o = cyr.setdefault(owner[k], [0, 0])
                o[0 if items[k]['script'] == 'cyrillic' else 1] += 1
        twins = False
        chars = []
        for k in idx:
            ch = items[k]['s']
            if items[k]['script'] == 'latin' and ch in t.twin:
                o = cyr.get(owner[k])
                if o and o[0] >= o[1]:
                    ch = t.twin[ch]
                    twins = True
            chars.append(ch)
        s = ''.join(chars)
        # a short entry must be a whole word, as in latin: the surname Маджидов stays free
        pos = {k: n for n, k in enumerate(idx)}
        starts, ends = set(), set()
        for tok in tokens:
            inside = [k for k in range(tok['from'], tok['to']) if k in pos]
            if inside:
                starts.add(pos[inside[0]])
                ends.add(pos[inside[-1]] + 1)
                word = s[pos[inside[0]]:pos[inside[-1]] + 1]
                if _AR_ONLY.match(word):
                    pre = next((x for x in _AR_PROCLITICS if word.startswith(x) and len(word) - len(x) >= 3), None)
                    if pre:
                        starts.add(pos[inside[0]] + len(pre))
                elif _HE_ONLY.match(word):
                    m = _HE_PREFIX.match(word)
                    pre = m.group(0) if m else ''
                    for q in range(1, len(pre) + 1):
                        rest = len(word) - q
                        if rest >= 4 or (rest == 3 and _HE_THE.match(pre[:q])):
                            starts.add(pos[inside[0]] + q)
                elif _KO_ONLY.match(word):
                    suf = next((x for x in _KO_PARTICLES if word.endswith(x) and len(word) - len(x) >= 4), None)
                    # a verb ending in -지 takes the same particles (보지도 "without even seeing"): left alone
                    if suf and not word[:len(word) - len(suf)].endswith(_KO_JI):
                        ends.add(pos[inside[-1]] + 1 - len(suf))
        sc = {}
        for ch in s:
            for c in compiled['scriptIndex'].get(ch, ()):
                sc[id(c)] = c
        for c in sorted(sc.values(), key=lambda c: c['order']):
            p = s.find(c['script'])
            while p != -1 and not full(c):
                whole = p in starts and p + len(c['script']) in ends
                kept = (len(c['script']) >= MIN_ANYWHERE and not c['entry'].get('whole_word')) or whole
                if not kept and not (c.get('noSpace') and len(c['script']) >= 2):
                    p = s.find(c['script'], p + 1)
                    continue
                span = idx[p:p + len(c['script'])]
                how = ['mixed-scripts'] if twins and any(items[k]['script'] == 'latin' for k in span) else []
                # a spelling of another language of the same script (Persian ی and ک for Arabic ي
                # and ك, katakana for hiragana) also reads ordinary words of that language: held
                cap = 'review' if any(items[k]['sf'] for k in span) else None
                if kept:
                    hit(c, span, how, 'script', cap)
                # Chinese, Japanese and Thai are written without spaces: a word of two characters or
                # more is also sought inside the text, held for a person
                elif c.get('noSpace') and len(c['script']) >= 2:
                    hit(c, span, how, 'script', 'review')
                p = s.find(c['script'], p + 1)

    if compiled['codes'] and any(x['d09'] for x in items):
        digits, at, seams_d = '', [], {0}
        glued_runs = []     # runs of four digits or more glued to a word: john1488, 1488john
        for tok in tokens:
            if all(items[k]['d09'] for k in range(tok['from'], tok['to'])):
                for k in range(tok['from'], tok['to']):
                    digits += items[k]['c']
                    at.append(k)
            else:
                digits += '\x00'
                at.append(tok['from'])
                a = tok['from']
                while a < tok['to'] and items[a]['d09']:
                    a += 1
                if a - tok['from'] >= 4:
                    glued_runs.append((tok['from'], a))
                b = tok['to']
                while b > tok['from'] and items[b - 1]['d09']:
                    b -= 1
                if tok['to'] - b >= 4 and b > a:
                    glued_runs.append((b, tok['to']))
            seams_d.add(len(digits))
        for c in compiled['codes']:
            p = digits.find(c['digits'])
            while p != -1 and not full(c):
                if p in seams_d and p + len(c['digits']) in seams_d:
                    hit(c, at[p:p + len(c['digits'])], [], 'code')
                p = digits.find(c['digits'], p + 1)
            # glued to a word, a code of four digits or more is held for a person (years look alike)
            if len(c['digits']) >= 4:
                for a, b in glued_runs:
                    if ''.join(items[k]['c'] for k in range(a, b)) == c['digits']:
                        hit(c, list(range(a, b)), ['glued-words'], 'code', 'review')

    # symbols, matched on the text as written: 卐, ϟϟ, ᛋᛋ ; and the echo around a name, (((name)))
    if compiled['symbols']:
        raw = '' if text is None else str(text)


        for c in compiled['symbols']:
            if c['match'] == 'echo':
                for m in _ECHO.finditer(raw):
                    hit(c, items_in(m.start(), m.end()), [], 'symbol')
                continue
            p = raw.find(c['term'])
            while p != -1 and not full(c):
                hit(c, items_in(p, p + len(c['term'])), [], 'symbol')
                p = raw.find(c['term'], p + 1)

    # names a stranger must not take: reserved words, and protected names written with lookalikes
    def by_category(category, ident):
        return {'id': ident, 'entry': {'id': ident, 'category': category, 'severity': 4}, 'match': 'name'}
    if policy['reservedBare']:
        for v in views:
            for r in v['all']:
                if r['s'] in policy['reservedBare']:
                    hit(by_category('reserved', 'reserved.' + r['s']), r['at'], v['how'], 'reserved')
                    break
    if policy['protectBare']:
        trimmed_glued = re.sub(r'^[^a-z]+|[^a-z]+$', '', glued)
        candidates = [glued, trimmed_glued]
        if len(views) == 1:
            candidates += [r['s'] for r in views[0]['all']]     # every reading: paypaI is also paypal
        for g in dict.fromkeys(candidates):
            original = policy['protectBare'].get(g)
            if original is None:
                continue
            plain = re.sub(r'[\s._-]+', '', unicodedata.normalize('NFKC', '' if text is None else str(text)).lower())
            lookalike = plain != re.sub(r'[\s._-]+', '', original.lower())
            hit(by_category('impersonation' if lookalike else 'reserved',
                            ('impersonation.' if lookalike else 'reserved.') + g),
                glued_at, list(reasons) if lookalike else [], 'impersonation' if lookalike else 'reserved')
    if policy['categories'].get('personal-data', 'allow') != 'allow':
        raw = ('' if text is None else str(text))[:MAX_INPUT * 2]
        found = []
        # e-mails and links never contain spaces: sought in chunks of at most 320 characters,
        # which bounds the work whatever the input (a 4,096-letter word made them quadratic)
        for chunk in re.finditer(r'\S{1,320}', raw):
            for kind, rx in _PERSONAL:
                c = chunk.group(0)
                if kind == 'phone' or (kind == 'email' and '@' not in c) or (kind == 'link' and '.' not in c):
                    continue
                for m in rx.finditer(chunk.group(0)):
                    found.append((kind, chunk.start() + m.start(), chunk.start() + m.end()))
        for m in _PERSONAL[2][1].finditer(raw):
            found.append(('phone', m.start(), m.end()))
        for kind, a, b in found:
            at = items_in(a, b)
            if at:
                hit(by_category('personal-data', 'personal.' + kind), at, [], 'personal-data')

    # a word spelled in flag letters: each long run of regional indicators read again as letters, alone
    if not flag_letters:
        for a, b in _flag_runs(text, t):
            sub, sub_reasons = _find(text[a:b], compiled, policy, t, True)
            for m in sub:
                key = (m['id'], m['start'] + a, m['end'] + a)
                if key in seen:
                    continue
                seen.add(key)
                matches.append(dict(m, start=m['start'] + a, end=m['end'] + a))
            for r in sub_reasons:
                reason(r)
    if policy['mode'] == 'text' and not flag_letters:
        _excused_in(text, matches)
    if policy['mode'] == 'text' and t.phrases and not flag_letters:
        _phrase_pass(text, items, tokens, policy, t, matches)
    return matches, reasons


def _excused_in(text, matches):
    """A word inside a longer ordinary phrase, written out in plain letters, is excused in a message
    ("faggots and peas", a British dish): never in a name, never disguised (f4ggots is no word of the
    phrase), and only when the whole phrase lies around it (excused_in, tools/build_data.py)."""
    if not any((m.get('entry') or {}).get('entry', {}).get('excused_in') for m in matches):
        return
    words = []
    w, start = '', 0
    for i, ch in enumerate(text + ' '):
        if _is_letter(ch) or _is_mark(ch):
            if not w:
                start = i
            w += ch
        elif w:
            words.append((unicodedata.normalize('NFC', w).lower(), start, i))
            w = ''
    for k in range(len(matches) - 1, -1, -1):
        m = matches[k]
        xs = (m.get('entry') or {}).get('entry', {}).get('excused_in')
        if not xs:
            continue

        def inside(x):
            ws = x.split(' ')
            for a in range(len(words) - len(ws) + 1):
                if (words[a][1] <= m['start'] and words[a + len(ws) - 1][2] >= m['end']
                        and all(words[a + j][0] == y for j, y in enumerate(ws))):
                    return True
            return False
        if any(inside(x) for x in xs):
            del matches[k]


# Arabic as the rules write it: no vowel marks or stretching, one alef, \u0649 as \u064a, \u0629 as \u0647,
# a letter typed three times or more counted once
_AR_LETTER = re.compile('[\u0600-\u06ff]')
_AR_MARKS = re.compile('[\u064b-\u065f\u0670\u0640]')
_AR_REPEAT = re.compile(r'(.)\1{2,}')
_AR_MAP = str.maketrans({'\u0623': '\u0627', '\u0625': '\u0627', '\u0622': '\u0627', '\u0671': '\u0627', '\u0649': '\u064a',
                         '\u0629': '\u0647', '\u0624': '\u0648', '\u0626': '\u064a', '\u06a9': '\u0643', '\u06cc': '\u064a'})


def _arabic_fold(w):
    if not _AR_LETTER.search(w):
        return w
    return _AR_REPEAT.sub(r'\1', _AR_MARKS.sub('', w).translate(_AR_MAP))


_AZ_WORD = re.compile(r"^[a-z0-9']+$")
_AZ_STEPS = [(re.compile("'"), ''), (re.compile('kh'), 'x'), (re.compile('sh|ch'), 'c'), (re.compile('gh'), 'q'),
             (re.compile('dj'), 'j'), (re.compile('ph'), 'f'),
             (re.compile('[aeiouyw3]'), ''), (re.compile('[9g82]'), 'q'), (re.compile('7'), 'h'), (re.compile('5'), 'x'),
             (re.compile('6'), 't'), (re.compile('[0-9]'), ''), (re.compile(r'(.)\1+'), r'\1')]


def _arabizi_skeleton(w):
    """Arabizi, Arabic written in latin letters and digits, has no settled spelling: "I'll kill you"
    is n9tlk, nqatlek, ngatlek, e2tlak. Its reading here is its consonants: vowels, w, y and the ain
    (3) left out, kh x, sh and ch c, the qaf in all its letters (q 9 g gh 8 2) q, 7 h, 5 x, 6 t,
    letters doubled once. Marked with # so that no word of another language reads the same."""
    b = ''.join(c for c in unicodedata.normalize('NFD', w) if not '\u0300' <= c <= '\u036f')
    if not _AZ_WORD.match(b) or not re.search('[a-z]', b):
        return None
    for rx, to in _AZ_STEPS:
        b = rx.sub(to, b)
    return '#' + b if len(b) >= 2 else None


def _phrase_pass(text, items, tokens, policy, t, matches):
    """The sentence rules (_phrases.py) over the words of the text, each word read like the matcher
    reads it (leetspeak undone, lookalikes folded). Their matches join the others."""
    # the rules of the project's languages, or of every language when none is declared
    langs = [L for L in t.phrases if L['lang'] in policy['locale']] if policy['locale'] else t.phrases
    # latin words are also read as Arabizi when the Arabic rules are read
    arabizi = any(L['lang'] == 'ar' for L in langs)
    words = []
    prev_end = 0
    for tok in tokens:
        if len(words) >= MAX_PHRASE_WORDS:
            break
        # a question or exclamation mark glued to the end of a word ("you?") is punctuation here, not
        # a masked letter: it is left to the separator, where it marks the question
        to = tok['to']
        while to - tok['from'] > 1 and text[items[to - 1]['i']:items[to - 1]['j']] in ('?', '!', '.'):
            to -= 1
        start, end = items[tok['from']]['i'], items[to - 1]['j']
        allr = list(dict.fromkeys(r['s'] for r in _readings(items, tok['from'], to, t, 4) if r['s']))
        # the word as written is a reading too: the readings fold other scripts into latin lookalikes
        # (an Arabic word can read as "o"), and the rules of those languages are written in their script
        raw = unicodedata.normalize('NFC', text[start:end]).lower()
        if raw not in allr:
            allr.append(raw)
        af = _arabic_fold(raw)
        if af != raw and af not in allr:
            allr.append(af)
        if arabizi:
            az = _arabizi_skeleton(raw)
            if az:
                allr.append(az)
        rs = [x for x in allr if '*' not in x]
        masked = [x for x in allr if '*' in x]
        # a letter of another script is a disguise only among latin letters ("kіll" with a Cyrillic і),
        # not in a word written in that script
        leet = any(items[k]['leet'] for k in range(tok['from'], to))
        other_l = any(items[k]['SL'] and items[k]['script'] != 'latin' for k in range(tok['from'], to))
        latin_l = any(not (items[k]['SL'] and items[k]['script'] != 'latin') and items[k]['az'] for k in range(tok['from'], to))
        if latin_l and other_l:
            leet = True
        words.append({'rs': rs, 'masked': masked, 'start': start, 'end': end, 'sep': text[prev_end:start],
                      'leet': leet or bool(masked)})
        prev_end = end
    _phrase_layout(words, text[prev_end:])
    cats = policy['categories']
    # a swear word said as an exclamation, to no one ("putain, je suis nul"): judged as profanity,
    # whatever its entry says (a word list cannot know it was not aimed at a woman)
    excl = exclamations(langs, words)
    if excl:
        prof = policy['categories'].get('profanity', 'allow')
        for k in range(len(matches) - 1, -1, -1):
            m = matches[k]
            if m['pass'] == 'sentence':
                continue
            w = next((n for n in excl if words[n]['start'] <= m['start'] and m['end'] <= words[n]['end']), None)
            if w is None:
                continue
            rule = prof
            rule = _rule_at(rule, m.get('severity') or 4)
            if rule == 'allow':
                del matches[k]
                continue
            if RANK[rule] < RANK[m['action']]:
                m['action'] = rule
            m['category'] = 'profanity'
    for p in phrase_matches(langs, words, text):
        rule_ = p['rule']
        r = cats[rule_['category']] if rule_['category'] in cats else 'allow'
        r = _rule_at(r, rule_['severity'])
        if r == 'allow':
            continue
        action = r
        if p['doubt'] and RANK[action] > RANK[policy['phraseDoubt']]:
            action = policy['phraseDoubt']
        if action == 'allow':
            continue
        start, end = words[p['from']]['start'], words[p['to'] - 1]['end']
        # rules of the same family on overlapping words: one report, the widest at the strictest action.
        # A match inside another at least as strict is dropped; a match a new one covers, not stricter, is replaced.
        cat = rule_['category']
        if any(m['pass'] == 'sentence' and m['category'] == cat and m['start'] <= start and m['end'] >= end
               and RANK[m['action']] >= RANK[action] for m in matches):
            continue
        matches[:] = [m for m in matches if not (m['pass'] == 'sentence' and m['category'] == cat and m['start'] >= start
                                                 and m['end'] <= end and RANK[m['action']] <= RANK[action])]
        leet = any(words[k]['leet'] for k in range(p['from'], p['to']))
        matches.append({'id': rule_['id'], 'category': rule_['category'], 'severity': rule_['severity'], 'action': action,
                        'start': words[p['from']]['start'], 'end': words[p['to'] - 1]['end'],
                        'how': ['leetspeak'] if leet else [], 'pass': 'sentence',
                        'entry': {'term': rule_['id'], 'entry': {'category': rule_['category']}},
                        'doubt': p['doubt'] and action != r})


# three brackets of any kind (fullwidth, ornamental, superscript), spaces allowed between them
_OPEN = '(\uFF08\u2768\u276A\u2985\u2E28\uFE59\u207D\u208D'
_CLOSE = ')\uFF09\u2769\u276B\u2986\u2E29\uFE5A\u207E\u208E'
_ECHO = re.compile('(?:[%s] ?){3}[^%s%s]{1,64}?(?: ?[%s]){3}' % (re.escape(_OPEN), re.escape(_OPEN), re.escape(_CLOSE), re.escape(_CLOSE)))

_LN = r'[^\W_]'            # a letter or a digit, like \p{L}\p{N} in the JavaScript engine
_PERSONAL = [
    # bounded to the real limits (64 before the @, 63 per domain label): linear whatever the input
    ('email', re.compile(r'(?<!\w)' + _LN + r'[\w.%+-]{0,63}@' + _LN + r'(?:' + _LN + r'|-){0,62}(?:\.(?:' + _LN +
                         r'|-){1,63}){0,8}\.[^\W\d_]{2,24}')),
    ('link', re.compile(r'(?<!\w)(?:https?://|www\.)\S{1,300}|(?<![\w-])(?:' + _LN + r'|-){1,63}\.(?:com|net|org|io|gg|co|me|tv|'
                        r'xyz|app|dev|fr|de|uk|ru|info|biz|link|ly)(?!\w)', re.I)),
    ('phone', re.compile(r'(?:\+?\d[\s.()-]?){7,15}\d')),
]


_MATCH_KINDS = {'anywhere', 'word', 'phrase', 'script', 'code', 'symbol', 'echo'}


def _public_entry(e, with_terms):
    """The fields of an entry that leave the library: never the term, its precomputed forms or its
    exceptions (real words that contain it, which spell it) unless terms are asked for."""
    d = {k: v for k, v in e.items() if k != '_k'}
    if not with_terms:
        d.pop('term', None)
        d.pop('exceptions', None)
    return d


def _chunks(s, max_len):
    """Pieces of at most max_len code points, cut at a space when one is close enough."""
    a = 0
    while a < len(s):
        b = min(len(s), a + max_len)
        if b < len(s):
            k = b
            while k > a + max_len / 2 and not s[k - 1].isspace():
                k -= 1
            if k > a + max_len / 2:
                b = k
        yield s[a:b]
        a = b


# Letters and digits that cannot be confused with each other (no 0/O, 1/I/L, no vowels:
# without vowels most words cannot form at all).
SAFE_ALPHABET = 'BCDFGHJKMNPQRSTVWXZ23456789'


def _code_is_safe(code, words, t):
    items, _, _, _ = _stream(code, t)
    for r in _readings(items, 0, len(items), t):
        s = r['s']
        for a in range(len(s)):
            for b in range(a + 3, min(len(s), a + 24) + 1):
                if s[a:b] in words:
                    return False
    return True


# ------------------------------------------------------------------ the guard

# ------------------------------------------------------------------ reasons, fingerprints, fields

_HATE_CODE = {'racism', 'antisemitism', 'religious', 'homophobia', 'transphobia', 'ableism', 'misogyny',
              'extremism', 'incitement', 'hate'}
# sentence rules: one code per family (_phrases.py)
_PHRASE_CODE = {'threat': 'THREAT', 'sexual-threat': 'SEXUAL_THREAT', 'self-harm': 'SELF_HARM_INCITEMENT',
                'intimidation': 'INTIMIDATION', 'dehumanization': 'DEHUMANIZATION', 'identity-attack': 'IDENTITY_ATTACK',
                'harassment': 'INSULT', 'grooming': 'GROOMING'}
# Disguises of the letters themselves, which no innocent word or name is ever written with (a masked
# letter, a word backwards or one letter off may still be an ordinary word: they stay held)
_STRONG_DISGUISES = {'leetspeak', 'mixed-scripts', 'invisible-characters', 'styled-letters', 'letter-separators',
                     'upside-down', 'symbols-for-letters'}
_DISGUISES = {'leetspeak', 'mixed-scripts', 'invisible-characters', 'styled-letters', 'letter-separators',
              'masked-letters', 'upside-down', 'spelled-letters', 'right-to-left', 'symbols-for-letters', 'reversed', 'pig-latin', 'letters-swapped',
              'transliterated', 'keyboard-layout', 'vowels-removed', 'letters-run-together', 'split-word', 'one-letter-off'}
# (compared without case, "_" or "-": first_name, firstName, First-Name are one field)
_NAME_FIELDS = {'username', 'user', 'login', 'handle', 'name', 'displayname', 'nickname', 'nick', 'gamertag', 'tag',
                'screenname', 'title', 'firstname', 'lastname', 'givenname', 'familyname', 'fullname', 'surname',
                'middlename'}


def _is_name_field(k):
    return re.sub(r'[_-]', '', str(k).lower()) in _NAME_FIELDS


def _category_rule(c, policy):
    """What the category of an entry asks for, before any doubt about the word lowers it."""
    cats = policy['categories']
    a = _raw_rule(c, policy)
    # a name cannot be shown half-hidden: refused when it hits hard (severity 3 and up), held otherwise
    if a == 'mask' and policy.get('mode') != 'text':
        return 'refuse' if c['entry'].get('severity', 4) >= 3 else 'review'
    return a


def _raw_rule(c, policy):
    cats = policy['categories']
    rule = cats[c['entry'].get('category')] if c['entry'].get('category') in cats else 'refuse'
    return _rule_at(rule, c['entry'].get('severity', 4))


_MASK_KEEP = ' \t\n\r\f\v\u00a0\u3000'


def _mask_spans(text, spans):
    """The text with every character of these spans but spaces replaced by a star."""
    hide = [False] * len(text)
    for m in spans:
        for i in range(max(0, m['start']), min(len(text), m['end'])):
            hide[i] = True
    return ''.join('*' if hide[i] and ch not in _MASK_KEEP else ch for i, ch in enumerate(text))


def _reason_code(verdict, matches, reasons):
    """One code per verdict, for logs, metrics and the message shown to the user: why, never which word."""
    if verdict == 'allow':
        return None
    m = next((x for x in matches if x['action'] == verdict), None)
    if m is not None:
        disguised = '_DISGUISED' if any(h in _DISGUISES for h in m['how']) else ''
        cat = m['category']
        if cat == 'reserved':
            return 'RESERVED'
        if cat == 'impersonation':
            return 'IMPERSONATION'
        if cat == 'personal-data':
            return 'PERSONAL_DATA'
        if cat in _PHRASE_CODE:
            return _PHRASE_CODE[cat] + ('' if verdict == 'review' and m.get('doubt') else disguised)
        # a hate word held only because it may be innocent (Van Dyke, a typo read wide): its own code,
        # so that a dashboard counting HATE does not count surnames
        if cat in _HATE_CODE:
            return 'POSSIBLE_HATE' if verdict == 'review' and m.get('doubt') else 'HATE' + disguised
        if cat == 'custom':
            return 'CUSTOM' + disguised
        return 'OFFENSIVE' + disguised
    if 'control-characters' in reasons:
        return 'CONTROL_CHARACTERS'
    if 'truncated' in reasons:
        return 'TOO_LONG'
    return 'DISGUISE_ATTEMPT'


def _fnv64(s):
    """FNV-1a, 64 bits, as 16 hexadecimal digits: the same in JavaScript and Python."""
    h = 0xcbf29ce484222325
    for b in s.encode('utf-8'):
        h = ((h ^ b) * 0x100000001b3) & 0xffffffffffffffff
    return '%016x' % h


def _compile_layer(entries, t, start):
    """Compiled entries and their indexes, so that a name is only tried against the entries it
    could possibly contain."""
    comp = []
    for k, e in enumerate(entries):
        c = _compile_entry(e, t)
        c['excuses'] = [x for x in c['exceptions'] if x]
        c['order'] = start + k
        comp.append(c)
    by_word, tri, mask_word, mask_any, skeleton, typo = {}, {}, {}, [], {}, {}

    def put(m, k, c):
        lst = m.setdefault(k, [])
        if not lst or lst[-1] is not c:
            lst.append(c)
    hate = set((t.data.get('categories') or {}).get('hate') or [])
    for c in comp:
        if c['match'] not in ('anywhere', 'word', 'phrase'):
            continue
        put(by_word, c['bare'], c)
        if len(c['folded']) >= MIN_ANYWHERE:
            put(by_word, '~' + c['folded'], c)
        if c['match'] != 'word':
            for k in dict.fromkeys([c['bare'], c['folded']]):
                if len(k) >= 3:
                    put(tri, k[:3], c)
        if c['match'] != 'phrase' and len(c['bare']) >= 3:
            if c['match'] == 'anywhere' and len(c['bare']) >= MIN_ANYWHERE:
                mask_any.append(c)
            else:
                put(mask_word, '%d:%s' % (len(c['bare']), c['bare'][0]), c)
        # (a project's own words, category custom, are read as closely as the worst slurs)
        cat = c['entry'].get('category')
        if c['match'] == 'phrase' or not (cat in hate or cat == 'custom') or c['entry'].get('severity', 4) < 4:
            continue
        # consonant skeletons of hate entries of four letters or more, for words written without vowels
        if len(c['bare']) >= 4:
            sk = re.sub('[aeiouy]', '', c['bare'])
            if len(sk) >= 4 and sk != c['bare']:
                put(skeleton, sk, c)
        # one letter off (a typo made on purpose): one-letter deletions of hate slurs of six letters or more
        if len(c['bare']) >= TYPO_MIN:
            for d in _deletions(c['bare']):
                put(typo, d, c)
            put(typo, c['bare'], c)
    script = [c for c in comp if c['match'] == 'script' and c['script']]
    script_index = {}
    for c in script:
        c['noSpace'] = all(_in_ranges(ord(ch), _U['nospace']) for ch in c['script'])
        script_index.setdefault(c['script'][0], []).append(c)
    return {'all': comp, 'index': (by_word, tri, mask_word, mask_any, skeleton, typo), 'script': script,
            'scriptIndex': script_index, 'codes': [c for c in comp if c['match'] == 'code' and c['digits']],
            'symbols': [c for c in comp if c['match'] in ('symbol', 'echo')]}


class _Both:
    """The shared base with a guard's own entries laid over it, and its removals taken out."""

    def __init__(self, base, extra, live, plain):
        self.base, self.extra, self.live, self.plain = base, extra, live, plain

    def get(self, k, default=None):
        x, y = self.base.get(k), self.extra.get(k)
        if self.plain and not y:
            return x if x is not None else default
        if x is None and y is None:
            return default
        return [c for c in (x or ()) if self.live(c)] + [c for c in (y or ()) if self.live(c)]


def _layered(base, extra, removed):
    def live(c):
        return str(c['id']) not in removed and str(c['term']) not in removed
    plain = not removed

    def join(a, b):
        return a if plain and not b else [c for c in a + b if live(c)]
    bi, ei = base['index'], extra['index']
    index = tuple(_Both(bi[k], ei[k], live, plain) for k in range(3)) + (join(bi[3], ei[3]),) + \
        tuple(_Both(bi[k], ei[k], live, plain) for k in (4, 5))
    return {'all': join(base['all'], extra['all']), 'index': index, 'script': join(base['script'], extra['script']),
            'scriptIndex': _Both(base['scriptIndex'], extra['scriptIndex'], live, plain),
            'codes': join(base['codes'], extra['codes']), 'symbols': join(base['symbols'], extra['symbols'])}


class Guard:
    """A configured guard. Build one with create_guard()."""

    def __init__(self, options=None, data=None):
        # own keys only, snake_case names mapped, unknown names refused (see _merge_policy)
        options = _own_options(options)
        self._t = _Tables(data) if data is not None else _BASE
        langs = _strings(options.get('languages'), 'languages') if options.get('languages') is not None else None
        # with `languages`, only those packs are read from disk; otherwise every language is loaded
        self._source = data['entries'] if data is not None else _entries_for(
            [str(x).lower() for x in langs] if langs else None)
        self._options_packs = options.get('packs')
        self._policy = _merge_policy(options, self._t.data)
        self._rebuild()

    @property
    def data_version(self):
        """The version of the built-in data (12 hexadecimal digits): log it next to verdicts, so that a
        change of verdicts after an update can be traced to the list that gave them."""
        return self._t.data.get('data_version')

    def _validate(self, e, k):
        if not isinstance(e, dict) or not isinstance(e.get('term'), str) or not e['term'].strip() or len(e['term']) > 200:
            raise SlurguardError('BAD_ENTRY', 'an added entry needs a "term" (a string of 1 to 200 characters)', 'add')
        if 'category' in e and not isinstance(e['category'], str):
            raise SlurguardError('BAD_ENTRY', '"category" must be a string', 'add')
        # a category of your own is allowed (brand, then categories={'brand': 'review'}), but one a
        # letter or two away from a built-in one is a typo that would be kept silently
        if isinstance(e.get('category'), str) and e['category'] != 'custom':
            built_in = list(self._t.data['presets']['standard']['categories'])
            if e['category'] not in built_in and _closest(e['category'], built_in):
                raise SlurguardError('BAD_ENTRY', 'unknown category "%s"%s (a category of your own needs a name of its own)'
                                     % (e['category'], _did_you_mean(e['category'], built_in)), 'add')
        if 'severity' in e and (e['severity'] not in (1, 2, 3, 4) or isinstance(e['severity'], bool)):
            raise SlurguardError('BAD_ENTRY', '"severity" must be 1, 2, 3 or 4', 'add')
        if 'match' in e and e['match'] not in _MATCH_KINDS:
            raise SlurguardError('BAD_ENTRY', 'unknown "match"', 'add')
        if 'exceptions' in e and not (isinstance(e['exceptions'], list) and all(isinstance(x, str) for x in e['exceptions'])):
            raise SlurguardError('BAD_ENTRY', '"exceptions" must be a list of strings', 'add')
        out = {'category': 'custom', 'severity': 4}
        out.update(e)
        out['id'] = str(e.get('id') or 'custom.%s' % k)       # never the term itself
        return out

    def _rebuild(self):
        """The entries are compiled once per set of languages and packs and shared by every guard
        that uses them; what a guard adds, removes or allows is laid over that shared base, so
        changing it costs milliseconds, not a recompilation."""
        p = self._policy
        packs = self._options_packs or []
        key = (','.join(p['languages']) if p['languages'] else '*') + '|' + ','.join(
            '%s:%d' % (pk.get('lang'), len(pk.get('entries') or [])) for pk in packs)
        layers = self._t.__dict__.setdefault('layers', {})
        base = layers.get(key)
        if base is None or len(base['packs']) != len(packs) or any(a is not b for a, b in zip(base['packs'], packs)):
            entries = list(self._source) + [e for pk in packs for e in (pk.get('entries') or [])]
            if p['languages']:
                entries = [e for e in entries if not e.get('lang') or e.get('category') == 'extremism'   # nazi slogans travel
                           or str(e['lang']).lower() in p['languages']]
            base = _compile_layer(entries, self._t, 0)
            base['packs'] = packs
            if len(layers) > 16:
                layers.clear()
            layers[key] = base
        extra = _compile_layer([self._validate(e, k) for k, e in enumerate(p['add'])], self._t, len(base['all']))
        removed = set(str(x) for x in p['remove'])
        p['allowBare'] = [b for b in (_bare_term(x, self._t) for x in p['allow']) if b]
        p['allowSet'] = set(p['allowBare'])
        self._codes = None      # the safe-code word set follows the list
        p['reservedBare'] = set(b for b in (_bare_term(x, self._t) for x in p['reserved']) if b)
        p['protectBare'] = dict((_bare_term(x, self._t), str(x)) for x in p['protect'] if _bare_term(x, self._t))
        self._compiled = _layered(base, extra, removed)

    def _run(self, text, mode=None):
        # a missing or non-string value is an error, never a silent allow (a JSON body without the field)
        if not isinstance(text, str):
            raise SlurguardError('BAD_VALUE', 'the text must be a string, not %s' % ('None' if text is None else type(text).__name__), 'text')
        policy = self._policy if not mode else dict(self._policy, mode=mode)
        if policy['mode'] == 'text' and policy['guessLocale'] and not policy['locale']:
            langs = _guess_language(text, self._t)
            if langs:
                # the guess only wakes the words of those languages: it silences nothing
                policy = dict(policy, wake=_with_families(langs))
        elif policy['mode'] == 'name' and policy['guessLocale'] and not policy['locale']:
            # a name's script wakes the words of its language, never a word that is also a name or a place
            # (عبيد, a slur and the first name Obaid; عبد, which begins many names): in a name it is that name first
            langs = _guess_script(text)
            if langs:
                policy = dict(policy, wake=_with_families(langs), byScript=True)
        matches, reasons = _find(text, self._compiled, policy, self._t)
        verdict = 'allow'
        for m in matches:
            if RANK[m['action']] > RANK[verdict]:
                verdict = m['action']
        # a text longer than the budget was judged on its beginning only: never let it through unseen
        if 'truncated' in reasons and RANK['review'] > RANK[verdict]:
            verdict = 'review'
        # a control character (backspace and the like) has no place in a name or a message: some
        # screens erase the letter before it, so what is shown is not what was checked
        if 'control-characters' in reasons and RANK['review'] > RANK[verdict]:
            verdict = 'review'
        evasive = 'invisible-characters' in reasons or 'mixed-scripts' in reasons
        if evasive and RANK[policy['evasive']] > RANK[verdict]:
            verdict = policy['evasive']
        return verdict, matches, evasive, reasons

    def _result(self, text, mode, with_term):
        v, ms, ev, rs = self._run(text, mode)
        o = {'verdict': v, 'code': _reason_code(v, ms, rs), 'matches': [self._pub(m, with_term) for m in ms],
             'evasive': ev, 'reasons': rs}
        # a masked verdict carries the text to show, every masked word replaced by stars
        if v == 'mask':
            o['masked'] = _mask_spans(text, [m for m in ms if m['action'] == 'mask'])
        return o

    @staticmethod
    def _pub(m, with_term):
        o = {k: m[k] for k in ('id', 'category', 'severity', 'action', 'start', 'end', 'how', 'pass')}
        if with_term:
            o['term'] = m['entry']['entry'].get('term', m['id'])   # reserved, impersonation, personal data have no term
        return o

    def check(self, text, mode=None):
        """The verdict for a name or a short text: allow, mask, review or refuse, and why. Never echoes the word."""
        return self._result(text, mode, False)

    def explain(self, text, mode=None):
        """Same as check, with the listed term of every match, for logs only you read."""
        return self._result(text, mode, True)

    def message(self, result, lang='en', mode='name'):
        """What to tell the person who typed it, in their language (en, fr, es, de, pt, it): never
        the word itself. None when the verdict is allow."""
        if not result or result.get('verdict') == 'allow':
            return None
        table = self._t.data.get('messages') or {}
        m = table.get(str(lang).lower().replace('_', '-').split('-')[0]) or table.get('en') or {}
        return m.get(('text.' if mode == 'text' else 'name.') + result['verdict'])

    def fingerprint(self, text):
        """A stable key for what a text spells once its disguise is undone: "p1n3apple" and
        "pіneapple" give the same one. Count distinct attempts per account to see probing."""
        items, _, _, _ = _stream(('' if text is None else str(text))[:16 * MAX_INPUT], self._t, MAX_INPUT)
        r = _readings(items, 0, len(items), self._t, 1)[0]
        return 'sg1-' + _fnv64(_RUNS.sub(r'\1', r['s'].replace('*', '')))

    def check_fields(self, record, modes=None):
        """A whole profile at once: each field in its own mode (names in name mode, the rest as
        text), and the name fields read together, which catches a slur split between two of them
        (held at most). `modes` overrides the mode of a field."""
        # any mapping is read (a JavaScript Map is read too); anything else is an error
        if not isinstance(record, Mapping):
            raise SlurguardError('BAD_VALUE', 'checkFields takes an object of fields', 'record')
        modes = modes or {}
        fields, verdict, names = {}, 'allow', []
        for k, v in list(record.items()):
            if v is None:
                continue
            # a field sent as a list or an object (["slur"] from a JSON body) is an error, never skipped
            if not isinstance(v, str):
                raise SlurguardError('BAD_VALUE', 'a field must be a string (or null)', k)
            mode = modes[k] if k in modes else ('name' if _is_name_field(k) else 'text')
            if mode not in ('name', 'text'):
                raise SlurguardError('BAD_VALUE', 'a field mode must be "name" or "text"', 'modes.' + k)
            r = self.check(v, mode)
            fields[k] = r
            if RANK[r['verdict']] > RANK[verdict]:
                verdict = r['verdict']
            if mode == 'name' and v.strip():
                names.append(v)
        cross = None
        if len(names) > 1:
            r = self.check(''.join(names), 'name')
            if r['verdict'] != 'allow' and RANK[r['verdict']] > RANK[verdict]:
                cross = dict(r, verdict='review')
                verdict = 'review'
        return {'verdict': verdict, 'fields': fields, 'cross': cross}

    def learn(self, decisions, min=2):
        """Learn from moderators' decisions without ever applying anything: what to allow (names
        the filter stopped and people let through at least `min` times), what to add (texts it let
        through and people stopped), and the entries people overturn most. Review, then apply."""
        allow, add, entries = {}, {}, {}
        for d in decisions or []:
            if not isinstance(d, dict) or not isinstance(d.get('text'), str) or d.get('decision') not in RANK:
                continue
            v, ms, _, _ = self._run(d['text'], d.get('mode'))
            key = self.fingerprint(d['text'])
            if v != 'allow' and d['decision'] == 'allow':
                allow.setdefault(key, {'word': d['text'], 'count': 0})['count'] += 1
            if v == 'allow' and d['decision'] != 'allow':
                add.setdefault(key, {'term': d['text'], 'count': 0})['count'] += 1
            for ident in dict.fromkeys(m['id'] for m in ms):
                e = entries.setdefault(ident, {'id': ident, 'seen': 0, 'overturned': 0})
                e['seen'] += 1
                if d['decision'] == 'allow':
                    e['overturned'] += 1
        return {'allow': [a for a in allow.values() if a['count'] >= min],
                'add': [a for a in add.values() if a['count'] >= min],
                'entries': [e for e in entries.values() if e['seen'] >= min and e['overturned'] * 2 >= e['seen']]}

    def is_allowed(self, text, mode=None):
        return self._run(text, mode)[0] == 'allow'

    def censor(self, text, mask='*', mode='text'):
        """The text with every refused or held span replaced, character for character."""
        if not isinstance(text, str):
            raise SlurguardError('BAD_VALUE', 'the text must be a string, not %s' % ('None' if text is None else type(text).__name__), 'text')
        s = text
        # a bound on the whole text: one huge message cannot hold a server for seconds
        if len(s) > MAX_CENSOR:
            raise SlurguardError('TOO_LONG', 'censor() takes at most %d characters; cut the text first' % MAX_CENSOR, 'text')
        max_len = self._policy['maxLength']
        if len(s) > max_len:
            # a text longer than maxLength is censored piece by piece, cut at spaces; then each cut is
            # judged again on a window around it, so a word cut in two by a piece boundary is masked too
            half = min(CENSOR_WINDOW, max_len // 2)
            spans, cuts, p = [], [], 0
            for piece in _chunks(s, max_len):
                spans += [(p + m['start'], p + m['end']) for m in self._run(piece, mode)[1]
                          if m['pass'] != 'sentence' or m['action'] == 'mask']
                p += len(piece)
                if p < len(s):
                    cuts.append(p)
            if half > 0:
                for cut in cuts:
                    a, b = max(0, cut - half), min(len(s), cut + half)
                    for m in self._run(s[a:b], mode)[1]:
                        if m['pass'] != 'sentence' and a + m['start'] < cut < a + m['end']:
                            spans.append((a + m['start'], a + m['end']))
            spans.sort()
        else:
            # a sentence rule hides its words only where the policy says mask (an insult made of
            # ordinary words); a threat or a doubt is for a person to read, not to blank out
            spans = sorted((m['start'], m['end']) for m in self._run(s, mode)[1]
                           if m['pass'] != 'sentence' or m['action'] == 'mask')
        out, at = [], 0
        for a, b in spans:
            if b <= at:
                continue
            frm = max(a, at)
            out.append(s[at:frm] + mask * (b - frm))
            at = b
        out.append(s[at:])
        return ''.join(out)

    def list(self, category=None, lang=None, severity=None, ambiguous=None, with_terms=False):
        """Every entry in force, filtered. Terms are only included when asked for."""
        out = []
        for c in self._compiled['all']:
            e = c['entry']
            if category and e.get('category') != category:
                continue
            if lang and e.get('lang') != lang:
                continue
            if severity and e.get('severity', 4) < severity:
                continue
            if ambiguous and bool(e.get('ambiguous')) != (ambiguous != 'none'):
                continue
            out.append(_public_entry(e, with_terms))
        return out

    def find(self, word, with_terms=False):
        """The entries a word would trigger, disguised or not, whatever the current settings."""
        everything = dict(self._policy, categories={}, ambiguous={'low': 'refuse', 'high': 'refuse'}, locale=[], wake=[])
        ids = set(m['id'] for m in _find(word, self._compiled, everything, self._t)[0])
        return [_public_entry(c['entry'], with_terms) for c in self._compiled['all'] if c['id'] in ids]

    def remove(self, id_or_term):
        """Take an entry out, by id or by term. Returns how many were removed."""
        before = len(self._compiled['all'])
        self._policy['remove'].append(str(id_or_term))
        self._rebuild()
        return before - len(self._compiled['all'])

    def add(self, entry):
        """Add an entry: {term, category, severity, match, ambiguous, exceptions}."""
        # checked before it is kept: a refused entry leaves the guard as it was
        e = self._validate(entry, len(self._policy['add']))
        self._policy['add'].append(e)
        try:
            self._rebuild()
        except Exception:
            self._policy['add'].pop()
            self._rebuild()
            raise
        return self

    def allow(self, word):
        """Let a word through everywhere (a town, a surname, a brand)."""
        self._policy['allow'].append(str(word))
        self._rebuild()
        return self

    def audit(self, names, mode=None):
        """Run real names through the current settings: what would be refused or held."""
        out = []
        for n in names:
            v, ms, _, _ = self._run(n, mode)
            if v != 'allow':
                out.append({'text': n, 'verdict': v, 'ids': list(dict.fromkeys(m['id'] for m in ms))})
        return out

    def export(self):
        """The settings, as JSON-ready data you can save and pass back to create_guard."""
        # the language packs given to the guard are named, not copied: pass them again
        p = copy.deepcopy(self._policy)
        for k in ('allowBare', 'allowSet', 'reservedBare', 'protectBare', 'packLangs', 'wake'):
            p.pop(k, None)
        opt = p.pop('reservedOption', None)
        if opt:
            p['reserved'] = opt
        if not p['add']:
            del p['add']
        if p.get('languages') is None:
            p.pop('languages', None)
        return p

    @property
    def packs(self):
        """The languages of the packs this guard was given, to pass them again."""
        return list(self._policy['packLangs'])

    @property
    def settings(self):
        return self.export()

    def _code_words(self):
        # every entry of every kind and language, as bare letters, for codes: a random code may
        # collide with anything, and regenerating costs nothing, so nothing is spared here
        if getattr(self, '_codes', None) is None:
            codes = set(self._t.data.get('code_blocklist') or [])
            for c in self._compiled['all']:
                for k in (c['bare'], c['folded']):
                    if k and len(k) >= 3:
                        codes.add(k)
                # the same word without its vowels (FCK, NGGR): the default alphabet has none
                if len(c['bare']) >= 4:
                    sk = re.sub('[aeiouy]', '', c['bare'])
                    if len(sk) >= 3 and sk != c['bare']:
                        codes.add(sk)
                        codes.add(_RUNS.sub(r'\1', sk))
            self._codes = codes
        return self._codes

    def is_safe_code(self, code):
        """Is a machine-made code (an order number, an invite or promo code) free of any offensive
        word, in any language, as a substring of 3 letters or more, digits read as letters too?"""
        return _code_is_safe(str(code or ''), self._code_words(), self._t)

    def safe_code(self, length=8, alphabet=None):
        """A random code from `alphabet` that is_safe_code accepts (uses the secrets module)."""
        import secrets
        alphabet = alphabet or SAFE_ALPHABET
        if not isinstance(length, int) or isinstance(length, bool) or not 1 <= length <= 64:
            raise SlurguardError('BAD_VALUE', 'a code is 1 to 64 characters long', 'length')
        if not isinstance(alphabet, str) or len(set(alphabet)) < 2:
            raise SlurguardError('BAD_VALUE', 'the alphabet needs at least 2 different characters', 'alphabet')
        words = self._code_words()
        for _ in range(1000):
            s = ''.join(secrets.choice(alphabet) for _ in range(length))
            if _code_is_safe(s, words, self._t):
                return s
        raise SlurguardError('NO_SAFE_CODE', 'no safe code found in 1000 tries; use a longer code or a larger alphabet')


def create_guard(preset='standard', **options):
    """A guard with a preset (relaxed, standard, strict, kids) and any overrides. The settings can
    also be given as one dict, as in JavaScript: create_guard({'preset': 'strict', 'maxLength': 30})."""
    if isinstance(preset, dict):
        options = dict(preset, **options)
        preset = options.pop('preset', 'standard')
    data = options.pop('data', None)
    options['preset'] = preset
    return Guard(options, data)


PRESETS = list(DATA['presets'].keys()) if DATA else []
_default = None


def check(text, mode=None):
    global _default
    if _default is None:
        _default = create_guard()
    return _default.check(text, mode)


def is_allowed(text, mode=None):
    return check(text, mode)['verdict'] == 'allow'
