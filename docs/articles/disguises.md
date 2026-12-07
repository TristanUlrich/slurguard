# Anatomy of a disguise

*Part of the [slurguard articles](README.md). The engine is described step by step in
[how-it-works.md](../how-it-works.md); this article explains why it is built that way.*

A person who wants a slur in their username and knows it will be filtered has a large toolbox,
most of it handed to them by Unicode. This article goes through the toolbox layer by layer, says
what slurguard does with each layer, and ends with what still gets through.

The examples use the stand-in word *pineapple* where they can, and `r4ghead` (a slur, disguised)
where a real entry is needed.

## Layer 1: characters that look like other characters

Unicode 16.0 has about 155,000 characters, and many of them are drawn like a Latin letter. The
Cyrillic `а`, `е`, `о`, `р`, `с` are pixel for pixel the Latin ones in most fonts. The Greek `ο`,
the Armenian `օ`, the Cherokee `Ꭺ`. Fancy-text generators, the websites that turn a name into
𝖋𝖗𝖆𝖐𝖙𝖚𝖗 or 𝓈𝒸𝓇𝒾𝓅𝓉, use the mathematical alphabets Unicode added for formulas. There are
circled letters, letters in parentheses, small capitals, superscripts, fullwidth letters, letters
turned upside down (`ɐ`, `ǝ`, `ɹ`), regional-indicator symbols that render as flags in pairs and
as letters alone.

To a byte-level filter, `rаghead` with a Cyrillic `а` is a different string from the slur. To a
person reading it, it is the slur.

slurguard reads every character the way it is seen:

- **Compatibility normalisation** (NFKC) turns mathematical, fullwidth, circled and superscript
  letters back into plain ones.
- **The confusables table** of Unicode Technical Standard #39, the document browsers and
  registries use to spot lookalike domain names, maps Cyrillic, Greek, Armenian, Cherokee and other
  lookalikes back to Latin.
- **What UTS #39 does not list** is added by hand: upside-down letters, small capitals, letter
  emoji (🅰 🇦 🅐), 201 Latin letters with hooks and strokes, symbol letters (`†` for t, `®` for r),
  digits of every script.

The table is frozen in the data, with the Unicode version it came from (16.0). Both engines use
the frozen copy, so a verdict does not depend on which Node or Python a server happens to run.

There is a trap here. A Russian name written in Cyrillic is not a disguise. Folding every
Cyrillic letter to Latin would turn ordinary Russian words into Latin lookalikes of English
slurs. So a word written entirely in one other alphabet is read through the lookalike table only
against a whole entry, and words in their own script are matched in their own script. Mixing
alphabets inside one word, which almost nobody does innocently, is itself a signal (`evasive:
true`, reason `mixed-scripts`).

## Layer 2: characters you cannot see

Zero-width spaces, zero-width joiners, word joiners, soft hyphens, variation selectors, the
invisible Unicode tag characters, the Hangul filler, the Mongolian vowel separator. Put one
between two letters and the word looks unchanged and matches nothing.

Then the direction controls. A right-to-left override (U+202E) makes everything after it display
backwards: the string stored is `daehgar`, the screen shows the slur. Zalgo text stacks dozens of
combining marks on each letter.

slurguard removes the invisible characters before and after normalisation (in the order UTS #39
recommends), remembers where they were, and reports them. A right-to-left override is applied the
way it is displayed, to the text after it only. Combining marks are stripped with the accents.
On the independent set, every technique in this family is caught.

## Layer 3: letters spread apart

`r a g h e a d`, `R.A.G.H.E.A.D`, `r_a_g_h_e_a_d`, one letter per line, braille blanks or
ideographic spaces between letters, emoji between letters. The trick is that a filter matching
whole words sees seven words of one letter each.

slurguard joins runs of single letters, whatever separates them, and reads the result as one
word. The difficult part is not joining, it is not joining too much: `Van Dyke` is two words, and
gluing every pair of words in a name would read surnames as slurs. Runs of *single* letters are
joined; words of several letters are not glued across a space in names.

## Layer 4: letters replaced by symbols

