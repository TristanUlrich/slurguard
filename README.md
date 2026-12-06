# slurguard

**Keeps slurs out of usernames and short public text, sees through disguised letters, and does
not refuse real names: 5 refused out of 233,614 on our benchmark, where the most used filters
refuse hundreds.**

> **Status: early, and not finished.** Version 0.1, tested and measured, not yet on npm or PyPI.
> It is already better than the filters we compared it with on real names and on disguises, and
> still misses most slurs it has never seen (about 30 %). The numbers below say exactly what works
> and what does not; [ROADMAP.md](ROADMAP.md) says what comes next.

> Content warning: this repository's data lists slurs and hate symbols in 325 languages, so that
> they can be detected and kept out. Examples below are kept to disguised, mild forms.

In 1996, AOL would not let the people of Scunthorpe, a town in England, open an account: four
letters in the middle of the town's name spell a word its filter refused. Thirty years later,
the most downloaded filters on npm still refuse *Dickinson*, *Cummings*, *Cox*, *Wang* and *Laura*,
and some refuse *gay* in a pride username.

slurguard was built the other way round: first, never refuse a person for their name; then,
catch the slur however it is disguised.

```js
import { createGuard } from 'slurguard';
const guard = createGuard({ maxLength: 64 });   // preset: 'standard'

guard.check('Scunthorpe').verdict     // 'allow'
guard.check('r4ghеad_99').verdict     // 'refuse' (leetspeak, a Cyrillic е, digits)
guard.check('Van Dyke').verdict       // 'review' (a surname that is also a slur: a person decides)
```

Three verdicts, not two: `allow`, `refuse`, and `review` for what a person should look at. Every
result says why without repeating the word, so it can be logged and shown in a moderation tool.

## Measured, not claimed

On a public benchmark of 234,988 texts, measured on 6 December 2026 with this exact version. Run it
yourself: `sh bench/run.sh` (about 40 minutes).

| | real names and places refused (233,614) | pride and identity usernames refused (720) | disguises it sees through | slurs it never saw, 11 languages (215) |
|---|---|---|---|---|
| **slurguard** (standard) | **5** | **0** | **87.2 %** | **30.2 %**, **41.9 % with the project's language set** |
| namespace-guard | 371 | 60 | 86.7 % | 16.3 % |
| obscenity | 595 | 5 | 42.3 % | 7.9 % |
| glin-profanity (24 languages) | 930 | 8 | 72.6 % | 14.0 % |
| allprofanity (10 languages) | 427 | 6 | 70.6 % | 13.5 % |
| @2toad/profanity (12 languages) | 1,440 | 27 | 27.6 % | 15.3 % |
| better_profanity (Python) | 206 | 84 | 39.0 % | 5.6 % |

- **Real names**: 151,671 US surnames (Census), 36,963 French first names (INSEE), names from 106
  countries, 39,175 places (GeoNames). In standard, 23 more are *held* for a person, none of them
  refused: names like *Coon* or *Dyke* that are also slurs.
- **Identity usernames**: `proud_gay`, `juive_et_fiere`, `TheBlackDad`, `deaf4life`... 720 of them,
  in four languages. Blocking the very people a filter claims to protect is the failure documented
  most often in the research (Dixon et al. 2018; the 2025 audit of Twitch AutoMod).
- **Slurs it never saw**: half of HateCheck and Multilingual HateCheck (Röttger et al.), set aside by
  a hash before the vocabulary was built and never read since. This is the weakest number here, and
  the one we most want to raise.
- **Disguises**: 22 kinds applied to every slur each filter knows written plainly, so a filter is
  not punished twice for a word it does not know.

### Two attack sets

- **The attack bench** (`bench/attacks.py`): 61 techniques gathered from research papers, Unicode
  reports and the tricks people use against game filters (right-to-left overrides, braille, `|\|`
  for *n*, a word typed on a Russian keyboard...). Disguised versions still caught: slurguard
  87.3 %, namespace-guard 66.0 %, glin-profanity 56.5 %, obscenity 40.9 %.
- **The independent set** (`bench/independent/`, `node bench/blind.mjs`): 2,612 disguises in 170
  techniques, written by an attacker who had never seen the code or the tests, on ten neutral
  stand-in words. Half of it may be studied to improve the engine; the other half is sealed and
  only counted. **Sealed half: 79.6 % blocked.** 149 of its 150 innocent controls pass.

We wrote the attack bench ourselves, and a benchmark written by the people it measures flatters
them: our own bench said 87 to 90 % when the independent set said 73 % before we fixed what it
found. That is why both are here, with the gap.

The full table (every filter and setting, every disguise, every language) is in
[`bench/results/report.md`](bench/results/report.md); the method and its limits in
[`bench/SOURCES.md`](bench/SOURCES.md).

## What it sees through

