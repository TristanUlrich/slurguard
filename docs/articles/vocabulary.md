# A slur list for 325 languages, built from Wiktionary

*Part of the [slurguard articles](README.md). The datasheet is [docs/data.md](../data.md); the
counts are in [docs/vocabulary.md](../vocabulary.md).*

slurguard knows 49,066 entries in 325 languages. Nobody wrote them all one by one: a core of 795 was
written by hand or curated form by form (with codes and symbols), and 48,074 were extracted from
Wiktionary by a program. This article explains how, why the hard part was not finding slurs but finding
where they are innocent, and what the result is still bad at.

## Why Wiktionary

A list of slurs in 325 languages written by one team would be a list of the slurs that team knew.
Wiktionary is written by speakers, in the open, with sources, and it labels senses: a sense can be
marked *slur*, *offensive*, *derogatory*, *vulgar*, *ethnic slur*, filed in categories such as
"English ethnic slurs" or "Polish offensive terms". Kaikki.org (Tatu Ylonen's wiktextract)
publishes the whole of it as structured data: about 11 million records, 3.1 GB.

It is also the only source that says, for the same letters, what they mean in every other
language. That second property is the one that matters most.

## Two passes over 11 million records

`tools/build_wiktionary.py` reads the dump twice.

**Pass 1: every sense labelled as offensive.** For each one it keeps the word, its language, its
labels, its categories and its English definition. Each word is then classified:

- **Its group** (racism, homophobia, misogyny...) comes from Wiktionary's own slur categories
  when the word has one. When only the English definition suggests a group (a pattern on the
  gloss, like "a Black person" or "a gay man"), the word is **held**, never refused: 6,998 entries
  are in that situation. A nationality or a country named in a definition is not enough by
  itself: "a French person" is not a slur unless the sense is filed as an ethnic slur.
- **A gloss can be a slur itself.** Many definitions just give an English equivalent ("faggot,
  poof"). When the gloss names a hand-written English slur, it classifies the word as surely as a
  description, and it also gives the **severity**: the word inherits the severity of the English
  slur it is glossed by. Weak labels (*possibly offensive*, dated or archaic without a stronger
  tag) lower it.
- **Inflected forms** come from the word's own tables: plurals and cases (German *Huren* from
  *Hure*), the simplified Chinese spelling, the Arabic word with its glued article. Each form gets
  its own collision check and carries its lemma's doubts.

**Pass 2: every ordinary word of every language.** This is the pass that keeps people safe. For
each candidate entry it asks: is this exact string an ordinary word somewhere else? Dutch
*potten* is a slur and the verb "to pot". Spanish *negro* is a colour. If its own language mostly
uses it innocently, it is marked *polysemous* and never
active by default (that is how *apple* and *banana*, which are also slurs in some senses, stay
apples and bananas). If it is ordinary in another language, it becomes *contextual*: only active
when the project declares the slur's language.

## Then against real names

Wiktionary does not list every surname. So every entry is then run against 670,742 real names,
places and dictionary words (`tools/find_false_positives.py`), drawn from sources that the
benchmark never uses. An entry identical to a real name is made ambiguous and held instead of
refused; the names it collides with are written on the entry for the moderator to read.

Some decisions cannot be made by a program. Those are in two files a person edits:

- `data/collisions-names.json`: entries that are real names (a surname, a town), each with the
  names written out.
- `data/ordinary-words.json`: words a person has decided are ordinary (*good*, *gin*, *issue*,
  *juice*, *acoustic*; identity words like *queer* or *trans* that people use for themselves).
  These are never woken up, even when their language is declared, and their inflected forms
  follow.

## What the matching rule adds

Extraction is only half of safety. Bulk entries are matched as **whole words**. Only those that are
hate, not held, severe (4) or filed in a slur category, and seven letters or more, are also sought
inside other words. A word needs two real letters (vowel signs count, for Indic and Thai
scripts) or two ideographs. The full rules are in [how-it-works.md](../how-it-works.md).

## What came out

| | entries | of which hate |
|---|---|---|
| English | 12,069 | 2,787 |
| Polish | 4,076 | 1,645 |
| Finnish | 2,671 | 1,885 |
| Russian | 2,559 | 1,383 |
| Chinese | 1,998 | 271 |
| German | 1,573 | 296 |
| Spanish | 1,485 | 272 |
| French | 1,168 | 197 |
| Arabic | 660 | 618 |

48 languages have 100 entries or more. **203 have fewer than 10.** The distribution follows
Wiktionary's coverage and each language's inflections (every case of a Finnish slur is an entry),
not the world's hate.

## What it is still bad at

- **Nobody has read 48,000 entries.** The rules were checked on samples and on the benchmark, not
  word by word. Rare languages are the least reliable.
- **Transliterations are mostly missing.** Arabic, Russian and Chinese slurs typed in Latin
  letters, which is how they appear in most usernames, are rarely in Wiktionary as such. For Hindi
  and Urdu, `tools/build_romanized.py` turns the scholarly romanization Wiktionary gives each entry
  (cūtiyā) into the spellings people type (chutiya, chootiya), with the plural and oblique forms of
  nouns: 197 spellings, all held for a person, none refused. Verbs, mild insults and words that
  are mostly innocent are left out, as are spellings that are also English words or real names.
- **Caste slurs** are mostly missing for the same reason.
- **Severity is anchored on English.** A word's severity comes from labels and from the English
  slur it is glossed by, not from speakers of its language.
- **Reclaimed uses** are flagged only when Wiktionary says so.

The unseen half of HateCheck shows the result of all this: 33.5 % stopped in standard, 14.9 %
refused outright. More than any filter we measured, probably optimistic (see
[How the benchmark is built](benchmark.md)), and the number we most want to raise. By the run of
14 December 2026 the vocabulary had grown to 95,504 entries, and the same half stood at 56.3 %
stopped, 27.9 % refused.

## How it gets better

The most useful contribution to slurguard is a review of one language by a native speaker: a short
form per word (is it a slur, against whom, how strong, does it collide with a name or a word), two
reviewers per language, their agreement measured. Hindi and Urdu, Arabic, Turkish, Bengali,
Indonesian, Swahili and Vietnamese come first. See [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Read next

- [The Scunthorpe problem, measured](scunthorpe.md): why the second pass matters.
- [Three verdicts](three-verdicts.md): what happens to an entry once it matches.