Leetspeak is the oldest layer: `4` for a, `3` for e, `0` for o, `$` for s, `|\|` for n, `/\` for
a. The difficulty is that symbols are ambiguous. `1` is *i* or *l*. A capital `I` is *i* or *l*.
`|` is *i* or *l*. A filter that picks one reading misses half the words.

slurguard reads each symbol with every plausible value, and each word gets a bounded set of
readings. Each reading remembers what it undid, which is how a result can report `how:
["leetspeak"]`. Masks get the same treatment: `r*ghead` is read with the `*` as any letter, but
only for long entries (at most one mask in four letters); a short masked word (`f*g` could be
*fig*) is held, never refused.

The budget matters. Ten ambiguous symbols in a row have about a thousand readings; an attacker can
type a hundred. Readings are budgeted **per word, on visible characters**, so filling a username
with junk does not exhaust a global budget and switch the reading off for the real word. A text
longer than `maxLength` is cut before any work, and the cut is reported (`TOO_LONG`) and held,
never silently allowed.

## Layer 5: the word itself, bent

Stretched letters (`raaaaghead`), doubled letters, a stutter, plurals and suffixes, gamer
decoration (`xX_..._Xx`), digits glued on (`..._1488`), the word inside a longer username. These
are the readings of [how-it-works.md](../how-it-works.md): squeezed, trimmed, deduplicated, and
long severe entries sought inside words.

Then the layer where reading stops being mechanical: phonetic respellings, typos, words written
backwards, without vowels, in pig latin, transliterated into another script, `ri` drawn for `n`.
Each of these is a different word on the page, and the trouble is that the innocent neighbours
come with it. A word one letter from a slur is one letter from *bigger*. A word written backwards
is sometimes a surname. That is why these readings are either off, or only allowed to *hold* a
text for a person:

| reading | where it is used | the most it can do |
|---|---|---|
| whole word in one other alphabet | whole entry only | refuse |
| phonetic transliteration from Cyrillic, Russian keyboard layout | whole entry only | refuse |
| split in two by a space, glued behind `iam`, `the`, `lil` | short entries | hold |
| written backwards | seven letters or more (five in the wide reading of `strict` and `kids`) | hold |
| every vowel removed | hate entries | hold |
| one wrong letter (the wide reading of `strict` and `kids`) | certain hate entries of six letters or more | hold |
| sound key (phonetic) | not used: 1,205 more real names held in `strict` for no slur of the open half caught (7 December 2026) | |

## What the numbers say

The attack bench applies 61 techniques to the same slurs and runs every filter on them. In the
standard preset slurguard sees through 88.7 % of the disguised versions; the next best,
namespace-guard, 66.0 %.

A bench written by the people it measures is suspect, so a second set was written by an attacker
who never saw the code: 2,612 disguises in 170 techniques, on ten neutral stand-in words. Grouped
by family, on the half we are allowed to study:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../figures/disguise-families-dark.svg">
  <img alt="Share of independent disguises caught by family: separators, invisible characters, stretching and fancy text 100 %, combinations 78 %, leetspeak 59 %, phonetic spellings 31 %, kerning 25 %, an emoji for the idea 13 %, reversed words, vowels removed and pig latin 12 %, transliteration 5 %" src="../figures/disguise-families-light.svg" width="100%">
</picture>

The sealed half, never studied, is caught at 80.5 % in `standard` and 84.1 % in `strict`, whose
wide reading also holds typos and short words written backwards.

Everything Unicode offers (lookalikes, fancy text, invisible characters,
direction tricks) is handled. What still passes is what changes the word itself: phonetic
respellings, typos, kerning tricks, reversals, transliteration, and advanced leetspeak where a
letter is drawn with several symbols. Those are the families listed first in the
[roadmap](../../ROADMAP.md), and each fix will be measured against the real-name benchmark before
it ships, because every one of them has a cost in innocent names.

## What no reading will catch

Some disguises are not spellings. A slur drawn in ASCII art, written one letter per message, or
replaced by the emoji that stands for it in some community. A new code word invented last week.
A sentence that means the slur without containing it. These are limits of reading strings, and
the reason a filter sits beside reporting and human moderation. For the probing that comes before
a successful disguise, `fingerprint()` gives every disguise of the same word the same key, so a
platform can see one account trying fifteen spellings: see
[Three verdicts](three-verdicts.md).

## Read next

- [The Scunthorpe problem, measured](scunthorpe.md): the other way to fail.
- [How the benchmark is built](benchmark.md): the attack bench and the independent set.
- [Threat model](../threat-model.md): who slurguard is up against.
