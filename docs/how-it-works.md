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

Then each word gets several *readings*: as written, with digits and symbols trimmed at the
edges (`slur1999`), with stretched letters squeezed (`slurrrr`), reversed if it uses upside-down
letters, and the runs of single letters joined (`s l u r`, `s.l.u.r`). Spelled-out letters
(`november india...`, `dee why...`) are read too.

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

- **Core** (777 entries): written by hand for SIXFINGERS, a curated English list, codes and symbols.
- **Bulk** (33,935 entries, 325 languages): every sense Wiktionary labels as a slur, offensive,
  derogatory or vulgar, compared against **every ordinary word of every language** in Wiktionary to
  find collisions, then against 670,742 real names, places and dictionary words that the
  benchmark never uses, to find the words that must stay free.

## 5. Two engines, one behaviour

The JavaScript and Python engines read the same data and are checked against each other on the
whole benchmark (234,989 texts) and on 20,000 random texts on every change, verdict, matched entry
and matched span included.
