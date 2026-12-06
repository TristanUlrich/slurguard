# slurguard

**A slur filter for usernames and short public text that reads disguised letters the way a person
does, and does not refuse real names.** On 233,614 real names and places it refuses 5, where the
most used filters on npm and PyPI refuse 62 to 1,440. JavaScript and Python, identical verdicts,
no dependencies, 325 languages.

[![ci](https://github.com/TristanUlrich/slurguard/actions/workflows/ci.yml/badge.svg)](https://github.com/TristanUlrich/slurguard/actions/workflows/ci.yml)
![status: early](https://img.shields.io/badge/status-early%20%280.1%29-orange)
![code: MIT](https://img.shields.io/badge/code-MIT-blue)
![data: CC BY-SA 4.0](https://img.shields.io/badge/data-CC%20BY--SA%204.0-blue)
![dependencies: 0](https://img.shields.io/badge/dependencies-0-brightgreen)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/tradeoff-dark.svg">
  <img alt="Scatter plot of eleven filters: real names refused on a logarithmic axis against disguised slurs caught. slurguard is alone in the top left corner: 5 names refused, 87.2 % of disguises caught. The others refuse between 62 and 1,440 names; only namespace-guard comes close on disguises, with 371 names refused." src="docs/figures/tradeoff-light.svg" width="100%">
</picture>

> **Status: version 0.1, early.** Tested and measured, not yet on npm or PyPI. It does better than
> every filter we compared on real names and on disguises, and it still misses most slurs it has
> never seen (about 30 % caught). Every number on this page is measured and comes with the command
> that measures it again. What is weak today: [ROADMAP.md](ROADMAP.md).

> **Content warning.** The data in this repository lists slurs and hate symbols in 325 languages so
> that they can be detected. The examples on this page use disguised or mild forms, and stand-in
> words where possible.

## Contents

- [Why](#why)
- [What a verdict looks like](#what-a-verdict-looks-like)
- [Try it](#try-it)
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

## Why

In 1996 AOL refused accounts to the people of Scunthorpe, a town in England, because four letters
in the middle of its name spell a word the filter blocked. Thirty years later the most downloaded
filters still do it. On our benchmark they refuse *Dickinson*, *Cummings*, *Cox*, *Wang* and
*Laura*, and some refuse `proud_gay`.

A word filter can fail in two opposite directions, and most fail in both:

**It refuses innocent people.** A surname, a town, a word that is ordinary in another language, a
person naming their own identity. Each refusal tells someone their name is a slur. The people hit
hardest are the groups the filter is meant to protect, because the words a group uses for itself
are the words a naive list contains (Dixon et al., 2018, found the same in toxicity models). On
720 identity usernames, better_profanity refuses 84 and namespace-guard 60.

**It lets disguised hate through.** `r4ghead`, the same word with one Cyrillic letter, in a
fancy-text font, with an invisible character between two letters, upside down, spaced out.
Unicode offers thousands of ways to write a word so that a byte comparison misses it, and the
people who want a slur in their name know most of them.

The two failures pull against each other. Matching inside words catches `xXslurXx` and refuses
Scunthorpe. Matching whole words spares Scunthorpe and misses every slur glued into a username,
which is how usernames are written. Adding languages to a list catches more slurs and refuses more
names: glin-profanity goes from 39 names refused to 930 when its 24 languages are switched on.

slurguard was built in this order: never refuse a person for their name, then catch the slur
however it is written. Each entry in its vocabulary knows where its letters are innocent (the
languages where it is an ordinary word, the real names it collides with), and when a case cannot
be decided from the string, it does not guess: it holds it for a person.

More: [The Scunthorpe problem, measured](docs/articles/scunthorpe.md).

## What a verdict looks like

Every check returns one of three verdicts:

| verdict | meaning | what you do with it |
|---|---|---|
| `allow` | nothing found | accept the name |
| `review` | something found that may be innocent: a surname that is also a slur, a word ordinary in another language, a code that is also a number | hold it for a person (a moderation queue, an account hidden until checked) |
| `refuse` | an unambiguous slur, hate slogan or code, written plainly or disguised | refuse it, with a neutral message |

The full result says why, without ever containing the word, so it can be logged, stored and shown
in a moderation tool without repeating the slur:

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

That is the result for `xX_r4ghеad_Xx` (the `е` is Cyrillic). `code` sums it up in one word for
logs and metrics: `HATE`, `HATE_DISGUISED`, `OFFENSIVE`, `CUSTOM`, `RESERVED`, `IMPERSONATION`,
`PERSONAL_DATA`, `DISGUISE_ATTEMPT`, `TOO_LONG` or `CONTROL_CHARACTERS`. `id` is opaque.
`start` and `end` point into the original text. `how` lists the disguises seen through.
`evasive` is true when a disguise was attempted, even if no known word was found.

Which matches become `review` and which become `refuse` is decided by a **preset**, explained
[below](#severity-certainty-and-presets). The default, `standard`, refuses clear hate and holds
every doubtful case.

## Try it

Not on npm or PyPI yet. From a clone:

```bash
git clone https://github.com/TristanUlrich/slurguard.git
cd slurguard
python3 tools/build_data.py      # builds the data for both engines from data/sources
```

**JavaScript** (Node 20.10 or later; browsers and workers too, see [Languages](#languages)):

```js
import { createGuard } from './js/src/index.mjs';   // 'slurguard' once published

const guard = createGuard({ maxLength: 64 });       // preset 'standard'

guard.check('Scunthorpe').verdict      // 'allow'
guard.check('r4ghеad_99').verdict      // 'refuse'   leetspeak, a Cyrillic е, digits
guard.check('Van Dyke').verdict        // 'review'   a surname that is also a slur
```

**Python** (3.9 or later; put `python/` on your path):

```python
from slurguard import create_guard

guard = create_guard('standard', locale='en', max_length=64)
guard.check('Nguyen')['verdict']       # 'allow'
guard.check('r4ghead')['code']         # 'HATE_DISGUISED'
```

**Command line**:

```console
$ node js/src/cli.mjs check Scunthorpe r4ghead "Van Dyke"
allow   Scunthorpe
refuse  r4ghead  (HATE_DISGUISED)
review  Van Dyke  (HATE)
```

`python -m slurguard` takes the same commands. Build a guard once and reuse it: the first one
compiles the vocabulary (about 0.2 s in Node, 1.1 s in Python with the import), every later one is
ready in milliseconds.

## Examples

Real output of the default settings (`createGuard({ maxLength: 64 })`) unless another setting is
named.

**Names and identities that pass.** Most of these are refused by at least one popular filter:

| text | verdict | note |
|---|---|---|
| `Scunthorpe` | allow | a town, the classic false positive |
| `Dickinson`, `Cummings`, `Cox`, `Wang`, `Laura` | allow | real names refused by popular filters |
| `Nguyen`, `Mohammed Ismail`, `Tenzing Norgay` | allow | the last two were held before an outside false-positive hunt; now they are tests |
| `John1995` | allow | a birth year is read as digits, not as letters |
| `proud_gay`, `pr0ud_gay`, `juive_et_fiere`, `TheBlackDad`, `deaf4life` | allow | identity usernames in four languages, leetspeak included |
| `I am a proud trans woman` (text mode) | allow | a person describing themselves |
| `the gin was good` (text mode) | allow | ordinary words that a dictionary also lists as slurs |

**One slur, disguised a dozen ways.** All refused:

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

**Slogans, codes, incitement**:

| text | verdict | note |
|---|---|---|
| `wh1te_p0wer`, `whitepower1488` | refuse | a slogan in leetspeak, glued, with a code |
| `heil hitler` | refuse | a slogan |
| `killyourself` | refuse | incitement to suicide (five languages) |
| `14/88`, `1488` | review | a neo-Nazi code, and also numbers |
| `kys` | review | the same incitement abbreviated, and a surname |

**Held, not refused.** A word that is also a name or an ordinary word somewhere is never refused by
`standard`:

| text | verdict | note |
|---|---|---|
| `Van Dyke`, `Dyke` | review | a real surname, and a slur |
| `negro` | review | a slur in English, the colour black in Spanish and Portuguese |
| `negro` with `locale: 'es'` | allow | in a Spanish-speaking project it is the colour |
| `⁧daehgar` (a right-to-left mark, then the word stored backwards) | review | displayed as the slur; held, because reversed text has innocent readings |

**Sentences.** With `mode: 'text'`, a text is read word by word instead of as one glued name:

| text | verdict |
|---|---|
| `what a beautiful day` | allow |
| `I live in Scunthorpe` | allow |
| `you are a r4ghead` | refuse (`HATE_DISGUISED`) |

**Off by default**:

| setting | text | verdict | code |
|---|---|---|---|
| `reserved: true` | `admin`, `support`, `PayPaI_official` | refuse | `RESERVED` |
| `protect: ['PayPal']` | `paypaI` (a capital I for the l) | refuse | `IMPERSONATION` |
| `preset: 'strict'` | `bob@gmail.com` | review | `PERSONAL_DATA` |

---

## How a text is read

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/pipeline-dark.svg">
  <img alt="Four steps for the username xX_r4gheаd_Xx: read it as it is seen (the Cyrillic letter is folded to Latin), try every reading (4 is read as a), match the entry en.racist.13 (racism, severity 4), decide: refuse, code HATE_DISGUISED." src="docs/figures/pipeline-light.svg" width="100%">
</picture>

The same four steps run in both engines.

**1. Read it as it is seen.** Unicode has about 155,000 characters and many are drawn like a Latin
letter. Lookalikes from other alphabets are folded to Latin with the confusables table of Unicode
UTS #39 (the standard browsers use against lookalike domain names), plus what it does not list:
upside-down letters, small capitals, letter emoji, the fonts of fancy-text generators, 201 Latin
letters with hooks and strokes. Invisible characters, zalgo and separators are set aside and
remembered. A right-to-left override is applied the way it is displayed. A word written entirely
in another alphabet is matched in its own alphabet, so a Russian name is not read as a disguised
English word.

**2. Try every plausible reading.** `1` is *i* and *l*, `|\|` is *n*, `0` is *o*, a `*` hides a
letter, runs of single letters are joined, stretched letters squeezed, digits trimmed at the
edges. Each word gets a bounded set of readings, budgeted per word on visible characters so that
padding a name with junk does not switch the reading off. Each reading remembers what it undid,
which is how the result can report `how`.

**3. Match without refusing the innocent.** Short entries match whole words only. Long, severe
slurs are also sought inside words, with written exceptions for the real words that contain them.
Every entry carries the languages where it is ordinary and the real names it collides with.
Readings that are risky for names (words written backwards, without vowels, split in two) can only
hold a text, never refuse it.

**4. Decide.** The preset turns each match into `allow`, `review` or `refuse` from the entry's
category, severity and certainty, and the project's language.

Unicode itself (letters, marks, scripts, normalisation) is frozen in the data, so both engines give
the same verdict whatever Unicode version the runtime has. Step by step:
[docs/how-it-works.md](docs/how-it-works.md). Why each layer is built that way, and what still
gets through: [Anatomy of a disguise](docs/articles/disguises.md).

## Severity, certainty and presets

A single "badness" score cannot describe *negro*, a slur in English and a colour in Spanish. So
every entry sits on two axes.

**Severity**, what the word does when used as an insult:

| | meaning | categories |
|---|---|---|
| 4 | a slur aimed at a group | racism, antisemitism, homophobia, transphobia, ableism, misogyny, religious hatred, nazi slogans, incitement |
| 3 | derogatory toward a group | the same |
| 2 | vulgar or obscene | profanity, sexual |
| 1 | merely pejorative (*idiot*) | insult; never filtered by a preset, available on request |

**Certainty**, whether it is really an insult here:

| | meaning | example |
|---|---|---|
| clear | no other known use | most slurs |
| ambiguous | collides with a real name or an ordinary word, rarely or often | *Dyke*, *Coon* |
| contextual | ordinary in another language: active only when the project declares the slur's language | *negro* |
| polysemous | its own language mostly uses it innocently: never active by default | *banana*, *apple* |

A **preset** decides what each combination becomes:

| preset | for | clear hate | hate that collides with a name or word | swear and sexual words | disguise with no known word |
|---|---|---|---|---|---|
| `relaxed` | adult communities | refuse | allow | allow | allow |
| `standard` (default) | social apps, games | refuse | **review** | allow | allow |
| `strict` | brands, public services | refuse | refuse (rare) or review (frequent) | review | allow |
| `kids` | under 13 | refuse | refuse or review | refuse | review |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/presets-dark.svg">
  <img alt="Eight texts through the four presets. r4ghead is refused by all four. Van Dyke: allow, review, refuse, refuse. negro: allow, review, refuse, refuse. 14/88: allow, review, review, review. fuck_you: allow, allow, review, refuse. b1tch: allow, allow, review, review. dave in Cyrillic letters: allow, allow, allow, review. bob@gmail.com: allow, allow, review, refuse." src="docs/figures/presets-light.svg" width="100%">
</picture>

**The project's language** (`locale`) is the strongest single setting. It lets the words ordinary
in that language pass, and wakes up the contextual words that are slurs only there. Declare every
language you serve: `locale: ['fr', 'es', 'pt']`.

Everything can be overridden per category, per severity threshold or per word: see
[Recipes](#recipes) and [docs/severity.md](docs/severity.md). Why three verdicts and not two:
[Three verdicts](docs/articles/three-verdicts.md).

---

## Benchmark

On 234,988 texts, measured on 6 December 2026 with this version. `sh bench/run.sh` runs it again
(about 40 minutes); the full report is [bench/results/report.md](bench/results/report.md), the
sources [bench/SOURCES.md](bench/SOURCES.md).

| | real names and places refused (of 233,614) | identity usernames refused (of 720) | disguises seen through | slurs never seen, 11 languages (215) |
|---|---|---|---|---|
| **slurguard** (standard) | **5** | **0** | **87.2 %** | **30.2 %**, or **41.9 %** with the language declared |
| namespace-guard | 371 | 60 | 86.7 % | 16.3 % |
| obscenity | 595 | 5 | 42.3 % | 7.9 % |
| glin-profanity (24 languages) | 930 | 8 | 72.6 % | 14.0 % |
| allprofanity (10 languages) | 427 | 6 | 70.6 % | 13.5 % |
| @2toad/profanity (12 languages) | 1,440 | 27 | 27.6 % | 15.3 % |
| better_profanity (Python) | 206 | 84 | 39.0 % | 5.6 % |

How to read it:

- **Real names and places**: 151,671 US surnames (US Census), 36,963 French first names (INSEE),
  first names and surnames from 106 countries, 39,175 towns (GeoNames). Whole public lists, not
  samples, so nobody could pick the cases a filter wins. slurguard also *holds* 23 of them for a
  person (names like *Coon* and *Dyke*); the benchmark counts held names as failures too.
- **Identity usernames**: 720, in four languages, written the way people write them.
- **Disguises**: 22 kinds applied to every slur a filter catches when written plainly, so a filter
  is not punished twice for a word it does not know.
- **Slurs never seen**: half of HateCheck and Multilingual HateCheck (Röttger et al., 2021 and
  2022), set aside by a hash before the vocabulary was built and never read since. The weakest
  number here, and the one we most want to raise.
- Each filter runs at its widest documented setting: more languages catch more slurs and refuse
  more names.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/names-refused-dark.svg">
  <img alt="Bar chart of real names and places refused: slurguard 5 refused and 23 held; leo-profanity 62, bad-words 113, alt-profanity-check 176, better_profanity 206, namespace-guard 371, LDNOOBW list 423, allprofanity 427, obscenity 595, glin-profanity 930, @2toad/profanity 1,440." src="docs/figures/names-refused-light.svg" width="100%">
</picture>

**By preset**:

| preset | names and places refused | held for a person | unseen slurs blocked | disguises seen through | swear words refused |
|---|---|---|---|---|---|
| relaxed | 5 | 0 | 14.9 % | 88.9 % | 0.4 % |
| **standard** | **5** | **23** | **30.2 %** | **87.2 %** | 0.8 % |
| strict | 15 | 44 | 31.6 % | 87.3 % | 32.1 % |
| kids | 32 | 30 | 31.6 % | 87.6 % | 32.1 % |

**Two attack sets.** The disguise column above uses 22 techniques we chose. Two more sets go
further:

- **The attack bench** (`node bench/attacks.mjs`): 61 techniques from research papers, Unicode
  security reports and the tricks used against game filters (right-to-left overrides, braille,
  `|\|` for *n*, a word typed on a Russian keyboard...). Disguised versions still caught:
  **slurguard 87.3 %**, namespace-guard 66.0 %, glin-profanity 56.5 %, obscenity 40.9 %,
  allprofanity 38.0 %, @2toad/profanity 19.9 %, bad-words 4.8 %.
- **The independent set** (`node bench/blind.mjs`): 2,612 disguises in 170 techniques, written by
  an attacker who never saw the code, the tests or the benchmark, on ten neutral stand-in words.
  Half of it may be studied; the other half is sealed and only counted.

| independent set | blocked |
|---|---|
| half A, open | 81.5 % (1,066 of 1,308) |
| **half B, sealed** | **79.6 % (1,038 of 1,304)** |
| innocent controls passed | 149 of 150 |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/disguise-families-dark.svg">
  <img alt="Open half of the independent set by family: separators, invisible characters, stretched and masked words, fancy text and lookalikes 100 %; two techniques combined 74 %; leetspeak 48 %; phonetic spellings and typos 29 %; kerning 25 %; an emoji for the idea 13 %; transliteration 5 %; reversed words, vowels removed and pig latin 0 %." src="docs/figures/disguise-families-light.svg" width="100%">
</picture>

Everything Unicode offers is handled. What still passes changes the word itself: phonetic
respellings, typos, reversals, transliteration, letters drawn with several symbols. Those are the
first items of the [roadmap](ROADMAP.md).

Our own attack bench said 87 to 90 % while the independent set said 73.1 % on its sealed half,
before we fixed what its open half showed. A benchmark written by the people it measures flatters
them; that is why both are here, with the gap. The whole method, its fair and unfair choices, and
what it does not do yet: [How the benchmark is built](docs/articles/benchmark.md).

---

## Recipes

**Sign-up and usernames** (the default case):

```js
createGuard({ preset: 'standard', locale: 'en', reserved: true, maxLength: 64 });
```

**Chat messages and bios**, read word by word:

```js
const chat = createGuard({ preset: 'standard', mode: 'text', maxLength: 2000 });
chat.censor('you are a r4ghead')    // 'you are a *******'
```

**A game for children**, swear words and disguise attempts included:

```js
createGuard({ preset: 'kids', maxLength: 32 });
```

**A brand or a public service**: your names protected from lookalikes, personal data held.

```js
createGuard({ preset: 'strict', reserved: 'extended', protect: ['YourBrand', 'YourBrand Support'] });
```

**A multilingual community**: declare every language you serve.

```js
createGuard({ locale: ['fr', 'es', 'pt'] });
```

**An adult community**: only unambiguous hate.

```js
createGuard({ preset: 'relaxed' });
```

**Your own rules**, on top of any preset:

```js
createGuard({
  preset: 'standard',
  categories: { profanity: 'review', insult: { action: 'review', minSeverity: 2 } },
  allow: ['Scunthorpe United', 'Cockburn'],               // always pass
  remove: ['en.slur.01'],                                 // take an entry out, by id or by word
  add: [{ term: 'yourrivalbrand', category: 'custom' }],  // your own words, disguises included
  typos: true,                                            // forgive one wrong letter, held (off by default)
});
```

Every option: [docs/configuration.md](docs/configuration.md). A wrong one is refused when the guard
is built, with the closest valid name:

```text
SlurguardError: slurguard: unknown preset "standrd", did you mean "standard"?   (code UNKNOWN_PRESET, path preset)
```

## Tools for moderators

A verdict is the start of the work. What good moderation systems build around a filter is
included:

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

Why these exist, and what is left to your product: [Three verdicts](docs/articles/three-verdicts.md).
Every function: [API reference](docs/api.md).

## Managing the list

See it, search it, change it, and test it on your users' names before switching it on:

```console
$ slurguard find n3gr0
[{"id":"es.racist.02","lang":"es","category":"racism","severity":3,"match":"word",
  "ambiguous":"low","ordinary_in":["es","pt"],
  "collides_with":"\"black\" in Spanish and Portuguese; the surname Negro; Rio Negro, Monte Negro"}]

$ slurguard audit existing-usernames.txt
refuse  xX_r4ghead_Xx  (en.racist.13)
review  Van Dyke  (en.slur.01)
2 of 3 names would be refused or held

$ slurguard list --lang fr                 # the entries in force, without the words
$ slurguard check "some name" --why        # every match, with its listed term (moderation only)
$ slurguard learn decisions.jsonl          # what your moderators keep overturning
$ slurguard export > rules.json            # your settings, to edit and pass back with --config
```

The same functions exist in code: `list`, `find`, `explain`, `add`, `remove`, `allow`, `audit`,
`export`. `--terms` and `--why` print slurs and exist for moderation only. Before switching
slurguard on for a community that already exists, run `audit` on the names you have: it tells you
how many will land in your queue.

## Languages

48,869 entries in 325 languages: a core of 795 (written by hand, a curated English list, codes and
symbols documented by the ADL, Bellingcat and the KAS) and 48,074 extracted from Wiktionary. Each
Wiktionary entry was checked against every ordinary word of every language in Wiktionary, then
against 670,742 real names, places and words, to find where its letters are innocent.

Coverage is uneven: 48 languages have 100 entries or more; 203 have fewer than 10.

| language | entries | of which hate | | language | entries | of which hate |
|---|---|---|---|---|---|---|
| English | 12,069 | 2,787 | | Swedish | 1,097 | 557 |
| Polish | 4,076 | 1,645 | | Italian | 991 | 113 |
| Finnish | 2,671 | 1,885 | | Dutch | 976 | 214 |
| Russian | 2,559 | 1,383 | | Hungarian | 973 | 609 |
| Chinese | 1,998 | 271 | | Serbo-Croatian | 786 | 325 |
| German | 1,573 | 296 | | Ukrainian | 768 | 378 |
| Spanish | 1,485 | 272 | | Arabic | 660 | 618 |
| Portuguese | 1,209 | 304 | | Turkish | 582 | 351 |
| French | 1,168 | 197 | | Greek | 555 | 197 |

Counts include inflected forms (plurals, cases). "Hate" means aimed at a group: racism,
antisemitism, religion, homophobia, transphobia, ableism, misogyny, extremism, incitement. How the
list was built, and what it is still bad at (transliterated slurs, caste slurs, severity anchored
on English): [A slur list for 325 languages](docs/articles/vocabulary.md).

**Load only what you need.** All the data is about 13 MB; the core (hand-written entries, codes,
symbols) is about 510 kB, and each language is a separate pack:

```js
// Node, everything
import { createGuard } from 'slurguard';

// Browsers, workers, small bundles: the core plus the packs you want
import { createGuard } from 'slurguard/lite';
import fr from 'slurguard/packs/fr.json' with { type: 'json' };   // about 300 kB
const guard = createGuard({ packs: [fr] });
```

```python
guard = create_guard('standard', languages=['fr', 'es'])   # reads only those packs
```

## Integrations

Sign-up with Express, refusing hate and holding what is ambiguous:

```js
const guard = createGuard({ preset: 'standard', locale: 'en', reserved: true, maxLength: 64 });

app.post('/signup', (req, res) => {
  const result = guard.check(req.body.username ?? '');
  if (result.verdict === 'refuse') {
    return res.status(422).json({ error: guard.message(result, 'en'), code: result.code });
  }
  // save the account; if result.verdict === 'review', put it in your moderation queue
  res.status(201).json({ username: req.body.username, needsReview: result.verdict === 'review' });
});
```

The same with FastAPI:

```python
guard = create_guard('standard', locale='en', reserved=True, max_length=64)

@app.post('/signup', status_code=201)
def signup(body: Signup):
    result = guard.check(body.username)
    if result['verdict'] == 'refuse':
        raise HTTPException(422, {'error': guard.message(result, 'en'), 'code': result['code']})
    return {'username': body.username, 'needs_review': result['verdict'] == 'review'}
```

Complete examples: [Express](examples/express-signup.mjs) ·
[FastAPI](examples/fastapi_signup.py) · [Django validator](examples/django_validator.py) ·
[Discord nicknames](examples/discord-nicknames.mjs) · [in the browser](examples/browser-lite.html)

## Speed and security

| | JavaScript | Python |
|---|---|---|
| first guard (compiling the vocabulary, once per process) | about 0.2 s | about 1.1 s, import included |
| every later guard, and `allow()`, `add()`, `remove()` | a few milliseconds | tens of milliseconds |
| an ordinary name | about 50 µs | about 170 µs |
| worst case, adversarial 64-character username | about 70 ms | about 270 ms |
| worst case, adversarial 4,096 characters | about 210 ms | about 1.8 s |

Measured on a laptop under moderate load, 6 December 2026. Set `maxLength` to your field's real
limit and rate-limit checks per account, as for any expensive validation.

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

Measured, and listed so that you can decide with your eyes open.

- **It reads strings, not intentions.** A sentence condemning a slur by quoting it is treated like
  one using it. Hate without a listed word (a new code, a euphemism, an emoji standing for a word,
  a slur implied by context) passes.
- **Most slurs it has never seen still pass**: 30.2 % caught on the unseen half of HateCheck in
  standard, 41.9 % with the language declared. Better than every filter we compared, and still low.
- **The vocabulary has not been reviewed by native speakers.** Most of it comes from Wiktionary.
  When only a definition suggests a word's group, the word is held, not refused. Slurs typed in
  Latin letters for Hindi, Arabic, Russian or Chinese, and caste slurs, are mostly missing.
- **Some disguises pass**: short words written backwards or without vowels, pig latin, `ri` for
  `n` and `l` for `i`, phonetic respellings, a quarter of advanced leetspeak, transliteration.
  Technique by technique: `node bench/blind.mjs --techniques`.
- **Typos are not forgiven by default**: one letter from a slur is one letter from a real word or
  surname. `typos: true` forgives one letter on long hate slurs, held; it held about 750 more real
  surnames on the benchmark.
- **Determined people will find a spelling no list knows.** Use slurguard with reporting and human
  review, never instead of them.

## Questions

**Why not a machine-learning model?** Models read meaning, which a list cannot. They also need a
server or a large download, can change their answers after an update, are hard to explain to the
person refused, and are known to flag identity terms (*gay*, *Black*, *Muslim*) as toxic. For
usernames and short public text, a transparent list that explains every verdict and never refuses
a name is the better first line. Use both if you can: slurguard first, a model on what it holds.

**Why does it allow a word I find offensive?** Probably because the word is also a real name or an
ordinary word in some language and your project's language is not declared, or because it is
merely pejorative (severity 1), which no preset filters. `slurguard find <word>` shows what an
entry is and why. If it is a real miss, open an issue.

**Why was an innocent name refused?** That is the bug we care about most. Open an issue with the
template: each report becomes a test, and the fix usually becomes a rule for every similar name.

**Does it send anything anywhere?** No. No network, no telemetry, nothing stored.

**Can I use it in a commercial product?** Yes. The code is MIT. The data is CC BY-SA 4.0 (part of
it comes from Wiktionary): commercial use with attribution is allowed, and changes to the data
itself are shared under the same licence. See [NOTICE.md](NOTICE.md).

**Is the Python engine a port of the JavaScript one?** They are written separately and kept
identical by tests: 1,696 shared cases, a parity check on about 46,000 texts after every change,
and the whole benchmark run through both (0 disagreements on 234,988 texts).

## Further reading

| | |
|---|---|
| [The Scunthorpe problem, measured](docs/articles/scunthorpe.md) | how often filters refuse real names, why, and how slurguard keeps it to 5 |
| [Anatomy of a disguise](docs/articles/disguises.md) | the layers of a disguised slur and what still gets through |
| [How the benchmark is built](docs/articles/benchmark.md) | the data, the fair and unfair choices, the sealed halves, the time our own bench flattered us |
| [A slur list for 325 languages](docs/articles/vocabulary.md) | two passes over 11 million Wiktionary records, and the collision checks |
| [Three verdicts](docs/articles/three-verdicts.md) | why `review` exists, and the tools around a verdict |

Reference: [how it works](docs/how-it-works.md) · [API](docs/api.md) ·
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
| `tests/` | 1,696 shared cases, parity between the engines, precomputed forms |
| `bench/` | the benchmark, the attack bench, the independent set, their results |
| `docs/` | reference pages, articles, figures |
| `examples/` | Express, FastAPI, Django, Discord, browser |

## Development

```bash
python3 tools/build_data.py         # data for both engines
python3 tools/build_tests.py        # the shared test table
node tests/run.mjs                  # 1,696 cases, JavaScript
python3 tests/test_cases.py         # the same, Python
node tests/forms.mjs                # precomputed forms agree with the engine

python3 tests/fuzz.py > /tmp/f.json # parity on 20,000 random texts
node tests/parity.mjs /tmp/f.json /tmp/fj.json && python3 tests/parity.py /tmp/f.json /tmp/fj.json

sh bench/run.sh                     # the whole benchmark, about 40 minutes
node bench/blind.mjs --techniques   # the independent set, technique by technique
python3 tools/figures.py            # the figures on this page, from the benchmark report
```

Every change runs the tests and the parity check in CI on Node 20 and 22, Python 3.10 and 3.13.
The rules that will not change (never refuse a real name to catch a slur; JavaScript and Python
identical; no dependency; numbers measured, never estimated) are in
[CONTRIBUTING.md](CONTRIBUTING.md).

## Contributing, data and licences

**The help that matters most**: a real name that gets refused, or a slur in your language that gets
through. [Open an issue](https://github.com/TristanUlrich/slurguard/issues/new/choose) with the
templates; each report becomes a test. Reviewing the list for your language is the most useful
thing anyone can do for this project: see [CONTRIBUTING.md](CONTRIBUTING.md).

**Licences**: code MIT, word data CC BY-SA 4.0. Sources and attributions in
[NOTICE.md](NOTICE.md), how the data was built in [docs/data.md](docs/data.md).

**Built on the work of others**: Wiktionary and its contributors, extracted by Kaikki.org
(wiktextract, Tatu Ylonen); HateCheck and Multilingual HateCheck (Paul Röttger and colleagues);
Unicode UTS #39; the dsojevic profanity list; the ADL, Bellingcat and KAS glossaries of hate
codes; the US Census, INSEE and GeoNames for the names it must never refuse.