Lookalike letters from other alphabets (UTS #39, plus upside-down letters, small capitals, letter
emoji like 🅰 🇦 ⓐ and the fonts of fancy-text generators), fullwidth and mathematical letters,
accents and zalgo, leetspeak with every reading (`1` is *i* and *l*), letters drawn with several
symbols (`|\|`), separators (`s l u r`, `s.l.u.r`, `s*l*u*r`), invisible characters, stretched
letters, masked letters (`r*ghead`), digits around a word (`slur1999`) and digits of every script,
glued slogans (`whitepower`), spelled-out letters, right-to-left overrides, braille, and
upside-down text.

What it does **not** do by default: forgive typos. One letter away from a slur is also one letter
away from a real word or a surname; `typos: true` turns it on, held for a person.
[How it works](docs/how-it-works.md).

## Install

Not published yet. To try it today:

```bash
git clone https://github.com/TristanUlrich/slurguard.git
cd slurguard
python3 tools/build_data.py      # builds js/data and python/slurguard/data from data/sources
```

Then, in Node 20.10 or later, `import { createGuard } from './js/src/index.mjs'`; in Python 3.9 or
later, put `python/` on your path and `from slurguard import create_guard`. No dependencies in
either. The npm and PyPI packages (`npm install slurguard`, `pip install slurguard`) will follow.

```python
from slurguard import create_guard
guard = create_guard('standard', locale='fr', max_length=64)
guard.check('Nguyen')['verdict']            # 'allow'
```

Set `maxLength` to your field's real limit (64 for usernames): see [SECURITY.md](SECURITY.md).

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

Words sit on two axes, **severity** (a slur aimed at a group, down to a mere insult) and
**certainty** (is it really an insult, here?). [What each preset does with each kind of word](docs/severity.md).
[Every option](docs/configuration.md).

## Around the verdict

```js
const result = guard.check('wh1te_p0wer');
result.code                         // 'HATE_DISGUISED': for logs and metrics, never the word
guard.message(result, 'fr')         // "Ce nom n'est pas disponible. Merci d'en choisir un autre."
guard.fingerprint('r4ghead')        // the same key for every spelling of it: count probing per account
guard.checkFields({ username, display_name, bio })   // a whole profile, names also read together
guard.learn(moderatorDecisions)     // suggestions from your moderators, never applied by itself
guard.safeCode(8)                   // a random code with no offensive word in any language
```

Everything is in the [API reference](docs/api.md).

## Managing the list

See it, search it, change it, and test your settings on your real users' names before switching on:

```bash
slurguard find "n3gr0"                       # which entries a word triggers, disguised or not
slurguard check "some name" --why
slurguard list --lang fr
slurguard audit existing-usernames.txt       # what would be refused or held, and why
slurguard learn decisions.jsonl              # what your moderators keep overturning
```

(`node js/src/cli.mjs` or `python -m slurguard` until the packages are published.) The same
functions exist in code: `list`, `find`, `explain`, `add`, `remove`, `allow`, `audit`, `export`.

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

## Ready-made integrations

[Express sign-up](examples/express-signup.mjs) ·
[FastAPI](examples/fastapi_signup.py) ·
[Django validator](examples/django_validator.py) ·
[Discord nicknames](examples/discord-nicknames.mjs) ·
[In the browser](examples/browser-lite.html)

## Limits

Read [the threat model](docs/threat-model.md) before relying on it. In short:

- **It reads strings, not intentions.** A sentence condemning a slur by quoting it is treated like
  one using it, and hate written without a listed word (a new code, a euphemism, an emoji standing
  for a slur) passes.
- **Most slurs it has never seen still get through**: 30.2 % caught on the unseen half of
  HateCheck, 41.9 % with the language declared.
- **The vocabulary has not been reviewed by native speakers.** Most of it comes from Wiktionary.
  English, Polish, German, Spanish, Russian and French are the best covered; many of the 325
  languages have a handful of entries; slurs typed in Latin letters for Hindi, Arabic, Russian or
  Chinese are mostly missing.
- **Some disguises still pass**: words written backwards or without vowels when short, kerning
  tricks (`rn` for `m` is read, `ri` for `n` is not), phonetic respellings, advanced leetspeak.
  Measured technique by technique in `node bench/blind.mjs --techniques`.
- **Set the project's language when you know it**: ambiguous words of that language only wake up then.
- **Determined people will always find a spelling no list knows.** Use it with reporting and human
  review, not instead of them.

## Two engines, one behaviour

JavaScript and Python, written separately, give the same verdict for every input: 1,696 shared
test cases run through both, and a parity check compares them on about 46,000 texts (random,
adversarial and the attack sets) on every change. Unicode itself is frozen in the data, so a
runtime's Unicode version cannot make them disagree.

## Data and licences

The code is MIT. The word data is CC BY-SA 4.0, because part of it comes from Wiktionary; you can
use it in commercial products. Sources and attributions in [NOTICE.md](NOTICE.md), how the data
was built in [docs/data.md](docs/data.md).

## Contributing

A real name that gets refused, or a word in your language that gets through: please
[open an issue](CONTRIBUTING.md). Each report becomes a test in the benchmark. Reviewing the list
for your language is the most useful thing anyone can do for this project.
