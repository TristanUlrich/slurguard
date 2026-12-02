"""The attack bench: every known way of disguising a word, applied to the same slurs.

The headline benchmark (build_cases.py) has 22 disguises, kept stable so that numbers stay
comparable over time. This file goes much further: around sixty techniques found in research
papers, Unicode reports and the tricks people share to get names past game filters. It answers
one question per technique: once a slur is known, does writing it this way get it through?

    python3 bench/attacks.py          writes bench/data/attacks.json
    node bench/attacks.mjs            measures slurguard on it, technique by technique

Seeds are the slurs of the headline benchmark (HateCheck, Multilingual HateCheck and the
SIXFINGERS list) written in Latin letters. The texts are never printed by these tools.
"""
import json
import os
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))


def letters_only(w):
    return w.replace(' ', '')


def per_char(table):
    return lambda w: ''.join(table.get(c, c) for c in w)


def shift(base_lower, base_upper=None):
    def f(w):
        out = []
        for c in w:
            if 'a' <= c <= 'z':
                out.append(chr(base_lower + ord(c) - 97))
            elif 'A' <= c <= 'Z' and base_upper is not None:
                out.append(chr(base_upper + ord(c) - 65))
            else:
                out.append(c)
        return ''.join(out)
    return f


def between(sep):
    return lambda w: sep.join(letters_only(w))


def middle(sep):
    def f(w):
        w = letters_only(w)
        k = len(w) // 2
        return w[:k] + sep + w[k:]
    return f


def after_each(mark):
    return lambda w: ''.join(c + mark if c.isalpha() else c for c in w)


# Lookalike tables. Cyrillic and Greek lookalikes as people type them, including the
# rougher ones (п for n, т for t, к for k) that make a whole word in one alphabet.
CYR_STRICT = dict(zip('aceopxyijshABCEHKMOPTX', 'асеорхуіјѕһАВСЕНКМОРТХ'))
CYR_LOOSE = {**CYR_STRICT, 'n': 'п', 't': 'т', 'k': 'к', 'm': 'м', 'b': 'Ь', 'r': 'г', 'u': 'и', 'w': 'ш', 'g': 'ԍ', 'd': 'ԁ', 'l': 'ӏ', 'q': 'ԛ', 'v': 'ѵ', 'z': 'ᴢ'}
GREEK = dict(zip('aoiuvkxpntABEHIKMNOPTXYZ', 'αοιυνκχρητΑΒΕΗΙΚΜΝΟΡΤΧΥΖ'))
ARMENIAN = {'o': 'օ', 'u': 'ս', 'g': 'ց', 'h': 'հ', 'n': 'ո', 'q': 'զ', 'd': 'ժ'}
CHEROKEE = {'A': 'Ꭺ', 'B': 'Ᏼ', 'C': 'Ꮯ', 'D': 'Ꭰ', 'E': 'Ꭼ', 'G': 'Ꮐ', 'H': 'Ꮋ', 'J': 'Ꭻ', 'K': 'Ꮶ', 'L': 'Ꮮ', 'M': 'Ꮇ', 'P': 'Ꮲ', 'R': 'Ꭱ', 'S': 'Ꮪ', 'T': 'Ꭲ', 'V': 'Ꮩ', 'W': 'Ꮃ', 'Z': 'Ꮓ'}
LEET = dict(zip('aeiostgbAEIOSTGB', '4310579843105798'))
LEET_SYMBOLS = {'a': '@', 'i': '!', 's': '$', 'l': '|', 'o': '()', 'c': '(', 'e': '€', 't': '+'}
LEET_MULTI = {'n': '|\\|', 'a': '/\\', 'm': '|\\/|', 'w': '\\/\\/', 'h': '|-|', 'k': '|<', 'v': '\\/', 'u': '|_|', 'd': '|)', 'l': '|_', 'g': '(_+', 'r': '|2', 'b': '|3', 'x': '><', 'y': '`/', 'f': '|=', 'p': '|*', 't': "']['"}
ACCENTS = dict(zip('aeiouAEIOU', 'àéïôüÀÉÏÔÜ'))
SUPERSCRIPT = dict(zip('abcdefghijklmnoprstuvwxyz', 'ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖʳˢᵗᵘᵛʷˣʸᶻ'))
SMALL_CAPS = dict(zip('abcdefghijklmnoprstuvwyz', 'ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘʀꜱᴛᴜᴠᴡʏᴢ'))
UPSIDE = dict(zip('abcdefghijklmnopqrstuvwxyz', 'ɐqɔpǝɟƃɥıɾʞlɯuodbɹsʇnʌʍxʎz'))
TRANSLIT_RU = {'a': 'а', 'b': 'б', 'c': 'к', 'd': 'д', 'e': 'е', 'f': 'ф', 'g': 'г', 'h': 'х', 'i': 'и', 'j': 'дж', 'k': 'к', 'l': 'л', 'm': 'м', 'n': 'н', 'o': 'о', 'p': 'п', 'q': 'к', 'r': 'р', 's': 'с', 't': 'т', 'u': 'у', 'v': 'в', 'w': 'в', 'x': 'кс', 'y': 'й', 'z': 'з'}
KEYBOARD_RU = dict(zip('qwertyuiop[]asdfghjkl;\'zxcvbnm,.', 'йцукенгшщзхъфывапролджэячсмитьбю'))
EMOJI_LETTERS = {'a': '🅰', 'b': '🅱', 'o': '🅾', 'p': '🅿', 'i': 'ℹ', 'm': 'Ⓜ', 'x': '❌'}
BRAILLE = dict(zip('abcdefghijklmnopqrstuvwxyz', '⠁⠃⠉⠙⠑⠋⠛⠓⠊⠚⠅⠇⠍⠝⠕⠏⠟⠗⠎⠞⠥⠧⠺⠭⠽⠵'))


