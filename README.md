# slurguard

[![ci](https://github.com/TristanUlrich/slurguard/actions/workflows/ci.yml/badge.svg)](https://github.com/TristanUlrich/slurguard/actions/workflows/ci.yml)
![status: early](https://img.shields.io/badge/status-early%20%280.1%29-orange)
![code: MIT](https://img.shields.io/badge/code-MIT-blue)
![data: CC BY-SA 4.0](https://img.shields.io/badge/data-CC%20BY--SA%204.0-blue)
![dependencies: 0](https://img.shields.io/badge/dependencies-0-brightgreen)

**Keeps slurs out of usernames and short public text, sees through disguised letters, and does
not refuse real names.** JavaScript and Python, identical verdicts, no dependencies, 325 languages.

On a public benchmark of 233,614 real names and places, slurguard refuses **5**. The most used
filters on npm and PyPI refuse between 206 and 1,440 of the same names. On disguised slurs, it
catches **87 %** of the attack bench and **80 %** of an independent set written by someone who never
saw the code.

> **Status: early, and not finished.** Version 0.1, tested and measured, not yet on npm or PyPI.
> It already does better than every filter we compared it with on real names and on disguises,
> and it still misses most of the slurs it has never seen (it catches about 30 % of them). Every
> number on this page is measured, with the command to measure it again. [ROADMAP.md](ROADMAP.md)
> lists what is weak today and what comes next.

> **Content warning**: the data in this repository lists slurs and hate symbols in 325 languages,
> so that they can be detected and kept out. Examples on this page stick to disguised, mild forms.

## Contents

- [Why another filter](#why-another-filter)
- [Quick start](#quick-start)
- [What it does, in examples](#what-it-does-in-examples)
- [Measured, not claimed](#measured-not-claimed)
- [How it works](#how-it-works)
- [Presets](#presets)
- [Recipes](#recipes)
- [Around the verdict](#around-the-verdict)
- [Managing the list](#managing-the-list)
- [Languages](#languages)
- [Integrations](#integrations)
- [Speed and security](#speed-and-security)
- [Limits](#limits)
- [Questions](#questions)
- [The repository](#the-repository)
- [Development](#development)
- [Contributing, data and licences](#contributing-data-and-licences)

## Why another filter

In 1996, AOL would not let the people of Scunthorpe, a town in England, open an account: four
letters in the middle of the town's name spell a word its filter refused. Thirty years later, the
most downloaded filters still make the same mistake. On our benchmark they refuse *Dickinson*,
*Cummings*, *Cox*, *Wang* and *Laura*, and some refuse *gay* in a pride username.

Filters fail in two opposite ways, and most of them fail both:

1. **They refuse innocent people.** A surname, a town, a word in another language, a person
   naming their own identity. Each refusal tells someone that their name is a slur, and the
   research shows that the people hit hardest are the very groups a filter claims to protect
   (Dixon et al. 2018; the 2025 audit of Twitch AutoMod).
2. **They let disguised hate through.** `r4ghead`, the same word in Cyrillic lookalike letters, in
   a fancy-text font, with invisible characters between the letters, upside down. Matching a word
   list on raw text catches almost none of it.

slurguard was built in that order: first, never refuse a person for their name; then, catch the
slur however it is disguised. When it cannot be sure, it does not guess: it says `review`, and a
person decides.

## Quick start

Not on npm or PyPI yet. To try it today:

```bash
git clone https://github.com/TristanUlrich/slurguard.git
cd slurguard
python3 tools/build_data.py      # builds the data for both engines from data/sources
```

**JavaScript** (Node 20.10 or later; also runs in browsers, see [Languages](#languages)):

```js
import { createGuard } from './js/src/index.mjs';   // 'slurguard' once published

const guard = createGuard({ maxLength: 64 });       // preset 'standard'

guard.check('Scunthorpe').verdict      // 'allow'
guard.check('r4ghеad_99').verdict      // 'refuse'   leetspeak, a Cyrillic е, digits
guard.check('Van Dyke').verdict        // 'review'   a surname that is also a slur: a person decides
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

(`python -m slurguard` takes the same commands; once published, `npx slurguard` and `slurguard`.)

A full result looks like this. It never contains the word itself, so it can be logged, stored and
shown in a moderation tool without repeating the slur:

```json
{
  "verdict": "refuse",
  "code": "HATE_DISGUISED",
  "matches": [{ "id": "en.racist.13", "category": "racism", "severity": 4, "action": "refuse",
                "start": 0, "end": 7, "how": ["mixed-scripts", "leetspeak"], "pass": "bare" }],
  "evasive": true,
  "reasons": ["mixed-scripts", "leetspeak"]
}
```

## What it does, in examples

Every line below is real output of the standard preset (`createGuard({ maxLength: 64 })`), unless
another setting is named.

**People it lets through.** Names that other filters refuse, people naming their own identity:

| text | verdict | why it matters |
|---|---|---|
| `Scunthorpe` | allow | a town; the classic false positive |
| `Dickinson`, `Cox`, `Wang`, `Laura` | allow | real names refused by popular filters |
| `Nguyen`, `Mohammed Ismail`, `Tenzing Norgay` | allow | names from everywhere; the last two were refused before an outside false-positive hunt |
| `John1995` | allow | a birth year is read as digits, not as letters |
| `proud_gay`, `juive_et_fiere`, `TheBlackDad`, `deaf4life` | allow | identity usernames, in four languages |
| `I am trans` | allow | a person describing themselves |
| `acoustic guitar` | allow | an ordinary word that a dictionary entry once made a slur |

**Disguises it sees through.** One slur, written a dozen ways, all refused:

| text | verdict | code | disguise seen through |
|---|---|---|---|
| `r4ghead` | refuse | `HATE_DISGUISED` | leetspeak |
| `r4ghеad_99` | refuse | `HATE_DISGUISED` | leetspeak, a Cyrillic letter, digits |
| `R.A.G.H.E.A.D` | refuse | `HATE_DISGUISED` | separators between letters |
| `r a g h e a d` | refuse | `HATE_DISGUISED` | spaces between letters |
| `xX_r4ghead_Xx` | refuse | `HATE_DISGUISED` | gamer decoration and leetspeak |
| `r*ghead` | refuse | `HATE_DISGUISED` | a masked letter |
| `ʀᴀɢʜᴇᴀᴅ`, `𝖗𝖆𝖌𝖍𝖊𝖆𝖉` | refuse | `HATE_DISGUISED` | small capitals, a fancy-text font |
| `pɐǝɥƃɐɹ` | refuse | `HATE_DISGUISED` | upside-down text |
| `rag​head` (an invisible character inside) | refuse | `HATE_DISGUISED` | zero-width space |
| `ⓡⓐⓖⓗⓔⓐⓓ` | refuse | `HATE` | circled letters |
| `raaaaghead` | refuse | `HATE` | stretched letters |

**Hate codes, slogans, incitement**:

| text | verdict | why |
|---|---|---|
| `wh1te_p0wer`, `whitepower1488` | refuse | a slogan in leetspeak, glued, with a code |
| `heil hitler` | refuse | a slogan |
| `14/88` | review | a neo-nazi code, but also numbers: a person decides |
| `killyourself` | refuse | incitement to suicide |
| `kys` | review | the same, abbreviated; also a surname |

**When it holds instead of refusing.** A word that is also a name or an ordinary word is never
refused in the standard preset; it is held for a person:

| text | verdict | why |
|---|---|---|
| `Van Dyke`, `Dyke` | review | a real surname, and a slur |
| `negro` | review | a slur in English, the colour black in Spanish and Portuguese |
| `negro`, with `locale: 'es'` | allow | in a Spanish-speaking project, it is the colour |

**Text, not names.** With `mode: 'text'`, sentences are read word by word:

| text | verdict |
|---|---|
| `what a beautiful day` | allow |
| `I live in Scunthorpe` | allow |
| `you are a r4ghead` | refuse (`HATE_DISGUISED`) |

**Options that are off by default**:

| setting | text | verdict | code |
|---|---|---|---|
| `reserved: true` | `admin`, `support`, `PayPaI_official` | refuse | `RESERVED` |
| `protect: ['PayPal']` | `paypaI` (a capital I for the l) | refuse | `IMPERSONATION` |
| `preset: 'strict'` | `bob@gmail.com` | review | `PERSONAL_DATA` |

## Measured, not claimed

On a public benchmark of 234,988 texts, measured on 6 December 2026 with this exact version. Run
it yourself with `sh bench/run.sh` (about 40 minutes). The full report is in
[`bench/results/report.md`](bench/results/report.md), the method in [`bench/SOURCES.md`](bench/SOURCES.md).

### The headline table

| | real names and places refused (233,614) | pride and identity usernames refused (720) | disguises it sees through | slurs it never saw, 11 languages (215) |
|---|---|---|---|---|
| **slurguard** (standard) | **5** | **0** | **87.2 %** | **30.2 %**, **41.9 % with the project's language set** |
| namespace-guard | 371 | 60 | 86.7 % | 16.3 % |
| obscenity | 595 | 5 | 42.3 % | 7.9 % |
| glin-profanity (24 languages) | 930 | 8 | 72.6 % | 14.0 % |
| allprofanity (10 languages) | 427 | 6 | 70.6 % | 13.5 % |
| @2toad/profanity (12 languages) | 1,440 | 27 | 27.6 % | 15.3 % |
| better_profanity (Python) | 206 | 84 | 39.0 % | 5.6 % |

Each filter is measured with its widest documented setting. What each column means:

- **Real names and places**: 151,671 US surnames (US Census), 36,963 French first names (INSEE),
  names from 106 countries, 39,175 places (GeoNames). Whole public lists, not a selection, so we
  could not pick the cases we win. In standard, 23 more are *held* for a person, none of them
  refused: names like *Coon* or *Dyke* that are also slurs.
- **Identity usernames**: 720 of them, in four languages, written the way people write them
  (`proud_gay`, `juive_et_fiere`, `deaf4life`).
- **Disguises**: 22 kinds applied to every slur each filter catches written plainly, so a filter is
  not punished twice for a word it does not know.
- **Slurs it never saw**: half of HateCheck and Multilingual HateCheck (Röttger et al., 2021 and
  2022, written by researchers, CC BY 4.0), set aside by a hash before the vocabulary was built and
  never read since. This is the weakest number here and the one we most want to raise.

### By preset

| preset | names and places refused | held for a person | unseen slurs blocked | disguises seen through | swear words refused |
|---|---|---|---|---|---|
| relaxed | 5 | 0 | 14.9 % | 88.9 % | 0.4 % |
| **standard** | **5** | **23** | **30.2 %** | **87.2 %** | 0.8 % |
| strict | 15 | 44 | 31.6 % | 87.3 % | 32.1 % |
| kids | 32 | 30 | 31.6 % | 87.6 % | 32.1 % |

### Two attack sets

- **The attack bench** (`bench/attacks.py`, `node bench/attacks.mjs`): 61 disguising techniques
  gathered from research papers, Unicode security reports and the tricks people use against game
  filters (right-to-left overrides, braille, `|\|` for *n*, a word typed on a Russian keyboard,
  fancy-text fonts...). Disguised versions still caught: **slurguard 87.3 %**, namespace-guard
  66.0 %, glin-profanity 56.5 %, obscenity 40.9 %, allprofanity 38.0 %, @2toad/profanity 19.9 %,
  bad-words 4.8 %.
- **The independent set** (`bench/independent/`, `node bench/blind.mjs`): 2,612 disguises in 170
  techniques, written by an attacker who had never seen the code, the tests or the benchmark, on
  ten neutral stand-in words. Half of it may be studied to improve the engine; the other half is
  sealed and only counted.

  | | blocked |
  |---|---|
  | half A, open | 81.5 % (1,066 of 1,308) |
  | **half B, sealed** | **79.6 % (1,038 of 1,304)** |
  | innocent controls passed | 149 of 150 |

A benchmark written by the people it measures flatters them. Our own attack bench said 87 to 90 %
while the independent set said 73 % on its sealed half, before we fixed what it found. That is why
both are here, with the gap, and why the sealed half stays sealed.

## How it works

Four steps, the same in both engines. The details are in [docs/how-it-works.md](docs/how-it-works.md).

1. **Read the text as a person sees it.** Lookalike letters from other alphabets are folded to
   Latin (the confusables of Unicode UTS #39, plus upside-down letters, small capitals, letter
   emoji and the fonts of fancy-text generators); invisible characters, zalgo and separators are
   set aside but remembered; a right-to-left override is applied the way it is displayed.
2. **Try every plausible reading.** `1` is *i* and *l*, `|\|` is *n*, `0` is *o*, a `*` hides a
   letter, `rn` may be *m*. Each word gets a bounded set of readings, and each reading keeps track
   of which disguise it undid.
3. **Match, without refusing the innocent.** Short entries only match whole words; long, severe
   slurs are also sought inside words, with exceptions for the real words and names that contain
   them; every entry knows the languages where it is an ordinary word and the real names it
   collides with.
4. **Decide.** The preset turns each match into `allow`, `review` or `refuse`, according to the
   entry's category, severity and certainty, and to the project's language.

Unicode itself is frozen in the data (letters, numbers, marks, scripts, normalisation), so the
JavaScript and Python engines give the same verdict whatever the Unicode version of the runtime.

## Presets

Words sit on two axes: **severity** (4, a slur aimed at a group; 3, derogatory toward a group; 2,
vulgar; 1, merely pejorative) and **certainty** (clear; low ambiguity, a rare collision; high
ambiguity, a real name or an ordinary word somewhere). Each preset crosses them differently:

| preset | for | hate, clear | hate that collides with a name or a word | swear and sexual words | disguise with no known word |
|---|---|---|---|---|---|
| `relaxed` | adult communities | refuse | allow | allow | allow |
| `standard` (default) | social apps, games | refuse | **review** | allow | allow |
| `strict` | brands, public services | refuse | refuse (rare) or review (frequent) | review | allow |
| `kids` | under 13 | refuse | refuse or review | refuse | review |

The same words through each preset (real output):

| text | relaxed | standard | strict | kids |
|---|---|---|---|---|
| `r4ghead` | refuse | refuse | refuse | refuse |
| `Van Dyke` | allow | review | refuse | refuse |
| `fuck_you` | allow | allow | review | refuse |
| `b1tch` | allow | allow | review | review |
| `dаvе` (two Cyrillic letters) | allow | allow | allow | review |

Severity 1 words (like *nerd*) are never filtered by a preset; they are there if you ask for them.
The full grid is in [docs/severity.md](docs/severity.md).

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

**A brand or a public service**: your names protected from lookalike impersonation, personal data held.

```js
createGuard({ preset: 'strict', reserved: 'extended', protect: ['YourBrand', 'YourBrand Support'] });
```

**A multilingual community**: declare every language you serve. Words ordinary in one of them
pass; ambiguous words of those languages wake up.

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

Every option is in [docs/configuration.md](docs/configuration.md). A wrong one is refused when the
guard is built, with the closest valid name:

```text
SlurguardError: slurguard: unknown preset "standrd", did you mean "standard"?   (code UNKNOWN_PRESET, path preset)
```

## Around the verdict

What good moderation systems build around a filter, included:

```js
const result = guard.check('wh1te_p0wer');

result.code                         // 'HATE_DISGUISED': for logs and metrics, never the word
guard.message(result, 'fr')         // "Ce nom n'est pas disponible. Merci d'en choisir un autre."
guard.fingerprint('r4ghead')        // 'sg1-20ae424676455c0f', the same for 'R.A.G.H.E.A.D'
guard.checkFields({ username, display_name, bio })    // a whole profile, names also read together
guard.learn(moderatorDecisions)     // suggestions from your moderators, never applied by itself
guard.safeCode(8)                   // 'BHQCCXW9': a random code with no offensive word in any language
```

- **Reason codes**: `HATE`, `HATE_DISGUISED`, `OFFENSIVE`, `CUSTOM`, `RESERVED`, `IMPERSONATION`,
  `PERSONAL_DATA`, `DISGUISE_ATTEMPT`, `TOO_LONG`, `CONTROL_CHARACTERS`.
- **Messages for the person** in English, French, Spanish, German, Portuguese and Italian, for
  names and for text. They never say which word or which disguise was caught: telling someone what
  was caught teaches them how to get around it.
- **Fingerprints** give every disguise of the same word the same key: count the distinct spellings
  one account tries, and you see probing.
- **Whole profiles**: a slur split between two name fields is found; what only appears across
  fields is held, never refused.
- **Learning**: from your moderators' decisions, `learn` suggests names to allow, texts to add, and
  the entries your moderators keep overturning. You decide.

All of it is in the [API reference](docs/api.md).

## Managing the list

See it, search it, change it, and test it on your real users' names before switching it on:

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
`export`. `--terms` and `--why` print slurs: they exist for moderation only.

Before switching slurguard on for an existing community, run `audit` on the names you already have.

## Languages

48,869 entries in 325 languages: a hand-written core, a curated English list, codes and symbols
documented by the ADL, Bellingcat and the KAS, and the vocabulary of Wiktionary, checked against
the ordinary words of every language and against 670,742 real names and places.

Coverage is very uneven, and we say so: 48 languages have 100 entries or more; 203 have fewer than 10.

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
antisemitism, religion, homophobia, transphobia, ableism, misogyny, extremism, incitement.

**Set the project's language when you know it** (`locale`). Ambiguous words of that language only
wake up then, and words that are ordinary in it pass.

**Load only what you need.** All the data is about 13 MB; the core alone (hand-written entries,
codes, symbols) is about 510 kB, and each language is a separate pack:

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
| worst case, adversarial 64-character username | about 180 ms | about 25 ms |
| worst case, adversarial 4,096 characters | about 530 ms | about 270 ms |

Measured on a laptop under moderate load, 6 December 2026; worst cases measured again on
7 December 2026 with `bench/worst_case.py` and `bench/worst_case.mjs`, on harder texts (hill-climbed
toward the slowest input), after the Python matcher was indexed (64 characters: 320 ms before,
19 ms after; 4,096: 1.2 s before, 270 ms after). The JavaScript engine is next. Meanwhile, set
`maxLength` to your field's real limit and rate-limit checks per account, as for any expensive
validation.

- **No network, no eval, no dependencies, no telemetry.** The library reads its own JSON files and
  nothing else; nothing runs in the background; it keeps nothing about the texts it reads.
- **Bounded.** Every input is cut to `maxLength` before any work; readings are budgeted per word
  and on visible characters, so padding a text with junk does not switch a reading off; a text cut
  before reading is reported (`TOO_LONG`) and held, never silently allowed.
- **Hostile settings.** Settings may come from a file you do not fully trust: every value is checked
  when the guard is built, and only an object's own properties are read (an `allow` smuggled in
  through a prototype is ignored).
- **Deterministic.** The same text and settings always give the same verdict, in both languages.

Details, and how to report a vulnerability privately: [SECURITY.md](SECURITY.md). Who it is up
against and what it cannot do: [docs/threat-model.md](docs/threat-model.md).

## Limits

Real, measured, and listed so that you can decide with your eyes open.

- **It reads strings, not intentions.** A sentence condemning a slur by quoting it is treated like
  one using it. Hate written without a listed word (a new code, a euphemism, a slur implied by
  context, an emoji standing for a word) passes.
- **Most slurs it has never seen still get through**: 30.2 % caught on the unseen half of HateCheck
  in standard, 41.9 % with the language declared. Better than every filter we compared, and still low.
- **The vocabulary has not been reviewed by native speakers.** Most of it comes from Wiktionary. A
  word's group comes from Wiktionary's own slur categories; when only a definition suggests it, the
  word is held rather than refused. Slurs typed in Latin letters for Hindi, Arabic, Russian or
  Chinese, and caste slurs, are mostly missing.
- **Some disguises still pass**: short words written backwards or without their vowels, pig latin,
  `ri` for `n` and `l` for `i` (`rn` for `m` is read), phonetic respellings, a quarter of advanced
  leetspeak, transliteration into another script. See them technique by technique with
  `node bench/blind.mjs --techniques`.
- **Typos are not forgiven by default**: one letter away from a slur is also one letter away from a
  real word or a surname. `typos: true` forgives one letter on long hate slurs, held for a person;
  it held about 750 more real surnames on the benchmark.
- **Determined people will always find a spelling no list knows.** Use slurguard with reporting and
  human review, never instead of them.

## Questions

**Why not a machine-learning model?** Models read meaning, which a word list cannot. But they need
a server or a large download, can answer differently after an update, are hard to explain to the
person refused, and are known to flag identity terms (*gay*, *Black*, *Muslim*) as toxic. For
usernames and short public text, a transparent list that explains every verdict and never refuses a
name is the better first line. Use both if you can: slurguard first, a model on what it holds.

**Why three verdicts?** Because some cases cannot be decided from the string alone. *Van Dyke* is a
surname and contains a slur. Refusing it hurts a real person; allowing every collision lets real
slurs through. `review` puts the case in front of a person, and `audit` tells you how many there
will be before you switch on.

**Why does it allow a word I find offensive?** Probably because the word is also a real name or an
ordinary word in some language and your project's language is not declared, or because it is merely
pejorative (severity 1), which no preset filters. `slurguard find <word>` shows what an entry is and
why. If it is a real miss, please open an issue.

**Why was an innocent name refused?** That is the bug we care about most. Open an issue with the
template: each one becomes a test, and the fix usually becomes a rule for every similar name.

**Does it send anything anywhere?** No. No network, no telemetry, nothing stored.

**Can I use it in a commercial product?** Yes. The code is MIT. The data is CC BY-SA 4.0 (because
part of it comes from Wiktionary), which allows commercial use with attribution; changes to the data
itself must be shared under the same licence. See [NOTICE.md](NOTICE.md).

**Is the Python engine a port of the JavaScript one?** They are written separately and kept
identical by tests: 1,696 shared cases, and a parity check on about 46,000 texts (random,
adversarial, and both attack sets) after every change.

## The repository

| path | what is there |
|---|---|
| `js/` | the JavaScript engine (`src/`), its command line, the TypeScript definitions |
| `python/` | the Python engine, its command line, type signatures |
| `data/sources/` | what both engines are built from: the Wiktionary vocabulary, hand-written lists, the frozen Unicode table, the fancy-text fonts |
| `data/` | human decisions: exceptions, real-name collisions, words decided ordinary |
| `tools/` | builders: the data, the Wiktionary vocabulary, the tests, the false-positive finder |
| `tests/` | 1,696 shared cases, parity between the engines, precomputed forms |
| `bench/` | the benchmark, the attack bench, the independent set, their results |
| `docs/` | how it works, configuration, API, severity, data, threat model |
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

python3 bench/worst_case.py --texts /tmp/wc.json && node bench/worst_case.mjs /tmp/wc.json
                                    # worst-case timings on adversarial input
sh bench/run.sh                     # the whole benchmark, about 40 minutes
node bench/blind.mjs --techniques   # the independent set, technique by technique
```

Every change runs the tests and the parity check in CI on Node 20 and 22, Python 3.10 and 3.13. The
rules that will not change (never refuse a real name to catch a slur; JavaScript and Python
identical; no dependency; numbers measured, never estimated) are in [CONTRIBUTING.md](CONTRIBUTING.md).

## Contributing, data and licences

**The help that matters most**: a real name that gets refused, or a slur in your language that gets
through. [Open an issue](https://github.com/TristanUlrich/slurguard/issues/new/choose) with the
templates: each report becomes a test in the benchmark. Reviewing the list for your language is the
most useful thing anyone can do for this project: see [CONTRIBUTING.md](CONTRIBUTING.md).

**Licences**: the code is MIT; the word data is CC BY-SA 4.0. Sources and attributions in
[NOTICE.md](NOTICE.md), how the data was built in [docs/data.md](docs/data.md), what changed in
[CHANGELOG.md](CHANGELOG.md), what comes next in [ROADMAP.md](ROADMAP.md).

**Built on the work of others**: Wiktionary and its contributors, extracted by Kaikki.org
(wiktextract, Tatu Ylonen); HateCheck and Multilingual HateCheck (Paul Röttger and colleagues);
Unicode UTS #39; the dsojevic profanity list; the ADL, Bellingcat and KAS glossaries of hate codes;
the US Census, INSEE and GeoNames for the names it must never refuse.
