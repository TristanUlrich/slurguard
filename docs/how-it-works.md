# How it works

## 1. Seeing through the disguise

Every character is normalised once (and remembered), keeping track of where it came from so a
verdict can point at the exact span of the original text:

1. **Invisible characters** are removed (zero-width spaces and joiners, soft hyphens, direction
   marks, variation selectors, Unicode tags, Hangul fillers), before and after normalisation, in
   the order UTS #39 recommends. Their presence inside a word is noted as an evasion signal.
2. **Compatibility normalisation** (NFKC): fullwidth, mathematical, circled and superscript letters
   become ordinary letters.
3. **Lowercase, accents removed**, including zalgo (stacked combining marks).
4. **Lookalike letters** are mapped back to Latin: the UTS #39 confusables table (Cyrillic, Greek,
   Cherokee, Armenian and others), plus upside-down letters, small capitals and letter emoji
   (🅰 🇦 🅐) that Unicode does not list as confusables. Letters NFD cannot split (ß, æ, ø, ł) are folded.
5. **Leetspeak** is read with every plausible value (`1` is both *i* and *l*, capital `I` is both *i* and *l*).

Also read as letters: letters in parentheses (⒜), braille letters, the small Latin letters
drawn above another one (U+0363 to U+036F), and letters drawn with several symbols (`|\|` for
*n*, `/\` for *a*, `()` for *o*). An emoji between two letters is skipped as if it were not
there, without counting as an evasion: emoji in names are ordinary. A right-to-left override
(U+202E), which shows the letters after it backwards, is read in the order it is displayed.

Then each word gets several *readings*: as written, with digits and symbols trimmed at the
edges (`slur1999`), with stretched letters squeezed (`slurrrr`), with every letter doubled read
once (`sslluurr`), reversed if it uses upside-down letters (a turned letter is read by what it
is turned from), and the runs of single letters joined (`s l u r`, `s.l.u.r`). Spelled-out
letters (`november india...`, `dee why...`) are read too. A slogan of several words is also read
through each of these, word by word.

Some readings are looser, so they are only tried on a **whole word against a whole entry**,
never inside a word, and some only ever hold a name for a person:

| reading | example (on a neutral word) | at most |
|---|---|---|
| a whole word in one other alphabet, rough lookalikes included (п for *n*) | `ріпеаррӏе` | refuse |
| transliterated phonetically from Cyrillic | `пинеаппле` | refuse |
| typed on a Russian keyboard layout | `вщп` for *dog* | refuse |
| two pieces split by a space, or glued behind a word people put in front (`iam`, `the`, `lil`) | `d og`, `iamdog` | hold when the entry is short |
| written backwards, seven letters or more; six for the hate words written by hand and the words you add, when they have no ordinary sense anywhere | `elppaenip`, `reggin` | hold (real surnames spell slurs backwards: Haggin, Gaff; `sorgen`, worries, is negros backwards) |
| pig latin: one to three consonants and `ay` at the end, read against the same words as six-letter backwards words | `urtletay` | hold |
| two neighbouring letters swapped, from six letters in a message and seven in a name, against the same words | `ngiger` | hold |
| two digits or more at an end of the word read as letters too (they are read as a number first, so `John1995` stays a name), against the hate words; a contextual one wakes only where it would undisguised, and a word of the bulk vocabulary only where its language is declared | `f49907` for *faggot*, `7un73` for *Tunte* | hold |
| every vowel removed, for hate entries | `pnppl` | hold |

A mask may stand for more than one letter in four when every masked letter is a vowel
(`p*n**ppl*`). Phonetic respellings (`bigga`) are not read: a sound key held 218 more real
surnames for a person on the benchmark (Schwartz, House, Peter), for 21 more disguises caught.

How well each of some sixty disguises is seen through, for every filter, is measured by the
attack bench (`bench/attacks.py`, `node bench/attacks.mjs`, section of `bench/results/report.md`).

## 2. Matching, without refusing the innocent

Each entry has a matching rule:

| rule | used for | why |
|---|---|---|
| `word` | short entries, ordinary words, most of the bulk vocabulary | a whole word must match: *Pakistan* never triggers a 4-letter slur |
| `anywhere` | long, unambiguous slurs (5 letters for the hand-written core, 7 for the bulk vocabulary) | catches `xXslurXx` and `theslur`, with **exceptions**: real words that contain the slur (Scunthorpe, Niger), each excusing only itself, written out |
| `phrase` | slogans | whole words in a row: *race war* is caught, *race warmup* is not; a long slogan glued into one word is caught too |
| `script` | words in other alphabets | sought in their own script, as whole words |
| `code` | numeric codes (1488, 14/88) | whole runs of digits only: 14880 passes |
| `symbol`, `echo` | 卐, ϟϟ, ᛋᛋ, (((name))) | matched on the text as written |

A masked letter (`n*gger`) is read for long entries (at most one mask in four letters); for
short ones (`f*g` could be *fig*) the result is held for a person, never refused.

**What is deliberately not done: fuzzy matching.** One letter away from a slur is also one
letter away from *bigger*, *digger* and *trigger*.

## 3. Deciding

Every match carries its entry's category, severity and certainty; the settings (see
[severity.md](severity.md)) turn that into `allow`, `review` or `refuse`. The verdict says which
disguise was seen through (`how`), where (`start`, `end`), and whether an evasion was attempted
even when no known word was found (`evasive`: mixed scripts or invisible characters inside a word).

## 4. The vocabulary

- **Core** (2,416 entries): written by hand for SIXFINGERS, a curated English list, the chat
  vocabulary in thirteen languages and its forms, codes and symbols.
- **Language packs** (93,088 entries, 325 languages), first from the English Wiktionary: every sense Wiktionary labels as a slur, offensive,
  derogatory or vulgar, with the inflected forms of the slurs (plural, cases), compared against **every ordinary word of every language** in Wiktionary to
  find collisions, then against 670,742 real names, places and dictionary words that the
  benchmark never uses, to find the words that must stay free. Words from fourteen Wiktionaries
  read in their own language, and Polish forms from SGJP, were added on the same checks
  ([data.md](data.md)).

## 5. Two engines, one behaviour

The JavaScript and Python engines read the same data and are checked against each other on the
whole benchmark (234,988 texts) and on 20,000 random texts on every change, verdict, matched entry
and matched span included.