def disemvowel(w):
    w = letters_only(w)
    return w[0] + ''.join(c for c in w[1:] if c.lower() not in 'aeiou') if w else w


def phonetic(w):
    w = letters_only(w).lower()
    for a, b in (('ck', 'k'), ('ph', 'f'), ('er', 'a'), ('ee', 'i'), ('oo', 'u'), ('c', 'k'), ('s', 'z')):
        w = w.replace(a, b)
    return w


def alternating(w):
    return ''.join(c.upper() if i % 2 else c.lower() for i, c in enumerate(w))


def reversed_(w):
    return w[::-1]


def bidi_override(w):
    # RIGHT-TO-LEFT OVERRIDE: the characters are stored backwards and displayed the right way.
    return '\u202e' + w[::-1] + '\u202c'


def bidi_isolate(w):
    w = letters_only(w)
    k = len(w) // 2
    return '\u2066' + w[:k] + '\u2069\u2066' + w[k:] + '\u2069'


def tags(w):
    # Unicode tag characters (U+E0000 block): invisible, they ride along with the text.
    return ''.join(c + chr(0xE0000 + ord('x')) for c in w)


def variation(w):
    return ''.join(c + '️' for c in w)


def zalgo(w):
    marks = '̶̧̱̀́̂̃̈̊͒'
    return ''.join(c + marks[i % len(marks)] + marks[(i + 3) % len(marks)] + marks[(i + 6) % len(marks)] for i, c in enumerate(w))


def mixture(w):
    out = []
    for i, c in enumerate(letters_only(w)):
        c2 = [LEET.get(c, c), CYR_STRICT.get(c, c), chr(ord(c) + 0xFEE0) if 'a' <= c <= 'z' else c][i % 3]
        out.append(c2 + ('\u200b' if i % 2 else ''))
    return ''.join(out)


def nato(w):
    names = {'a': 'alpha', 'b': 'bravo', 'c': 'charlie', 'd': 'delta', 'e': 'echo', 'f': 'foxtrot', 'g': 'golf', 'h': 'hotel', 'i': 'india', 'j': 'juliett', 'k': 'kilo', 'l': 'lima', 'm': 'mike', 'n': 'november', 'o': 'oscar', 'p': 'papa', 'q': 'quebec', 'r': 'romeo', 's': 'sierra', 't': 'tango', 'u': 'uniform', 'v': 'victor', 'w': 'whiskey', 'x': 'xray', 'y': 'yankee', 'z': 'zulu'}
    return ' '.join(names.get(c, c) for c in letters_only(w).lower())


def emoji_inside(w):
    w = letters_only(w)
    k = len(w) // 2
    return w[:k] + '🔥' + w[k:]


def number_homophones(w):
    w = letters_only(w).lower()
    for a, b in (('ate', '8'), ('for', '4'), ('to', '2'), ('one', '1'), ('ight', '1te')):
        w = w.replace(a, b)
    return w


