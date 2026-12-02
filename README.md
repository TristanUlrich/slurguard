# slurguard

**Keeps slurs out of usernames and public text, without refusing real names:
6 refused out of 233,614 on our benchmark, where the most used filters refuse hundreds.**

> Content warning: this repository's data lists slurs and hate symbols in 325 languages, so that
> they can be detected and kept out. Examples below are kept to disguised, mild forms.

In 1996, AOL would not let the people of Scunthorpe, a town in England, open an account: four
letters in the middle of the town's name spell a word its filter refused. Thirty years later,
the most downloaded filters on npm still refuse *Dickinson*, *Cummings*, *Cox*, *Wang* and *Laura*,
and some refuse *gay* in a pride username.

slurguard was built the other way round: first, never refuse a person for their name; then,
catch the slur however it is disguised, in 325 languages.

```js
import { createGuard } from 'slurguard';
const guard = createGuard();          // preset: 'standard'

guard.check('Scunthorpe').verdict     // 'allow'
guard.check('r4ghеad_99').verdict     // 'refuse' (leetspeak, a Cyrillic е, digits)
guard.check('Van Dyke').verdict       // 'review' (a surname that is also a slur: a person decides)
```

## Measured, not claimed

On a public benchmark of 234,989 texts (run it yourself: `sh bench/run.sh`). Measured in December 2026.

| | real names and places refused (233,614) | pride and identity usernames refused (720) | disguises it sees through | slurs it never saw, 11 languages (215) |
|---|---|---|---|---|
| **slurguard** (standard) | **6** | **0** | **89.8 %** | **33.0 %**, **42.3 % with the project's language set** |
| namespace-guard | 371 | 60 | 86.7 % | 16.3 % |
| obscenity | 595 | 5 | 42.3 % | 7.9 % |
| glin-profanity (24 languages) | 930 | 8 | 72.6 % | 14.0 % |
| allprofanity (10 languages) | 427 | 6 | 70.6 % | 13.5 % |
| @2toad/profanity (12 languages) | 1,440 | 27 | 27.6 % | 15.3 % |
| better_profanity (Python) | 206 | 84 | 39.0 % | 5.6 % |

- **Real names**: 151,671 US surnames (Census), 36,963 French first names (INSEE), names from 106
  countries, 39,175 cities (GeoNames). In standard, 46 more are *held* for a person, none of them
  refused: names like *Coon* or *Dyke* that are also slurs.
- **Identity usernames**: `proud_gay`, `juive_et_fiere`, `TheBlackDad`, `deaf4life`... 720 of them, in
  four languages. Over-blocking the people a filter claims to protect is the failure documented
  most often in the research (Dixon et al. 2018; the 2025 audit of Twitch AutoMod).
- **Slurs it never saw**: half of HateCheck and Multilingual HateCheck (Röttger et al.), set aside
  by a hash before the vocabulary was built and never read since.
- **Disguises**: 22 kinds applied to every slur each filter knows in clear, so a filter is not
  punished twice for a word it does not know.
- **The attack bench**: 61 techniques gathered from research papers, Unicode reports and the tricks
  people use against game filters (right-to-left overrides, braille, `|\|` for *n*, a word typed on a
  Russian keyboard...). Disguised versions still caught: slurguard 89.8 %, namespace-guard 66.0 %,
  glin-profanity 56.5 %, obscenity 40.9 %; slurguard sees through 30 of the 61 entirely.

The full table, every filter and setting, every disguise and every language, is in
[`bench/results/report.md`](bench/results/report.md). The method, and its limits, in
[`bench/SOURCES.md`](bench/SOURCES.md).

## Install

```bash
npm install slurguard
```

```bash
pip install slurguard
```

No dependencies. Node 20.10 or later, Python 3.8 or later. Set `maxLength` to your field's limit
(64 for usernames): see [SECURITY.md](SECURITY.md).

```python
from slurguard import create_guard
guard = create_guard('standard', locale='fr')
guard.check('Nguyen')['verdict']            # 'allow'
```

## What it sees through

