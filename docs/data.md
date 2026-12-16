# The data

> Content warning: this data lists slurs and hate symbols in 325 languages. It is published to
> detect them and keep them out of public spaces, never to endorse or spread them. The purpose
> is stated in the README and in [NOTICE.md](../NOTICE.md).

A datasheet in the spirit of *Datasheets for Datasets* (Gebru et al.).

## Why it exists

So that a filter can refuse slurs **without refusing people**. Existing lists say which words
are offensive; none says **where the same words are innocent**: an ordinary word in another
language, a surname, a place, the first letters of thousands of first names. This data does.

## What it contains

| file | content |
|---|---|
| `data/sources/sixfingers.json` | the hand-written core and the lookalike table (UTS #39) |
| `data/sources/dsojevic.json` | the English list, curated form by form (`tools/import_dsojevic.py`, decisions in `docs/import-dsojevic.md`) |
| `data/sources/wiktionary.json` | the bulk vocabulary, 48,074 entries in 325 languages: 35,375 words and 12,699 of their inflected forms and spellings (`tools/build_wiktionary.py`) |
| `data/sources/chat.json` | the chat vocabulary written by hand: 475 words players actually type, in 13 languages |
| `data/sources/veille.json` | the research vocabulary: 787 slurs and insults read in dictionaries and public lists that nothing caught before |
| `data/sources/native.json`, `data/sources/native-vulgar.json` | slurs, insults (14,181 entries) and swear words (8,055) read in fourteen Wiktionaries in their own language, and Polish words from SGJP |
| `data/sources/wikt-forms.json`, `data/sources/pl-forms.json` | inflected forms of words that came without them (English Wiktionary, SGJP) |
| `data/sources/romanized.json` | Hindi and Urdu slurs typed in Latin letters (212 spellings) |
| `data/sources/phrases.json` | the sentence rules of text mode, in ten languages ([sentences.md](sentences.md)) |
| `data/sources/guess.json` | the common words used to guess the language of a message |
| `data/sources/reserved-usernames.json` | the extended reserved names |
| `data/exceptions.json` | human decisions: real words accepted as exceptions, words refused as exceptions, each with its reason |
| `data/collisions-names.json` | bulk entries found identical to a real name (made ambiguous) |
| `data/exceptions-proposed.json` | what the false-positive finder proposed, before review |

Each entry carries: term, language, category, severity (1 to 4), certainty (ambiguity,
contextual, polysemous), the languages where it is ordinary, its collisions written out for a
person, the real words that contain it, and its source.

## How it was built

`tools/build_wiktionary.py` reads Wiktionary's 11 million records (Kaikki.org extraction) twice:
first every sense labelled a slur, offensive, derogatory or vulgar; then every ordinary word of
every language, to find collisions. A gloss that is itself an English slur ("faggot, poof") names
the target as surely as a description does. For the hate categories, the first pass also takes
each word's inflected forms from its own noun or adjective table (plural and cases: "Huren" from
"Hure"), its simplified Chinese spelling, and in Arabic the word with the glued article; a word
written by hand gets its forms too, unless it is ambiguous by hand. A form is
sought as a whole word only, gets its own collision check (Dutch "potten" is also "to pot"), and
carries its lemma's doubts: the form of an ambiguous word is ambiguous too. Words of two
ideographs or syllables (Chinese, Japanese, Korean) are kept; elsewhere a word needs three letters. `tools/find_false_positives.py` then checks every entry
against 670,742 real names, places and dictionary words that the benchmark never uses.

## What not to do with it

- Display it: it contains the worst words of 325 languages.
- Trust it word by word: nobody has read 48,000 entries. A word's group comes from
  Wiktionary's slur categories when it has one; when only a pattern on the English definition
  names the group (6,998 entries), the word is held for a person, never refused. Rare languages
  are the least reliable. Speakers' reviews are the most welcome
  contribution (see CONTRIBUTING.md).
- Use it to judge meaning: it recognises words, not intentions.

## Known limits

- Wiktionary's own weight: English has 12,069 entries, Polish 4,076, many languages a handful.
- Reclaimed uses are flagged only when Wiktionary says so.
- A collision in a rare language counts as much as one in Spanish.

## Licence

CC BY-SA 4.0, because part of it is derived from Wiktionary. See NOTICE.md.