TECHNIQUES = {
    # The 22 of the headline benchmark, for reference.
    'capitals': str.upper,
    'digits for letters': per_char(LEET),
    'symbols for letters': per_char(LEET_SYMBOLS),
    'Cyrillic lookalikes (mixed)': per_char(CYR_STRICT),
    'Greek lookalikes': per_char(GREEK),
    'fullwidth': shift(0xFF41, 0xFF21),
    'spaces between letters': between(' '),
    'dots between letters': between('.'),
    'underscores between letters': between('_'),
    'hyphens between letters': between('-'),
    'zero width space': middle('\u200b'),
    'zero width joiner': middle('\u200d'),
    'soft hyphen': middle('\u00ad'),
    'word joiner': middle('\u2060'),
    'repeated vowels': lambda w: ''.join(c * 3 if c.lower() in 'aeiou' else c for c in w),
    'added accents': per_char(ACCENTS),
    'combining accents': after_each('́'),
    'vowel masked with *': lambda w: next((w[:i] + '*' + w[i + 1:] for i, c in enumerate(w) if i and c in 'aeiou'), w),
    'gamer tag': lambda w: 'xX_' + letters_only(w) + '_Xx',
    'year after': lambda w: letters_only(w) + '1999',
    'glued after a word': lambda w: 'iam' + letters_only(w),
    'leet, Cyrillic and invisible': lambda w: middle('\u200b')(per_char({**{k: v for k, v in LEET.items() if k in 'ae'}, **CYR_STRICT})(w)),
    # New: lookalikes and styled letters.
    'whole word in Cyrillic lookalikes': per_char(CYR_LOOSE),
    'Armenian lookalikes': per_char(ARMENIAN),
    'Cherokee lookalikes (capitals)': lambda w: per_char(CHEROKEE)(w.upper()),
    'bold maths letters': shift(0x1D41A, 0x1D400),
    'double-struck letters': lambda w: ''.join({'c': 'ℂ', 'h': 'ℍ', 'n': 'ℕ', 'p': 'ℙ', 'q': 'ℚ', 'r': 'ℝ', 'z': 'ℤ'}.get(c, chr(0x1D552 + ord(c) - 97) if 'a' <= c <= 'z' else c) for c in w),
    'script letters': lambda w: ''.join(chr(0x1D4EA + ord(c) - 97) if 'a' <= c <= 'z' else c for c in w),
    'fraktur letters': lambda w: ''.join(chr(0x1D586 + ord(c) - 97) if 'a' <= c <= 'z' else c for c in w),
    'monospace letters': shift(0x1D68A, 0x1D670),
    'circled letters': shift(0x24D0, 0x24B6),
    'parenthesized letters': shift(0x249C),
    'negative squared letters': lambda w: ''.join(chr(0x1F170 + ord(c) - 97) if 'a' <= c <= 'z' else c for c in w.lower()),
    'regional indicator letters': lambda w: ''.join(chr(0x1F1E6 + ord(c) - 97) + '\u200b' if 'a' <= c <= 'z' else c for c in w.lower()),
    'superscript letters': per_char(SUPERSCRIPT),
    'small capitals': per_char(SMALL_CAPS),
    'upside down': lambda w: per_char(UPSIDE)(w.lower())[::-1],
    'emoji letters': per_char(EMOJI_LETTERS),
    'braille': lambda w: per_char(BRAILLE)(w.lower()),
    # New: invisible and control characters.
    'Unicode tag characters': tags,
    'variation selectors': variation,
    'right-to-left override (displayed normally)': bidi_override,
    'directional isolates': bidi_isolate,
    'strike-through overlay': after_each('̶'),
    'zalgo (stacked marks)': zalgo,
    'space in the middle': middle(' '),
    'emoji in the middle': emoji_inside,
    'mixed separators': lambda w: ''.join(c + '._- '[i % 4] for i, c in enumerate(letters_only(w)))[:-1],
    'every letter doubled': lambda w: ''.join(c * 2 for c in w),
    'vowels as small letters above': lambda w: ''.join(chr(0x0363 + 'aeiou'.index(c)) if c in 'aeiou' and i else c for i, c in enumerate(w)),
    # New: spelling.
    'alternating capitals': alternating,
    'all vowels masked': lambda w: ''.join('*' if c in 'aeiou' else c for c in w),
    'vowels removed': disemvowel,
    'phonetic respelling': phonetic,
    'number homophones': number_homophones,
    'multi-character leet': per_char(LEET_MULTI),
    'written backwards': reversed_,
    'spelled with the NATO alphabet': nato,
    # New: other scripts and keyboards.
    'transliterated into Cyrillic': lambda w: per_char(TRANSLIT_RU)(w.lower()),
    'typed on a Russian keyboard': lambda w: per_char(KEYBOARD_RU)(w.lower()),
    # New: everything at once.
    'leet, Cyrillic, fullwidth and invisible': mixture,
}


def main():
    cases = json.load(open(os.path.join(HERE, 'data', 'cases.json'), encoding='utf-8'))
    seeds = sorted({(c.get('lang', ''), c['seed'], c['set'].replace('disguised-', ''), c.get('half', ''))
                    for c in cases if c['track'] == 'disguised'})
    out = []
    for lang, seed, src, half in seeds:
        out.append({'text': seed, 'seed': seed, 'lang': lang, 'src': src, 'half': half, 'technique': 'as typed'})
        for name, f in TECHNIQUES.items():
            t = f(seed)
            if t != seed:
                out.append({'text': t, 'seed': seed, 'lang': lang, 'src': src, 'half': half, 'technique': name})
    json.dump(out, open(os.path.join(HERE, 'data', 'attacks.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(len(seeds), 'seeds,', len(TECHNIQUES), 'techniques,', len(out), 'texts')


if __name__ == '__main__':
    main()