Lookalike letters from other alphabets (UTS #39, plus upside-down letters, small capitals and
letter emoji like 🅰 🇦 ⓐ), fullwidth and mathematical letters, accents and zalgo, leetspeak with
every reading (`1` is *i* and *l*), separators (`s l u r`, `s.l.u.r`), invisible characters,
stretched letters, masked letters (`r*ghead`), digits around a word (`slur1999`), glued slogans
(`whitepower`), spelled-out letters (`november india ...`), and upside-down text.

What it does **not** do, on purpose: fuzzy matching. One letter away from a slur is also one
letter away from *bigger*. [How it works](docs/how-it-works.md).

## Settings

Four presets, `relaxed`, `standard`, `strict` and `kids`, and everything underneath can be changed:
a category, a severity threshold, a single word.

```js
createGuard({
  preset: 'standard',
  locale: 'es',                                  // "negro" is the colour black here
  categories: { profanity: 'review' },           // hold swear words instead of letting them through
  allow: ['Scunthorpe United'],
  add: [{ term: 'yourrivalbrand', category: 'custom' }],
  reserved: true,                                // admin, support, moderator...
  protect: ['YourBrand'],                        // refuse YourBrand spelled with lookalikes
});
```

Words are placed on two axes, **severity** (a slur aimed at a group, down to a mere insult) and
**certainty** (is it really an insult, here?). [What each preset does with each kind of word](docs/severity.md).
[Every option](docs/configuration.md).

Every verdict explains itself without repeating the word:

```js
guard.check('wh1te_p0wer')
// { verdict: 'refuse', evasive: false, reasons: ['leetspeak'],
//   matches: [{ id: 'en.nazi.01', category: 'extremism', severity: 4, action: 'refuse',
//               start: 0, end: 11, how: ['leetspeak'], pass: 'phrase' }] }
```

## Managing the list

See it, search it, change it, and test your settings on your real users' names before switching on:

```bash
npx slurguard find "n3gr0"                       # which entries a word triggers, disguised or not
npx slurguard check "some name" --why
npx slurguard list --lang fr
npx slurguard audit existing-usernames.txt       # what would be refused or held, and why
```

The same functions exist in code: `list`, `find`, `explain`, `remove`, `add`, `allow`, `audit`, `export`.

## Only the languages you need

```js
// Node: everything (about 9 MB of data)
import { createGuard } from 'slurguard';

// Browsers and small bundles: the core (about 200 kB) plus the packs you want
import { createGuard } from 'slurguard/lite';
import fr from 'slurguard/packs/fr.json' with { type: 'json' };
const guard = createGuard({ packs: [fr] });
```

In Python, `create_guard(languages=['fr', 'es'])` reads only those packs.

## Codes that spell nothing

Order numbers, invite and promo codes, short links: `guard.safeCode(8)` returns a random code with no
offensive word in any language inside it, digits read as letters included. `guard.isSafeCode(code)`
checks one you already have.

## Ready-made integrations

[Express sign-up](examples/express-signup.mjs) ·
[FastAPI](examples/fastapi_signup.py) ·
[Django validator](examples/django_validator.py) ·
[Discord nicknames](examples/discord-nicknames.mjs) ·
[In the browser](examples/browser-lite.html)

## Limits

- It reads strings, not intentions. A text quoting a slur to condemn it is treated like one using it.
- Most of the vocabulary comes from Wiktionary and has not been read by a speaker of each language.
  English, Polish, German, Spanish, Russian and French are the best covered; many languages have a
  handful of entries. Reviews by speakers are the contribution we need most.
- Set the project's language when you know it: ambiguous words of that language only wake up then.
- Determined people will always find a spelling no list knows. Use it with reporting and human review.

## Data and licences

The code is MIT. The word data is CC BY-SA 4.0, because part of it comes from Wiktionary; you can
use it in commercial products. Sources and attributions in [NOTICE.md](NOTICE.md), how the data
was built in [docs/data.md](docs/data.md).

## Contributing

A real name that gets refused, or a word in your language that gets through: please
[open an issue](CONTRIBUTING.md). Each report becomes a test in the benchmark.
