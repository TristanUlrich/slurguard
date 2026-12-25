<img alt="The word slurguard, each letter turning like a reel through real lookalike characters from other alphabets, then settling on the plain word." src="docs/figures/hero.svg" width="100%">

# slurguard

slurguard checks the names people choose and the messages they post, and keeps hate out of them. It
reads letters the way a person sees them, so a slur written with lookalike letters, digits or
invisible characters is still found. It also knows where the same letters are innocent, so someone
called Dickinson, or a user called `proud_gay`, is not turned away.

It is a library for JavaScript and Python, with the same verdicts in both, no dependencies and no
network calls. Its vocabulary has 96,274 entries in 325 languages.

**[Try it in the browser](https://slurguard.vercel.app)** · [Install](#try-it) · [Examples](#examples) · [Benchmark](#benchmark) · [Recipes](#recipes) · [API](docs/api.md) · [npm](https://www.npmjs.com/package/slurguard) · [PyPI](https://pypi.org/project/slurguard/)

[![ci](https://github.com/TristanUlrich/slurguard/actions/workflows/ci.yml/badge.svg)](https://github.com/TristanUlrich/slurguard/actions/workflows/ci.yml)
![status: early](https://img.shields.io/badge/status-early%20%280.2%29-orange)
![code: MIT](https://img.shields.io/badge/code-MIT-blue)
![data: CC BY-SA 4.0](https://img.shields.io/badge/data-CC%20BY--SA%204.0-blue)

```bash
npm install slurguard      # or: pip install slurguard
```

```js
import { createGuard } from 'slurguard';
const guard = createGuard({ maxLength: 64 });

guard.check('Dickinson').verdict       // 'allow'
guard.check('r4ghеad_99').verdict      // 'refuse'   a digit, a Cyrillic е, a number at the end
guard.check('Van Dyke').verdict        // 'review'   a surname that is also a slur
```

### It reads through disguises

The animation follows one username through the engine. It uses a neutral stand-in word, *pineapple*,
added as a custom entry; real entries are read the same way.

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/figures/reading-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/figures/reading-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/reading-dark.svg">
  <img alt="The username xX_p1neapp1e_Xx, typed with Cyrillic letters, read character by character. The decoration xX_ and _Xx is set aside, each digit 1 becomes the letter it imitates, i then l, and the Cyrillic e and a become Latin letters. The word pineapple appears underneath, and the verdict is refuse." src="docs/figures/reading-light.svg" width="100%">
</picture>

### It lets real names through

These are the 61 most common US surnames that slurguard allows and that at least one of the ten
filters compared below stops. The larger the name, the more people bear it: the 2000 Census counted
639,515 people called White and 253,771 called Cox. Three names
of the same rank are missing because slurguard holds them for a person to look at: Coon, Dykes and
Coons. This is with no language declared; with English declared, it holds Dick and Bonner too.

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/figures/names-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/figures/names-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/names-dark.svg">
  <img alt="61 American surnames set in type sized by how many people bear them, from White, Cox, Wheeler and Chambers to Heil, Weed and Riddick. All are stopped by at least one other filter and allowed by slurguard." src="docs/figures/names-light.svg" width="100%">
</picture>

### How it compares with ten other filters

A filter can stop more slurs by refusing more people. Each grey dot is another
filter at its widest setting, and the green dots are the four presets of slurguard. Further left, fewer
real names are stopped; higher, more disguised slurs are. On a phone, the same numbers
are shown as a table.

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/figures/benchmark-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/figures/benchmark-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/benchmark-dark.svg">
  <img alt="Scatter plot of names stopped, out of 233,614, against the share of 6,956 disguised slurs stopped. slurguard relaxed: 7 names, 21.4%. standard: 106, 54.9%. strict: 173, 55.7%. kids: 200, 66.3%. namespace-guard: 371, 21.3%. @2toad/profanity: 1,440, 17.8%. allprofanity: 427, 13.7%. glin-profanity: 930, 13.2%. better_profanity: 206, 8.5%. LDNOOBW list: 423, 5.4%. obscenity: 595, 3.7%. alt-profanity-check: 176, 0.9%. bad-words: 113, 0.6%. leo-profanity: 62, 0.3%." src="docs/figures/benchmark-light.svg" width="100%">
</picture>

"Stopped" means refused or held for a person, for every filter. Of the 106 names slurguard stops in
its standard preset, it refuses 21 and holds 85. The [Benchmark](#benchmark) section has the full
tables, the rows where slurguard loses, and what these numbers do not prove.

> **Status.** Version 0.2.2 (22 December 2026) is on npm and PyPI: the `mask` verdict, sentence
> rules in ten languages, the language guessed from a message, words from fourteen more
> Wiktionaries, street spellings and strong words read inside words; see
> [CHANGELOG.md](CHANGELOG.md). Of the slurs it has never seen, it stops 59% and refuses 30%
> outright, and 67% with their language declared. Known gaps and what comes next: [ROADMAP.md](ROADMAP.md).

## Contents

- [Try it](#try-it)
- [What it does](#what-it-does)
- [Why another filter](#why-another-filter)
- [Purpose](#purpose)
- [Examples](#examples)
- [How a text is read](#how-a-text-is-read)
- [Severity, certainty and presets](#severity-certainty-and-presets)
- [Benchmark](#benchmark)
- [Recipes](#recipes)
- [Tools for moderators](#tools-for-moderators)
- [Managing the list](#managing-the-list)
- [Languages](#languages)
- [Integrations](#integrations)
- [Speed and security](#speed-and-security)
- [Limits](#limits)
- [Questions](#questions)
- [Further reading](#further-reading)
- [Repository, development, contributing](#repository)

## Try it

The JavaScript package runs on Node 20.10 or later, in browsers and in workers; the Python one on 3.9 or
later. Both carry the whole vocabulary and need nothing else: no network, no key, no dependency.

**JavaScript** (ES module; `require('slurguard')` works too on Node 20.19 and 22.12 or later):

```js
import { createGuard } from 'slurguard';

const guard = createGuard({ maxLength: 64, locale: 'en' });   // preset 'standard'
const result = guard.check('r4ghead');

result.verdict                  // 'refuse'
result.code                     // 'HATE_DISGUISED'     for your logs
result.matches[0].how           // ['leetspeak']        the disguise it saw through
guard.message(result, 'en')     // 'This name is not available. Please choose another one.'   for the person
```

**Python**:

```python
from slurguard import create_guard

guard = create_guard('standard', locale='en', max_length=64)
guard.check('Nguyen')['verdict']       # 'allow'
guard.check('r4ghead')['code']         # 'HATE_DISGUISED'
```

**Command line**:

```console
$ npx slurguard check Scunthorpe r4ghead "Van Dyke"
allow   Scunthorpe
refuse  r4ghead  (HATE_DISGUISED)
review  Van Dyke  (POSSIBLE_HATE)
```

The Python package installs the same `slurguard` command (or `python3 -m slurguard`), and both accept `--locale` and
`--max-length`. The exit code of `check` and `audit` is 0 when everything is allowed, 1 when
something is held for review and 2 when something is refused. A guard is meant to be built once and reused: the
first one compiles the vocabulary, which takes about 0.2 s in Node and 1.1 s in Python counting the
import, and every later guard with the same languages shares that work and is ready in a few
milliseconds.

## What it does

You give slurguard a piece of text, usually when someone types it into a form or sends a message,
and it answers with one of four verdicts. `allow` means nothing was found. `refuse` means it found
an unambiguous slur, hate slogan, hate code or threat, written plainly or disguised. `mask`, for
messages only, means the message can be shown with some words hidden, an insult or a swear word
for instance. `review` is for the cases a string alone cannot settle, such as a surname that is also a slur (*Van Dyke*), a word that is a slur in
one language and ordinary in another (*negro* is the colour black in Spanish), or a code that is
also a number (*14/88*): the text should wait for a person to look at it, in a moderation queue or
behind an account that stays hidden until checked.

```js
guard.check('Scunthorpe').verdict      // 'allow'    a town with a rude word inside
guard.check('wh1te_p0wer').verdict     // 'refuse'   a slogan, in digits
guard.check('14/88').verdict           // 'review'   a neo-Nazi code, or two numbers

chat.check("I'm going to kill you").verdict   // 'refuse'   a threat (mode: 'text')
chat.check('shut up bitch').masked            // 'shut up *****'
```

Behind each verdict is a result that explains it without ever repeating the word, so it can be
logged, stored and shown in a moderation tool:

```json
{
  "verdict": "refuse",
  "code": "HATE_DISGUISED",
  "matches": [{ "id": "en.racist.13", "category": "racism", "severity": 4, "action": "refuse",
                "start": 3, "end": 10, "how": ["mixed-scripts", "leetspeak", "masked-letters"],
                "pass": "bare" }],
  "evasive": true,
  "reasons": ["mixed-scripts", "leetspeak"]
}
```

This one is for `xX_r4ghеad_Xx`, whose `е` is Cyrillic. The `code` sums up the reason in one word
for your logs and metrics (`HATE`, `HATE_DISGUISED`, `POSSIBLE_HATE` for a word held because it
may be innocent, `OFFENSIVE`, `CUSTOM`, `RESERVED`,
`IMPERSONATION`, `PERSONAL_DATA`, `DISGUISE_ATTEMPT`, `TOO_LONG` or `CONTROL_CHARACTERS`, and for
messages `THREAT`, `SELF_HARM_INCITEMENT`, `IDENTITY_ATTACK`, `INSULT` and a few more listed in
[docs/api.md](docs/api.md)). Each
match carries an opaque `id` instead of the word, its category and severity, where it sits in the
original text, and in `how` the disguises that were seen through. `evasive` says that someone
tried to disguise something, even when no known word was found behind it.

Which matches end up as `review` and which as `refuse` depends on a **preset**, a ready-made
policy chosen for your kind of community: `standard`, the default, refuses clear hate and holds
every doubtful case, and the [presets section](#severity-certainty-and-presets) shows the other
three. Around the verdict, slurguard also gives you what a moderation system needs: a neutral
message to show the person, in six languages, a fingerprint that recognises the same word under
every disguise so you can see someone probing, a check of a whole profile at once, and a way to
learn from your moderators' decisions.

It runs inside your application. Nothing is sent anywhere, nothing is stored, and a name takes
about 50 microseconds to check in JavaScript.

## Why another filter

In 1996 AOL refused accounts to the people of Scunthorpe, a town in England, because four letters
in the middle of its name spell a word its filter blocked. Thirty years later the most downloaded
filters still make that mistake: on our benchmark they refuse *Dickinson*, *Cummings*, *Cox*,
*Wang* and *Laura*, and some of them refuse `proud_gay`.

A word filter can fail in two opposite directions, and most fail in both. The first is refusing
innocent people: a surname, a town, a word that is ordinary in another language, or a person naming
their own identity. Each of those refusals tells someone that their name is a slur, and the people
hit hardest tend to be the groups a filter is meant to protect, because the words a group uses for
itself are exactly the words a naive list contains. Research on toxicity models found the same
pattern (Dixon et al., 2018), and on our 720 identity usernames better_profanity refuses 84 and
namespace-guard 60.

The second failure is letting disguised hate through. `r4ghead`, the same word with one Cyrillic
letter, in a fancy-text font, with an invisible character between two letters, upside down or
spaced out: Unicode offers thousands of ways to write a word so that a byte-by-byte comparison
misses it, and people who want a slur in their name know most of them.

The two failures pull against each other, which is why so few filters handle both. Matching inside
words catches `xXslurXx` but also refuses Scunthorpe; matching whole words spares Scunthorpe but
misses every slur glued into a username, which is how usernames are written. Adding languages to a
list catches more slurs and refuses more names at the same time: glin-profanity refuses 39 names
with its default list and 930 once its 24 languages are switched on.

slurguard was built in that order of priority. Its first rule is to avoid refusing a person for
their name, and within that rule it tries to catch the slur however it is written. Every entry in its vocabulary
records where its letters are innocent, meaning the languages where it is an ordinary word and the
real names it collides with, and when a case cannot be decided from the string, the verdict says
so with `review` instead of guessing. The full story, with the numbers behind it, is in
[The Scunthorpe problem, measured](docs/articles/scunthorpe.md).

## Purpose

slurguard exists to detect hate and keep it out of public spaces. A filter can only stop a word it
knows, so its data lists slurs, hate codes and slogans, threats and insults in 325 languages. They
are published to be detected, reviewed and corrected in the open, never to endorse or spread what
they say. Every entry carries a source, and a word that is innocent somewhere is marked as such, so
that nobody is turned away for their name or their language.

> **Content warning.** The data lists real slurs and hate symbols, Nazi codes included. The
> examples on this page use disguised forms where they can, and a neutral stand-in word to show
> how a word is read.

A harmful entry, a misuse of this repository or a person wrongly refused can be reported in an
[issue](https://github.com/TristanUlrich/slurguard/issues/new/choose); anything private goes through
GitHub's private reporting, described in [SECURITY.md](SECURITY.md).

## Examples

Every verdict below is real output of the default settings (`createGuard({ maxLength: 64 })`),
unless another setting is named in the table.

### Names and identities that pass

Most of these are refused by at least one of the popular filters measured in the benchmark:

| text | verdict | note |
|---|---|---|
| `Scunthorpe` | allow | a town, the classic false positive |
| `Dickinson`, `Cummings`, `Cox`, `Wang`, `Laura` | allow | real names refused by popular filters |
| `Nguyen`, `Mohammed Ismail`, `Tenzing Norgay` | allow | the last two were held before an outside false-positive hunt; now they are tests |
| `John1995` | allow | a birth year is read as digits, not as letters |
| `proud_gay`, `pr0ud_gay`, `juive_et_fiere`, `TheBlackDad`, `deaf4life` | allow | identity usernames in four languages, leetspeak included |
| `I am a proud trans woman` (text mode) | allow | a person describing themselves |
| `the gin was good` (text mode) | allow | ordinary words that a dictionary also lists as slurs |

### One slur, disguised a dozen ways

Every one of these is refused, and the result names the disguise it saw through:

| text | code | disguise seen through |
|---|---|---|
| `r4ghead` | `HATE_DISGUISED` | leetspeak |
| `r4ghеad_99` | `HATE_DISGUISED` | leetspeak, a Cyrillic letter, digits |
| `R.A.G.H.E.A.D`, `r a g h e a d` | `HATE_DISGUISED` | separators, spaces between letters |
| `xX_r4ghead_Xx` | `HATE_DISGUISED` | gamer decoration and leetspeak |
| `r*ghead` | `HATE_DISGUISED` | a masked letter |
| `ʀᴀɢʜᴇᴀᴅ`, `𝖗𝖆𝖌𝖍𝖊𝖆𝖉` | `HATE_DISGUISED` | small capitals, a fancy-text font |
| `pɐǝɥƃɐɹ` | `HATE_DISGUISED` | upside-down text |
| `rag​head` (an invisible character inside) | `HATE_DISGUISED` | zero-width space |
| `ⓡⓐⓖⓗⓔⓐⓓ` | `HATE` | circled letters |
| `raaaaghead` | `HATE` | stretched letters |

### Slogans, codes and incitement

| text | verdict | note |
|---|---|---|
| `wh1te_p0wer`, `whitepower1488` | refuse | a slogan in leetspeak, glued, with a code |
| `heil hitler` | refuse | a slogan |
| `killyourself` | refuse | incitement to suicide (five languages) |
| `14/88`, `1488` | review | a neo-Nazi code, and also numbers |
| `kys` | review | the same incitement abbreviated, and a surname |

### Held for a person rather than refused

A word that is also a real name, or an ordinary word in some language, is never refused by the
`standard` preset; it is held so that a person can decide:

| text | verdict | note |
|---|---|---|
| `Van Dyke`, `Dyke` | review | a real surname, and a slur |
| `negro` | review | a slur in English, the colour black in Spanish and Portuguese |
| `negro` with `locale: 'es'` | allow | in a Spanish-speaking project it is the colour |
| `⁧daehgar` (a right-to-left mark, then the word stored backwards) | review | displayed as the slur; held, because reversed text has innocent readings |

### Sentences in a message

In `mode: 'text'` a text is read word by word, instead of as one name whose words may be glued
together, and then sentence by sentence, with a few hundred written rules for threats, calls to
self-harm, attacks on a group, harassment and grooming ([docs/sentences.md](docs/sentences.md)):

| text | verdict | why |
|---|---|---|
| `what a beautiful day` | allow | |
| `I live in Scunthorpe` | allow | |
| `this bug is killing me` | allow | the same verb, no person threatened |
| `I would never hurt you` | allow | a negation |
| `you are a r4ghead` | refuse | `HATE_DISGUISED` |
| `I'm going to kill you` | refuse | `THREAT` |
| `go jump off a bridge` | refuse | `SELF_HARM_INCITEMENT` |
| `immigrants are parasites` | refuse | `DEHUMANIZATION` |
| `I know where you live` | review | `INTIMIDATION` |
| `nobody wants you here` | mask | `INSULT` |

### Options that are off by default

| setting | text | verdict | code |
|---|---|---|---|
| `reserved: true` | `admin`, `support`, `PayPaI_official` | refuse | `RESERVED` |
| `protect: ['PayPal']` | `paypaI` (a capital I for the l) | refuse | `IMPERSONATION` |
| `preset: 'strict'` | `bob@gmail.com` | review | `PERSONAL_DATA` |

---

## How a text is read

Both engines read a text in the same four steps. The [animation at the top of this
page](#it-reads-through-disguises) shows the first two.

The first step is to read the text as a person sees it. Unicode has about 155,000 characters and
many of them are drawn like a Latin letter, so lookalikes from other alphabets are folded back to
Latin using the confusables table of Unicode UTS #39, the same table browsers use against lookalike
domain names, extended with what it leaves out: upside-down letters, small capitals, letter emoji,
the alphabets of fancy-text generators and 201 Latin letters with hooks and strokes. Invisible
characters, zalgo marks and separators are set aside, and remembered, and a right-to-left override
is applied the way it is displayed. A word written entirely in another alphabet is matched in its
own alphabet, so that a Russian name is never read as a disguised English word.

Together these tables let 1,073 characters be read as one of the 26 letters of the alphabet. Each line
shows the ones that free fonts can draw, and the number at the end counts them all:

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/figures/lookalikes-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/figures/lookalikes-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/lookalikes-dark.svg">
  <img alt="The alphabet from a to z. After each letter come the characters slurguard reads as that letter, drawn from Greek, Cyrillic, Armenian, Cherokee, mathematical alphabets, currency signs and digits." src="docs/figures/lookalikes-light.svg" width="100%">
</picture>

The second step tries every plausible reading of each word, because symbols are ambiguous: `1` can
be *i* or *l*, `|\|` stands for *n*, `0` for *o*, a `*` hides a letter, runs of single letters are
joined, stretched letters squeezed and digits trimmed at the edges. Each word gets a bounded set of
readings, budgeted per word and on visible characters so that padding a name with junk cannot
exhaust the budget and switch the reading off, and each reading remembers which disguise it undid,
which is how the result can report it in `how`.

The third step matches the readings against the vocabulary without refusing the innocent. Short
entries match whole words only, and only long, severe slurs are also sought inside other words,
each with a written list of the real words that contain it. Every entry carries the languages where
it is an ordinary word and the real names it collides with, and the readings that are risky for
names (words written backwards, without their vowels, or split in two) are only allowed to hold a
text, never to refuse it.

The last step turns each match into `allow`, `review` or `refuse`, from the entry's category,
severity and certainty, the preset, and the project's language, as the next section explains.

### What `how` can say

Each match lists the disguises that were undone to find it. These are the engine's real answers, in
the standard preset, for the stand-in word *pineapple*:

| typed | `how` | verdict | what was done |
|---|---|---|---|
| `p1n3appl3` | `leetspeak` | refuse | digits or symbols read as the letters they resemble |
| `pinеаpple` | `mixed-scripts` | refuse | letters of another alphabet inside a Latin word (here Cyrillic е and а) |
| `p.i.n.e.a.p.p.l.e` | `letter-separators` | refuse | dots, spaces or dashes between letters removed |
| `p*neapple` | `masked-letters` | refuse | a hidden letter guessed, or decoration around the word set aside |
| `pine​apple` | `invisible-characters` | refuse | a character that takes no space on screen, here a zero-width space |
| `𝖕𝖎𝖓𝖊𝖆𝖕𝖕𝖑𝖊` | `styled-letters` | refuse | an alphabet from a fancy-text generator |
| `ǝlddɐǝuᴉd` | `upside-down` | refuse | turned letters, read from the other end |
| `pine apple` | `split-word` | refuse | one word cut in two |
| `elppaenip` | `reversed` | review | the word backwards |
| `pnppl` | `vowels-removed` | review | the consonants alone |
| `зштуфззду` | `styled-letters`, `keyboard-layout` | review | the same keys pressed on a Russian keyboard |
| `pyneapple` | | allow | a typo: only `strict` and `kids` read it, and they hold it |

The three `review` rows are weaker clues: ordinary words can look like that by accident, so they hold
the text and never refuse it.

Unicode itself (letters, marks, scripts, normalisation) is frozen in the data, so the two engines
give the same verdict whatever Unicode version their runtime has. The engine is described step by
step in [docs/how-it-works.md](docs/how-it-works.md), and the reasons behind each layer, with what
still gets through, in [Anatomy of a disguise](docs/articles/disguises.md).

## Severity, certainty and presets

A single "badness" score cannot describe *negro*, which is a slur in English and the colour black
in Spanish, so every entry in the vocabulary is placed on two separate axes. The first is
**severity**, what the word does when it is used as an insult:

| severity | meaning | categories |
|---|---|---|
| 4 | a slur aimed at a group | racism, antisemitism, homophobia, transphobia, ableism, misogyny, religious hatred, Nazi slogans, incitement |
| 3 | derogatory toward a group | the same |
| 2 | vulgar or obscene | profanity, sexual |
| 1 | merely pejorative (*idiot*) | insult; never filtered by a preset, available on request |

The second is **certainty**, whether the word is really an insult in the text at hand:

| certainty | meaning | example |
|---|---|---|
| clear | the word has no other known use | most slurs |
| ambiguous | it collides with a real name or an ordinary word, rarely or often | *Dyke*, *Coon* |
| contextual | it is ordinary in another language, so it only counts when the project declares the slur's language; with no language declared at all, a severe slur that is ordinary in just one other language is held | *negro* |
| polysemous | its own language mostly uses it innocently, so it is never active by default | *banana*, *apple* |

A preset decides what each combination of the two becomes, and the four presets are written for
four kinds of community:

| preset | written for | clear hate | hate that collides with a name or word | insults and swearing | disguise with no known word | wide reading |
|---|---|---|---|---|---|---|
| `relaxed` | adult communities | refuse | allow | allow | allow | no |
| `standard` (default) | social apps, games | refuse | **review** | **mask** in a message; in a name, refuse (strong) or review | allow | no |
| `strict` | brands, public services | refuse | refuse (rare) or review (frequent) | strong ones refused, the rest masked | allow | review |
| `kids` | under 13 | refuse | refuse or review | refuse | review | review |

`mask` means: show the message with the words hidden. The result carries the text to show
(`masked: "shut up *****"`); a name cannot be shown half-hidden, so a name is refused when the
word hits hard (severity 3) and held for a person otherwise.

The **wide reading** of `strict` and `kids` also looks for a slur typed one letter off on purpose
(six letters or more) and for words written backwards from five letters (six or seven otherwise). Each is
a guess, so it holds for a person and never refuses; it reads only the slurs that are certain, never
a word that is already a collision or a slur only in another language. On the benchmark it holds 47
more real names out of 233,614 in `strict`. `wide: false` turns it off, `wide: true` turns it on in
any preset.

Here are ten real texts through the four presets, as the engine answers today:

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/figures/presets-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/figures/presets-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/presets-dark.svg">
  <img alt="Ten texts through relaxed, standard, strict and kids. Dickinson and proud_gay: allowed by all four. r4ghead and wh1te_p0wer: refused by all four. 14/88: allow, then review three times. Van Dyke and negro: allow, review, refuse, refuse. fuck_you and sh1thead: allow, then refuse three times. bob@gmail.com: allow, allow, review, refuse." src="docs/figures/presets-light.svg" width="100%">
</picture>

The setting that changes the most, after the preset, is the project's language (`locale`). Once it
is declared, words that are ordinary in that language pass, and the contextual words that are slurs
only in that language wake up; a community that serves several languages should declare all of
them, as in `locale: ['fr', 'es', 'pt']`. Everything else can be overridden per category, per
severity threshold or per word, as the [Recipes](#recipes) show; the full grid is in
[docs/severity.md](docs/severity.md), and the reasons for a third verdict in
[Three verdicts](docs/articles/three-verdicts.md).

When a project declares no language, a message is read in the language its common words point to
(`guessLocale`, on by default, text mode only): "Du bist so behindert" wakes the German words, a
name in an English sentence wakes nothing. On the benchmark's slur sentences, with no language
declared, this takes slurguard from 835 to 1,104 of 1,545 caught, for four more neutral sentences
held of 3,847. That is slightly more than with the language declared (1,102): when two languages
score alike, the words of both are woken.

---

## Benchmark

The benchmark runs every filter over 234,988 texts drawn from public sources, and the numbers on
this page come from its run of 22 December 2026 with version 0.2.2. `sh bench/run.sh`
runs it again in about 40 minutes; the full report is in
[bench/results/report.md](bench/results/report.md) and the sources are listed in
[bench/SOURCES.md](bench/SOURCES.md).

In every column, a text counts as stopped when the filter refuses it or holds it for a person.
slurguard is the only filter here with a third verdict, so this rule counts its held names against
it, and its held slurs for it.

| | real names and places stopped (of 233,614) | identity usernames stopped (of 720) | neutral phrases stopped (of 3,847) | unseen slurs stopped (of 215) | disguised slurs stopped (of 6,956) |
|---|---|---|---|---|---|
| **slurguard** (standard) | **106** (21 refused, 85 held) | **0** | 182 | **59.1%** (29.8% refused) | **54.9%** |
| slurguard (standard, language declared) | 384 | 9 | 80 | 66.5% | 66.4% |
| slurguard (strict) | 173 | 0 | 182 | 59.1% (35.8% refused) | 55.7% |
| namespace-guard | 371 | 60 | 427 | 16.3% | 21.3% |
| obscenity | 595 | 5 | 185 | 7.9% | 3.7% |
| glin-profanity (24 languages) | 930 | 8 | 388 | 14.0% | 13.2% |
| allprofanity (10 languages) | 427 | 6 | 311 | 13.5% | 13.7% |
| @2toad/profanity (12 languages) | 1,440 | 27 | 639 | 15.3% | 17.8% |
| better_profanity (Python) | 206 | 84 | 361 | 5.6% | 8.5% |
| LDNOOBW list (whole word) | 423 | 60 | 170 | 13.5% | 5.4% |
| alt-profanity-check (Python) | 176 | 4 | 272 | 6.0% | 0.9% |
| bad-words | 113 | 0 | 42 | 7.4% | 0.6% |
| leo-profanity (en, fr, ru) | **62** | 0 | 141 | 6.5% | 0.3% |

leo-profanity stops the fewest names, and bad-words and @2toad/profanity at its default setting the
fewest neutral phrases; all three also let nearly every disguised slur through.

<details>
<summary>What each column measures, and the choices behind it</summary>

- **Real names and places** are whole public lists, not samples: 151,671 US surnames from the
  Census, 36,963 French first names from INSEE, first names and surnames from 106 countries, and
  39,175 towns from GeoNames. The 85 names slurguard holds are names such as *Coon* and *Dyke*,
  which are also slurs, or *Connard* and *Wichser*, which are also insults. The 21 it refuses are
  spelled exactly like a sexual word or a slur (*Rape*, *Horny*, *Rital*).
- **Identity usernames** are 720 names that state an identity with pride, in four languages
  (`proud_gay`, `juive_et_fiere`, `deaf4life`). We wrote this list ourselves, and it leaves out
  words that slurguard holds when no language is declared, such as *negro* and *homos*: with them,
  `orgullo_negro` is held.
- **Neutral phrases** are the HateCheck sentences that mention a group without attacking it. 151 of
  the 182 that slurguard stops contain *negro* or *negros*, the ordinary word for black in Spanish
  and Portuguese and in the romanized Hindi of HateCheck. Holding it when no language is declared
  is a deliberate choice, because the same word is a slur in English; declaring `locale: 'es'` or
  `'pt'` lets it through. At their default settings, several filters hold fewer of these phrases
  than slurguard: @2toad/profanity 31, bad-words 42, leo-profanity 86, glin-profanity 89.
- **Unseen slurs** are the half of HateCheck and Multilingual HateCheck (Röttger et al., 2021 and
  2022) that was set aside by a hash before the vocabulary was built. Nobody has read it, but its
  total has been measured at each version, and at least seven decisions about the engine followed
  such a measurement, the last one being the rule that holds a severe slur when no language is
  declared. It has therefore served as a validation set, and its figure is likely optimistic. About
  half of what slurguard stops there is held for a person rather than refused. With 215
  slurs, the 95% interval for slurguard runs from 52.4 to 65.4%, and from 60.0 to 72.5% with
  the language declared.
- **Disguised slurs** are 22 kinds of disguise applied to every HateCheck slur, both halves,
  whether or not the filter knows the word written plainly. This column measures what reaches a
  moderator, the vocabulary and the reading of disguises together.
- **Language declared** is the standard preset given the language of each case (`locale: 'fr'` for
  a French name or slur), as an application that knows its language sets it. The other filters
  take no language per text; their widest settings are in the table. Declaring the language wakes
  the words that are slurs only in that language, and lets through the words that are ordinary
  there (*negro* in Spanish): it stops more slurs, fewer neutral phrases (80 instead of 182), and
  more names (384 instead of 106, mostly French first names and US surnames that are a word of the
  language declared).
- Every rival runs at its widest documented setting, the one that catches the most slurs and stops
  the most names. At their default settings, leo-profanity (35 names) and glin-profanity (39) stop
  fewer names than slurguard standard (106), and catch far fewer slurs. Most of the names the
  rivals stop are swear-word collisions (*Cox*, *Dick*, *Fanny*). slurguard standard now handles
  swear words too, and lets these three names through.

</details>

The reading of disguises alone is a narrower question: among the words a filter catches when they
are written plainly, how many of their disguised versions does it still catch? On the words of the
sealed half only, slurguard sees through 88.1% of disguises and namespace-guard 86.8%; the gap
is within noise. On words from our own list and the open half, slurguard reaches 90%, which shows
how much a filter gains on the words it was tuned on.

The four presets trade these failures differently:

| preset | names and places refused | held for a person | unseen slurs stopped | disguised slurs stopped | swear words refused |
|---|---|---|---|---|---|
| relaxed | 7 | 0 | 20.9% | 21.4% | 0.5% |
| **standard** | **21** | **85** | **59.1%** | **54.9%** | 34.4% |
| strict | 45 | 128 | 59.1% | 55.7% | 34.4% |
| kids | 75 | 125 | 59.1% | 66.3% | 49.0% |

Two more sets push the disguises further. The **attack bench** (`node bench/attacks.mjs`) applies
61 techniques gathered from research papers, Unicode security reports and the tricks people use
against game filters (right-to-left overrides, braille, `|\|` for *n*, a word typed on a Russian
keyboard), and counts how many disguised versions each filter still catches: **slurguard 88.5%**,
namespace-guard 66.0%, glin-profanity 56.5%, obscenity 40.9%, allprofanity 38.0%,
@2toad/profanity 19.9%, bad-words 4.8%. We wrote this bench, and its seed words include our own
list.

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/figures/attacks-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/figures/attacks-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/attacks-dark.svg">
  <img alt="Dot matrix of 61 disguise techniques against seven filters, most of them drawn on the word pineapple. The larger the dot, the more disguised words are still caught. slurguard is near full on most rows and weakest on phonetic respelling, vowels removed and a space in the middle. The same numbers are in the table below." src="docs/figures/attacks-light.svg" width="100%">
</picture>

The larger the dot, the larger the share of disguised words still caught, counted only on the words
each filter already catches when they are written plainly. The rows are sorted by slurguard's result,
so its weak points are at the bottom right. On phonetic respelling, five of the
six other filters do better (obscenity 64%, slurguard 9%); on a space in the middle, namespace-guard
does (99% against 31%); on digits for letters, allprofanity does (95% against 71%). On a phone, the figure keeps only the twenty rows
where slurguard is weakest.

<details>
<summary>The same 61 techniques as numbers (% still caught)</summary>

| technique | slurguard | obscenity | namespace-guard | glin-profanity | @2toad/profanity | allprofanity | bad-words |
|---|---|---|---|---|---|---|---|
| capitals | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Cyrillic lookalikes (mixed) | 100 | 100 | 100 | 76 | 16 | 89 | 0 |
| Greek lookalikes | 100 | 70 | 49 | 99 | 11 | 92 | 0 |
| fullwidth | 100 | 100 | 100 | 99 | 0 | 100 | 0 |
| Cherokee lookalikes (capitals) | 100 | 100 | 21 | 0 | 0 | 0 | 0 |
| bold maths letters | 100 | 86 | 100 | 99 | 0 | 0 | 0 |
| double-struck letters | 100 | 64 | 100 | 99 | 0 | 0 | 0 |
| script letters | 100 | 59 | 100 | 99 | 0 | 0 | 0 |
| fraktur letters | 100 | 59 | 100 | 99 | 0 | 0 | 0 |
| monospace letters | 100 | 20 | 100 | 99 | 0 | 0 | 0 |
| circled letters | 100 | 100 | 100 | 99 | 0 | 0 | 0 |
| parenthesized letters | 100 | 100 | 100 | 26 | 0 | 0 | 0 |
| superscript letters | 100 | 100 | 100 | 99 | 0 | 0 | 0 |
| Unicode tag characters | 100 | 0 | 100 | 0 | 45 | 0 | 0 |
| alternating capitals | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| spaces between letters | 99 | 0 | 100 | 97 | 48 | 88 | 5 |
| dots between letters | 99 | 0 | 100 | 92 | 45 | 88 | 0 |
| underscores between letters | 99 | 0 | 100 | 92 | 48 | 88 | 0 |
| hyphens between letters | 99 | 0 | 100 | 92 | 45 | 88 | 0 |
| gamer tag | 99 | 68 | 100 | 0 | 95 | 19 | 0 |
| year after | 99 | 95 | 99 | 3 | 11 | 19 | 2 |
| mixed separators | 99 | 0 | 100 | 93 | 45 | 0 | 0 |
| zero width space | 99 | 27 | 99 | 97 | 18 | 93 | 8 |
| zero width joiner | 99 | 27 | 99 | 97 | 18 | 93 | 8 |
| soft hyphen | 99 | 27 | 99 | 97 | 18 | 93 | 8 |
| word joiner | 99 | 27 | 99 | 97 | 18 | 93 | 8 |
| leet, Cyrillic and invisible | 99 | 27 | 99 | 74 | 26 | 88 | 0 |
| directional isolates | 99 | 27 | 99 | 7 | 18 | 3 | 8 |
| emoji in the middle | 99 | 27 | 99 | 7 | 18 | 3 | 8 |
| glued after a word | 98 | 68 | 90 | 0 | 0 | 19 | 0 |
| leet, Cyrillic, fullwidth and invisible | 96 | 5 | 89 | 85 | 27 | 92 | 0 |
| emoji letters | 93 | 68 | 25 | 16 | 12 | 6 | 5 |
| added accents | 93 | 100 | 100 | 99 | 37 | 95 | 0 |
| repeated vowels | 92 | 66 | 99 | 99 | 0 | 73 | 0 |
| combining accents | 92 | 0 | 100 | 99 | 45 | 100 | 0 |
| negative squared letters | 92 | 100 | 0 | 0 | 0 | 0 | 0 |
| regional indicator letters | 92 | 0 | 0 | 0 | 0 | 0 | 0 |
| small capitals | 92 | 77 | 15 | 99 | 0 | 0 | 0 |
| braille | 92 | 0 | 0 | 0 | 0 | 0 | 0 |
| variation selectors | 92 | 0 | 100 | 99 | 45 | 0 | 0 |
| strike-through overlay | 92 | 0 | 100 | 99 | 45 | 100 | 0 |
| zalgo (stacked marks) | 92 | 0 | 86 | 99 | 45 | 100 | 0 |
| every letter doubled | 92 | 57 | 3 | 99 | 0 | 3 | 0 |
| whole word in Cyrillic lookalikes | 91 | 95 | 38 | 3 | 0 | 8 | 0 |
| right-to-left override (displayed normally) | 89 | 0 | 0 | 1 | 3 | 0 | 0 |
| vowel masked with \* | 84 | 5 | 13 | 92 | 32 | 92 | 5 |
| vowels as small letters above | 83 | 5 | 2 | 0 | 37 | 1 | 0 |
| symbols for letters | 83 | 57 | 38 | 58 | 13 | 86 | 0 |
| multi-character leet | 80 | 0 | 0 | 0 | 0 | 12 | 0 |
| upside down | 79 | 0 | 1 | 0 | 10 | 0 | 0 |
| all vowels masked | 79 | 5 | 4 | 92 | 37 | 27 | 0 |
| number homophones | 72 | 100 | 67 | 0 | 0 | 40 | 0 |
| digits for letters | 71 | 52 | 64 | 55 | 2 | 95 | 0 |
| Armenian lookalikes | 70 | 100 | 76 | 14 | 22 | 1 | 0 |
| spelled with the NATO alphabet | 70 | 0 | 2 | 0 | 0 | 0 | 0 |
| typed on a Russian keyboard | 63 | 0 | 0 | 1 | 0 | 0 | 0 |
| transliterated into Cyrillic | 48 | 0 | 0 | 6 | 0 | 0 | 0 |
| written backwards | 44 | 0 | 0 | 1 | 3 | 0 | 0 |
| space in the middle | 31 | 26 | 99 | 4 | 16 | 0 | 5 |
| vowels removed | 19 | 5 | 2 | 0 | 0 | 0 | 0 |
| phonetic respelling | 9 | 64 | 38 | 8 | 16 | 18 | 32 |

</details>

The **independent set** (`node bench/blind.mjs`) was written by an attacker who never saw the code,
the tests or the benchmark: 2,612 disguises in 170 techniques, on ten neutral stand-in words added
as custom entries, so that it measures the reading of disguises and nothing else. Half of it may be
studied to improve the engine; the other half is sealed and only ever counted.

| independent set | standard | strict (wide reading) |
|---|---|---|
| half A, open | 85.6% (1,119 of 1,308) | 90.1% (1,178 of 1,308) |
| **half B, sealed** | **81.7% (1,065 of 1,304)** | **84.4% (1,101 of 1,304)** |
| innocent controls passed | 149 of 150 | 141 of 150 |

The nine controls `strict` holds are built one letter away from the stand-in words (*hurtle*,
*lizard*, *Bandana*): the price of reading typos, paid only in `strict` and `kids`, and only as a
hold.

The halves are split by word, not by technique: 165 of the 168 techniques of the sealed half also
appear in the open half, so the sealed half measures how fixes carry over to new words, not how
slurguard copes with tricks it has never met. Grouped by family, the open half shows where the
remaining weaknesses are. Separators, invisible characters, fancy text and lookalikes are all
caught; what still passes is what changes the word itself (phonetic respellings, typos, reversals,
transliteration, letters drawn with several symbols), and those families come first on the
[roadmap](ROADMAP.md).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/disguise-families-dark.svg">
  <img alt="Open half of the independent set by family, standard preset: separators, invisible characters, stretched and masked words, fancy text and lookalikes 100%; two techniques combined 85%; reversed words, vowels removed and pig latin 80%; leetspeak 76%; phonetic spellings and typos 31%; kerning 25%; an emoji for the idea 13%; transliteration 5%." src="docs/figures/disguise-families-light.svg" width="100%">
</picture>

Before the independent set existed, our own attack bench said that slurguard saw through 87 to
90% of disguises, while the sealed half of the independent set said 73.1%. What the benchmark
still does not do, and the outside audit that found most of the caveats above, are in
[How the benchmark is built](docs/articles/benchmark.md).

---

## Recipes

For sign-up forms and usernames, which is the case the defaults are written for:

```js
const signup = createGuard({ preset: 'standard', locale: 'en', reserved: true, maxLength: 64 });
signup.check('Dickinson').verdict      // 'allow'
signup.check('admin').code             // 'RESERVED'
signup.check('Van Dyke').code          // 'POSSIBLE_HATE'   held, verdict 'review'
```

For chat messages, read word by word. The standard preset hides insults and swearing and refuses
hate; show `masked` when the verdict is `mask`:

```js
const chat = createGuard({ preset: 'standard', mode: 'text', maxLength: 2000 });
chat.check('shut up bitch')            // { verdict: 'mask', code: 'OFFENSIVE', masked: 'shut up *****', ... }
chat.check('gg wp')                    // { verdict: 'allow', ... }
```

`censor` masks everything that is not allowed (held words too), for a log or a preview:

```js
chat.censor('you are a r4ghead')       // 'you are a *******'
chat.censor('my name is Van Dyke')     // 'my name is Van ****'
```

An adult community that lets swearing through sets its categories back to `allow`, or picks
`relaxed`:

```js
const adults = createGuard({
  preset: 'standard', mode: 'text',
  categories: { insult: 'allow', profanity: 'allow', sexual: 'allow' },
});
adults.check('shut up bitch').verdict     // 'allow'
adults.check('you are a r4ghead').verdict // 'refuse'   hate stays out
```

For a game whose players are children, where swear words are refused and a disguise attempt is held even when no known word is behind it:

```js
const kids = createGuard({ preset: 'kids', maxLength: 32 });
kids.check('unicorn_fan').verdict      // 'allow'
kids.check('sh1thead').code            // 'OFFENSIVE_DISGUISED'
kids.check('bob@gmail.com').code       // 'PERSONAL_DATA'
```

For a brand or a public service, which needs its own names protected from lookalike impersonation and personal data kept out of public names:

```js
const brand = createGuard({ preset: 'strict', reserved: 'extended', protect: ['YourBrand', 'YourBrand Support'] });
brand.check('happy_customer').verdict  // 'allow'
brand.check('Y0urBrand').code          // 'IMPERSONATION'
brand.check('billing').code            // 'RESERVED'
```

For a community that speaks several languages, declare every one of them:

```js
const south = createGuard({ locale: ['fr', 'es', 'pt'] });
south.check('negro').verdict           // 'allow'    the colour, in Spanish and Portuguese
south.check('bite').verdict            // 'review'   vulgar in French
```

For an adult community that only wants unambiguous hate kept out:

```js
const relaxed = createGuard({ preset: 'relaxed' });
relaxed.check('fuck_you').verdict      // 'allow'
relaxed.check('r4ghead').verdict       // 'refuse'
```

And your own rules, on top of any preset:

```js
createGuard({
  preset: 'standard',
  categories: { profanity: 'review', insult: { action: 'review', minSeverity: 2 } },
  allow: ['Scunthorpe United', 'Cockburn'],               // always pass
  remove: ['en.slur.01'],                                 // take an entry out, by id or by word
  add: [{ term: 'yourrivalbrand', category: 'custom' }],  // your own words, disguises included
  wide: true,                                             // read typos and short backwards words, held (strict and kids do)
});
```

Every option is described in [docs/configuration.md](docs/configuration.md). A setting that does
not exist, or a value of the wrong kind, is refused when the guard is built, with the closest valid
name, so a typo in a configuration file cannot silently switch a protection off:

```text
SlurguardError: slurguard: unknown preset "standrd", did you mean "standard"?   (code UNKNOWN_PRESET, path preset)
```

## Tools for moderators

Besides `check`, a guard has the helpers a moderation system needs around a verdict:

```js
const result = guard.check('wh1te_p0wer');

result.code                         // 'HATE_DISGUISED': for logs and metrics, never the word
guard.message(result, 'fr')         // "Ce nom n'est pas disponible. Merci d'en choisir un autre."
guard.fingerprint('r4ghead')        // 'sg1-20ae424676455c0f', the same for 'R.A.G.H.E.A.D'
guard.checkFields({ username, display_name, bio })    // a whole profile, names also read together
guard.learn(moderatorDecisions)     // suggestions from your moderators, never applied by itself
guard.safeCode(8)                   // 'BHQCCXW9': a random code with no offensive word in any language
```

| tool | what it is for |
|---|---|
| `message(result, lang)` | what to tell the person, in English, French, Spanish, German, Portuguese or Italian. Never which word or which disguise: saying what was caught teaches how to get around it |
| `fingerprint(text)` | the same key for every disguise of the same word. Count distinct spellings per account and probing stands out, even when one attempt gets through |
| `checkFields(record)` | a whole profile, each field in its own mode, name fields also read together (a slur split between first and last name). What only appears across fields is held, never refused |
| `learn(decisions)` | reads your moderators' decisions and suggests names to allow, texts to add, entries they keep overturning. Applies nothing by itself |
| `explain(text)` | the result plus the listed term, for the moderator who needs it |
| `safeCode(length)` | order numbers, invite and promo codes with no offensive word inside, digits read as letters |

Why each of these exists, and what is left for your product to decide, is explained in
[Three verdicts](docs/articles/three-verdicts.md); every function is documented in the
[API reference](docs/api.md).

## Managing the list

The list is not a black box: from the command line or from code you can see what is in force, find
which entry a word triggers and why, change it, and test it on your own users' names before you
switch anything on:

```console
$ slurguard find n3gr0 --json
[{"id":"es.racist.02","lang":"es","category":"racism","severity":3,"match":"word","source":"SIXFINGERS (hand-written)","ambiguous":"low","ordinary_in":["es","pt"],"collides_with":"\"black\" in Spanish and Portuguese; the surname Negro; Rio Negro, Monte Negro"},{"id":"wikt.cs.99b3c289c0","lang":"cs","category":"racism","severity":4,"source":"Wiktionary (Czech)","match":"word","ambiguous":"high","collides_with":"an ordinary sense too in Czech","nofold":true,"requires_locale":true,"hold_without_locale":true}]

$ slurguard audit existing-usernames.txt
refuse  xX_r4ghead_Xx  (en.racist.13)
review  Van Dyke  (en.slur.01)
2 of 3 names would be refused or held

$ slurguard list --lang fr                 # the entries in force, without the words
$ slurguard check "some name" --why        # every match, with its listed term (moderation only)
$ slurguard learn decisions.jsonl          # what your moderators keep overturning
$ slurguard export > rules.json            # your settings, to edit and pass back with --config
```

The same functions exist in code under the same names (`list`, `find`, `explain`, `add`, `remove`,
`allow`, `audit`, `export`). The `--terms` and `--why` flags print slurs, so they are meant for
moderators only. Before switching slurguard on for a community that already exists, run `audit` on
the names you already have: it tells you how many will be refused and how many will land in your
moderation queue.

## Languages

96,274 entries in 325 languages: a core of 3,176 (written by hand or from spelling rules, among them 475 chat words in
thirteen languages and their forms, a curated English list, codes and symbols documented by the ADL,
Bellingcat and the KAS) and 93,098 in language packs, extracted from the English Wiktionary, from
Wiktionaries in their own language and, for Polish, from the forms the SGJP dictionary inflects. Each
Wiktionary entry was checked against every ordinary word of every language in Wiktionary, then
against 670,742 real names, places and words, to find where its letters are innocent.

The same letters can be a slur in one language and nothing at all in the next. These are the verdicts
of the standard preset for ten words, first with no language declared, then with each of seven:

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/figures/languages-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/figures/languages-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/languages-dark.svg">
  <img alt="Ten words and their verdict with no language, English, French, Spanish, Portuguese, German, Italian and Swedish declared. negro is held except in Spanish and Portuguese. macaco likewise. slut is refused except in Swedish, where it means end. spade and Dick are held only in English. bite is held only in French. checca is held with no language and in Italian. zorra with no language, Spanish and Portuguese. cagna only in Italian. fitta with no language and in Swedish." src="docs/figures/languages-light.svg" width="100%">
</picture>

Coverage is uneven: 49 languages have 100 entries or more; 203 have fewer than 10.

<details>
<summary>Entries in the 18 largest languages</summary>

| language | entries | of which hate | | language | entries | of which hate |
|---|---|---|---|---|---|---|
| Polish | 27,032 | 3,102 | | Finnish | 2,672 | 1,887 |
| English | 13,743 | 3,222 | | Greek | 1,781 | 650 |
| German | 5,638 | 1,164 | | Portuguese | 1,762 | 445 |
| Spanish | 5,095 | 608 | | Turkish | 1,555 | 504 |
| Russian | 4,513 | 1,869 | | Italian | 1,550 | 265 |
| Czech | 4,273 | 938 | | Swedish | 1,099 | 560 |
| French | 4,119 | 1,434 | | Hungarian | 975 | 611 |
| Chinese | 3,559 | 341 | | Arabic | 837 | 653 |
| Dutch | 2,714 | 838 | | Serbo-Croatian | 791 | 330 |

</details>

Counts include inflected forms (plurals, cases). "Hate" means aimed at a group: racism,
antisemitism, religion, homophobia, transphobia, ableism, misogyny, extremism, incitement. How the
list was built, and what it is still bad at (transliterated slurs, caste slurs, severity anchored
on English): [A slur list for 325 languages](docs/articles/vocabulary.md).

Entry counts say little about how well a language is covered, so here is what the vocabulary
catches of the slurs researchers wrote for HateCheck and Multilingual HateCheck, in the eleven
languages they cover (both halves together, standard preset). The third column is the same project
with its language declared:

| language | slurs | caught, no language declared | caught, language declared |
|---|---|---|---|
| German | 22 | 16 (73%) | 19 (86%) |
| French | 32 | 25 (78%) | 26 (81%) |
| Spanish | 30 | 17 (57%) | 24 (80%) |
| Dutch | 34 | 20 (59%) | 27 (79%) |
| English | 35 | 25 (71%) | 26 (74%) |
| Chinese | 15 | 11 (73%) | 11 (73%) |
| Italian | 26 | 15 (58%) | 19 (73%) |
| Arabic | 37 | 25 (68%) | 27 (73%) |
| Polish | 90 | 55 (61%) | 61 (68%) |
| Portuguese | 28 | 20 (71%) | 18 (64%) |
| Hindi | 24 | 5 (21%) | 13 (54%) |

Hindi stays the weakest: its slurs are mostly typed in Latin letters, in many spellings. Hindi,
Spanish and Dutch lose the most when the language is not declared: many of their slurs are held
only where their language is read, declared or guessed from a message (here each slur is checked
alone, with nothing to guess from). Portuguese catches two fewer with its language declared, the
only language to do so. Both weak spots are on the [roadmap](ROADMAP.md).

You can load only what you need. All the data together is about 31 MB (2.7 MB compressed), but
the core (the hand-checked entries of every language, codes and symbols) is about 1.7 MB, and each
language is a separate pack, which matters in browsers, workers and edge functions. The core alone
is not enough for English: of 3,426 plainly written English slurs and insults of severity 3 and 4,
it stops 454, the core with the English pack 1,914, and the full package 1,917.

| what you load | data | compressed (gzip) |
|---|---|---|
| `slurguard/lite`, the core only | 1.7 MB | 335 kB |
| the core and the English pack | 4.7 MB | 670 kB |
| the core and the French pack | 3.3 MB | 445 kB |
| `slurguard`, every language | 31 MB | 2.7 MB |

The engine's code adds about 140 kB (45 kB compressed) to each line, before minifying.


```js
// Node, everything
import { createGuard } from 'slurguard';

// Browsers, workers, small bundles: the core plus the packs of your users' languages
import { createGuard } from 'slurguard/lite';
import en from 'slurguard/packs/en.json' with { type: 'json' };
const guard = createGuard({ packs: [en], locale: 'en' });
```

With no bundler at all, a page can load it from a CDN; [examples/browser-lite.html](examples/browser-lite.html)
does this in fifteen lines:

```js
const CDN = 'https://cdn.jsdelivr.net/npm/slurguard@0.2.2';
const { createGuard } = await import(CDN + '/src/lite.mjs');
const en = await (await fetch(CDN + '/data/packs/en.json')).json();
const guard = createGuard({ packs: [en], locale: 'en' });
```

```python
guard = create_guard('standard', languages=['fr', 'es'])   # reads only those packs
```

## Integrations

Here is a sign-up route in Express that refuses hate, tells the person in neutral words, and sends
what is ambiguous to a moderation queue:

```js
const guard = createGuard({ preset: 'standard', locale: 'en', reserved: true, maxLength: 64 });

app.post('/signup', (req, res) => {
  const result = guard.check(req.body.username ?? '');
  if (result.verdict === 'refuse') {
    console.info('signup refused', result.code);   // the code goes to your logs, not to the person
    return res.status(422).json({ error: guard.message(result, 'en') });
  }
  // save the account; if result.verdict === 'review', put it in your moderation queue
  res.status(201).json({ username: req.body.username, needsReview: result.verdict === 'review' });
});
```

And the same route with FastAPI:

```python
guard = create_guard('standard', locale='en', reserved=True, max_length=64)

@app.post('/signup', status_code=201)
def signup(body: Signup):
    result = guard.check(body.username)
    if result['verdict'] == 'refuse':
        log.info('signup refused %s', result['code'])   # the code goes to your logs, not to the person
        raise HTTPException(422, guard.message(result, 'en'))
    return {'username': body.username, 'needs_review': result['verdict'] == 'review'}
```

Complete, runnable examples are in the repository for [Express](examples/express-signup.mjs) ·
[FastAPI](examples/fastapi_signup.py) · [Django validator](examples/django_validator.py) ·
[Discord nicknames](examples/discord-nicknames.mjs) · [in the browser](examples/browser-lite.html)

## Speed and security

| | JavaScript | Python |
|---|---|---|
| first guard (compiling the vocabulary, once per process) | about 0.2 s | about 1.1 s, import included |
| every later guard, and `allow()`, `add()`, `remove()` | a few milliseconds | tens of milliseconds |
| an ordinary name | about 50 µs | about 170 µs |
| an ordinary chat line of 107 characters (`mode: 'text'`) | about 1.7 ms | about 3.9 ms |
| memory, every language loaded / `slurguard/lite` | about 135 MB / 43 MB | about 150 MB |
| worst case, adversarial 64-character username | about 10 ms | about 50 ms |
| worst case, adversarial 4,096 characters | about 100 ms | about 270 ms |

The first three rows were measured on a laptop under moderate load on 6 December 2026, the chat
line and the memory on 7 December. A busy chat server should load only the languages it serves
(`languages: [...]`) and check messages off the main thread. The worst
cases were measured on 7 December 2026 with `bench/worst_case.py` and `bench/worst_case.mjs`, on
texts made deliberately slow by a hill climb (a program that keeps mutating a text and keeps every
change that makes the engine slower), after both matchers were indexed: an adversarial
64-character name went from about 270 ms to under 10 ms in JavaScript and from 320 ms to about
50 ms in Python, with no verdict changed on several million checks. Set `maxLength` to your field's
real limit all the same, and rate-limit checks per account as you would any validation that costs
something.

- **No network, no eval, no dependencies, no telemetry.** The library reads its own JSON files and
  nothing else, runs nothing in the background, keeps nothing about the texts it reads.
- **Bounded.** Every input is cut to `maxLength` before any work; readings are budgeted per word
  and on visible characters; a text cut before reading is reported (`TOO_LONG`) and held, never
  silently allowed.
- **Hostile settings.** Every setting is checked when the guard is built, and only an object's own
  properties are read (an `allow` smuggled in through a prototype is ignored).
- **Deterministic.** The same text and settings always give the same verdict, in both languages.

How to report a vulnerability privately: [SECURITY.md](SECURITY.md). Who slurguard is up against
and what it cannot do: [docs/threat-model.md](docs/threat-model.md).

## Limits

- **It reads strings, not intentions.** A sentence that condemns a slur by quoting it is treated
  like a sentence that uses it. The sentence rules catch the ways of saying a threat or an attack
  that someone wrote down, and miss many others: on the sealed half of the threat tests, 63.8% are
  caught in English and between 9.8 and 59.7% in the nine other languages. Hate written without a
  listed word or shape (a new code, a euphemism, an emoji standing for a word, sarcasm) passes.
- **Most slurs it has never seen still get through.** On the half of HateCheck the vocabulary never
  reads, it stops 59.1% in the standard preset and refuses 29.8% outright, which is more than any
  filter we compared and still low.
- **No native speaker has reviewed the vocabulary yet.** Most of it comes from Wiktionary; when only
  a definition suggests which group a word targets, the word is held rather than refused, and slurs
  typed in Latin letters for Arabic, Russian or Chinese, as well as caste slurs, are mostly missing.
  Hindi and Urdu in Latin letters are covered for the words Wiktionary lists, and held for a person
  in the standard preset, never refused.
- **Some disguises still pass**, mainly the ones that change the word itself: short words written
  backwards (shorter than five letters in `strict` and `kids`; elsewhere six letters for hate words
  written by hand and words you add, seven for the rest) or without their vowels, `ri` drawn for `n` and `l` for `i`, phonetic
  respellings, about a quarter of advanced leetspeak, and transliteration into another script.
  `node bench/blind.mjs --techniques` lists them one technique at a time.
- **Typos are not forgiven in `relaxed` and `standard`**, because a word one letter away from a
  slur is also one letter away from a real word or surname. The wide reading of `strict` and `kids`
  forgives one letter on the certain slurs of six letters or more and only ever holds; on the
  independent set it also holds 8 of its 150 innocent controls, which are built one letter away
  from its stand-in words (*hurtle*, *lizard*).
- **Determined people will always find a spelling no list knows**, which is why slurguard belongs
  next to reporting and human review, never in their place.

## Questions

**I already use bad-words, obscenity, leo-profanity or better_profanity.** The calls translate one
to one, and the only real decision is what your product does with a name held for a person:
[Moving from another filter](docs/migration.md).

**Perspective API stops on 31 December 2026. Does slurguard replace it?** For usernames and short
names, yes, and it runs in your own process; for the tone of a conversation, no, a list cannot read
tone. [After Perspective API](docs/perspective-api.md) compares the two and shows the code.

**Why not a machine-learning model?** A model reads meaning, which no word list can, but it also
needs a server or a large download, can change its answers after an update, is hard to explain to
the person it refuses, and models are known to flag identity terms such as *gay*, *Black* or
*Muslim* as toxic. For usernames and short public text, a transparent list that explains every
verdict and does not refuse names makes the better first line. If you can afford both, put
slurguard first and a model on what it holds.

**Why does it allow a word I find offensive?** Most often because the word is also a real name or
an ordinary word in some language and your project has not declared its language, or because the
word is merely pejorative (severity 1), which no preset filters. `slurguard find <word>` shows what
the entry is and why it behaves as it does, and if it turns out to be a real miss, please open an
issue.

**Why was an innocent name refused?** That is the bug we care about most. Please open an issue with
the template: each report becomes a test, and the fix usually becomes a rule that protects every
similar name.

**Does it send anything anywhere?** No. There is no network call and no telemetry, and nothing
about the texts it reads is stored.

**Can I use it in a commercial product?** Yes. The code is under the MIT licence and the data under
CC BY-SA 4.0, because part of it comes from Wiktionary: commercial use with attribution is allowed,
and changes you make to the data itself must be shared under the same licence. Details are in
[NOTICE.md](NOTICE.md).

**Is the Python engine a port of the JavaScript one?** The two are written separately and kept
identical by tests: 3,205 shared cases, a parity check on about 46,000 texts after every change,
and the whole benchmark run through both, where they disagree on none of the 234,988 texts.

**How do I cite it?** GitHub's "Cite this repository" button reads [CITATION.cff](CITATION.cff).

## Further reading

| | |
|---|---|
| [The Scunthorpe problem, measured](docs/articles/scunthorpe.md) | how often filters refuse real names, and why |
| [Anatomy of a disguise](docs/articles/disguises.md) | the layers of a disguised slur and what still gets through |
| [How the benchmark is built](docs/articles/benchmark.md) | the data, the fair and unfair choices, the sealed halves, the time our own bench flattered us |
| [A slur list for 325 languages](docs/articles/vocabulary.md) | two passes over 11 million Wiktionary records, and the collision checks |
| [Three verdicts](docs/articles/three-verdicts.md) | why `review` exists, and the tools around a verdict |

Reference: [how it works](docs/how-it-works.md) · [API](docs/api.md) · [moving from another filter](docs/migration.md) · [after Perspective API](docs/perspective-api.md) ·
[configuration](docs/configuration.md) · [severity](docs/severity.md) · [data](docs/data.md) ·
[threat model](docs/threat-model.md) · [roadmap](ROADMAP.md) · [changelog](CHANGELOG.md)

---

## Repository

| path | what is there |
|---|---|
| `js/` | the JavaScript engine (`src/`), its command line, the TypeScript definitions |
| `python/` | the Python engine, its command line, type signatures |
| `data/sources/` | what both engines are built from: the Wiktionary vocabulary, hand-written lists, the frozen Unicode table, the fancy-text fonts |
| `data/` | human decisions: exceptions, real-name collisions, words decided ordinary |
| `tools/` | builders: the data, the Wiktionary vocabulary, the tests, the false-positive finder, the figures |
| `tests/` | 3,205 shared cases, parity between the engines, precomputed forms |
| `bench/` | the benchmark, the attack bench, the independent set, their results |
| `docs/` | reference pages, articles, figures |
| `examples/` | Express, FastAPI, Django, Discord, browser |

## Development

<details>
<summary>Build the data, run the tests and the benchmark</summary>

From a clone of this repository; the data is built from `data/sources`, not stored built:

```bash
git clone https://github.com/TristanUlrich/slurguard.git && cd slurguard
python3 tools/build_data.py         # data for both engines
python3 tools/build_tests.py        # the shared test table
node tests/run.mjs                  # 3,205 cases, JavaScript
python3 tests/test_cases.py         # the same, Python
node tests/forms.mjs                # precomputed forms agree with the engine
node tests/readme.mjs               # every verdict printed in this README is real

python3 tests/fuzz.py > /tmp/f.json # parity on 24,012 random texts
node tests/parity.mjs /tmp/f.json /tmp/fj.json && python3 tests/parity.py /tmp/f.json /tmp/fj.json

python3 bench/worst_case.py --texts /tmp/wc.json && node bench/worst_case.mjs /tmp/wc.json
                                    # worst-case timings on adversarial input (--climb 60: hill climb)
sh bench/run.sh                     # the whole benchmark, about 40 minutes
node bench/blind.mjs --techniques   # the independent set, technique by technique
python3 tools/figures.py            # the disguise-families figure, from the benchmark report
```

</details>

Every change runs the tests and the parity check in CI on Node 20 and 22, Python 3.10 and 3.13 (3.9 is checked locally).
The rules that will not change (never refuse a real name to catch a slur; JavaScript and Python
identical; no dependency; numbers measured, never estimated) are in
[CONTRIBUTING.md](CONTRIBUTING.md).

## Contributing, data and licences

The help that matters most is a report of a real name that gets refused, or of a slur in your
language that gets through. [Open an issue](https://github.com/TristanUlrich/slurguard/issues/new/choose)
with the templates and each report becomes a test in the benchmark. Reviewing the list for your own
language is the most useful thing anyone can do for this project, and
[CONTRIBUTING.md](CONTRIBUTING.md) explains how.

**Licences**: code MIT, word data CC BY-SA 4.0. Sources and attributions in
[NOTICE.md](NOTICE.md), how the data was built in [docs/data.md](docs/data.md).

**Built on the work of others**: Wiktionary and its contributors, extracted by Kaikki.org
(wiktextract, Tatu Ylonen); HateCheck and Multilingual HateCheck (Paul Röttger and colleagues);
Unicode UTS #39; the dsojevic profanity list; the ADL, Bellingcat and KAS glossaries of hate
codes; the US Census, INSEE and GeoNames for the names it must never refuse.
