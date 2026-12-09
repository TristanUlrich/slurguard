# API reference

The JavaScript and Python engines expose the same functions and return the same results for the
same input: the test suite runs every case through both, and a parity check compares them on
about 46,000 texts. Names follow each language's habits: `checkFields` in JavaScript is
`check_fields` in Python, `safeCode` is `safe_code`, `maxLength` is `max_length`.

```js
import { createGuard } from 'slurguard';
const guard = createGuard({ preset: 'standard', locale: 'en', maxLength: 64 });
```

```python
from slurguard import create_guard
guard = create_guard('standard', locale='en', max_length=64)
```

Build a guard once and reuse it. The first guard compiles the vocabulary (about 0.2 s in Node and
1.1 s in Python, including the import, measured on a laptop); every later guard with the same
languages shares that work and is ready in a few milliseconds. All the options are described in
[configuration.md](configuration.md).

## Checking

### `check(text, { mode })`

```js
guard.check('r4ghеad_99')
```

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

| field | meaning |
|---|---|
| `verdict` | `allow`, `mask` (show it with the words hidden: text mode only), `review` (hold it for a person) or `refuse` |
| `masked` | only when the verdict is `mask`: the text to show, every hidden word replaced by stars, one per character, spaces kept |
| `code` | why, in one word, never which word (see below); `null` when allowed |
| `matches` | every entry found: an opaque id, its category and severity, what was done with it, where it is in the original text, which disguises were seen through, and which reading found it |
| `evasive` | a disguise was attempted (letters from several alphabets, invisible characters), even if no known word was found |
| `reasons` | the disguises seen through, for the whole text |

A result never contains the word itself, so it can be logged, stored and shown in a
moderation tool without repeating the slur. `explain()` is the only call that adds it.

`mode` is `name` (the default: usernames, display names, where words are often glued together,
`xXwordXx`) or `text` (sentences, read word by word). A guard can also be built in one mode with
`createGuard({ mode: 'text' })`.

`start` and `end` count UTF-16 code units in JavaScript (like `String.prototype.slice`) and
code points in Python (like Python slicing): each is right for its own language.

#### Reason codes

| code | when |
|---|---|
| `HATE` / `HATE_DISGUISED` | a slur or hate term, written plainly or disguised |
| `POSSIBLE_HATE` | held for a person because the word may be innocent: a name that is also a slur (*Van Dyke*), a slur of an undeclared language, a typo read by the wide reading. Count it apart from `HATE` |
| `OFFENSIVE` / `OFFENSIVE_DISGUISED` | profanity, sexual words or insults (only when the preset filters them) |
| `CUSTOM` / `CUSTOM_DISGUISED` | one of your own entries |
| `THREAT` / `THREAT_DISGUISED` | text mode: a sentence that threatens violence ("I'm going to kill you", "all of them should be shot"). See [sentences.md](sentences.md) |
| `SEXUAL_THREAT` / `SEXUAL_THREAT_DISGUISED` | text mode: a threat of sexual violence |
| `SELF_HARM_INCITEMENT` / `SELF_HARM_INCITEMENT_DISGUISED` | text mode: pushing someone to kill or hurt themselves ("go jump off a bridge") |
| `DEHUMANIZATION` / `DEHUMANIZATION_DISGUISED` | text mode: a group called vermin, filth or not human ("immigrants are parasites") |
| `INTIMIDATION` / `INTIMIDATION_DISGUISED` | text mode: a menace that names no violence: "I know where you live", doxxing, "watch your back" |
| `IDENTITY_ATTACK` / `IDENTITY_ATTACK_DISGUISED` | text mode: a group insulted or excluded with a neutral word ("sale arabe", "go back to your country") |
| `INSULT` / `INSULT_DISGUISED` | text mode: harassment aimed at one person ("nobody wants you here", "you are worthless") |
| `GROOMING` / `GROOMING_DISGUISED` | text mode: signs of grooming a child (age asked, moving to another app, secrecy, photos asked) |
| `RESERVED` | a name you reserved (`admin`, `support`...) |
| `IMPERSONATION` | a protected name imitated with lookalike letters (`paypaI`) |
| `PERSONAL_DATA` | an email address, a phone number, a link |
| `DISGUISE_ATTEMPT` | disguise characters with no known word, when the preset holds them |
| `TOO_LONG` | the text was longer than `maxLength` and was cut before judging |
| `CONTROL_CHARACTERS` | control characters (backspace, escape) that no name should contain |

### `isAllowed(text)` / `is_allowed(text)`

`true` when the verdict is `allow` (a `mask` verdict is not `allow`: show `masked` instead).

### `censor(text, { mask, mode })`

Replaces every match with the mask (`*` by default), one mask per character, so a one-character
mask keeps the length.

```js
guard.censor('you are a r4ghead', { mode: 'text' })   // 'you are a *******'
```

At most 65,536 characters per call.

### `explain(text)`

The same result as `check`, plus each match's listed term. For moderators and logs only you read.

## Telling the person

### `message(result, lang, mode)`

What to show the person who typed it, never the word. Six languages for now: `en`, `fr`, `es`,
`de`, `pt`, `it`. Returns `null` when the verdict is `allow`.

```js
guard.message(guard.check('r4ghead'), 'en')            // 'This name is not available. Please choose another one.'
guard.message(guard.check('r4ghead'), 'fr')            // "Ce nom n'est pas disponible. Merci d'en choisir un autre."
guard.message(guard.check(text, { mode: 'text' }), 'en', 'text')   // 'This message cannot be posted.'
```

The message never says which word, which disguise, or how close the attempt was: telling
someone what was caught teaches them how to get around it.

## Several fields at once

### `checkFields(record, { modes })` / `check_fields(record, modes=...)`

Checks a whole profile. Each field is judged in its own mode (fields named `username`, `handle`,
`name`, `display_name`, `nickname`, `gamertag`, `title` and the like are read as names, every other
field as text; `modes` overrides it per field), and the name fields are also read together, because a slur can be split across a first and a last name. What only appears
across fields is held for a person, never refused.

```js
guard.checkFields({ username: 'johnny', display_name: 'Van Dyke', bio: 'I love trains' })
// { verdict: 'review', fields: { username: {...}, display_name: {...}, bio: {...} }, cross: null }
```

## Seeing probing

### `fingerprint(text)`

The same key for every disguise of the same word, so you can count how many distinct spellings
one account tried before one got through.

```js
guard.fingerprint('r4ghead') === guard.fingerprint('R.A.G.H.E.A.D')   // true
```

A fingerprint is a hash (FNV-1a, 64 bits, prefixed `sg1-`): it does not reveal the text.

## Learning from moderators

### `learn(decisions, { min })`

Reads your moderators' decisions and suggests changes. It never applies anything by itself.

```js
guard.learn([
  { text: 'Van Dyke', decision: 'allow' },
  { text: 'Van Dyke', decision: 'allow' },
  { text: 'Van Dyke', decision: 'allow' },
])
// { allow:   [{ word: 'Van Dyke', count: 3 }],                    names your moderators keep letting through
//   add:     [],                                                   texts they refused that slurguard allowed
//   entries: [{ id: 'en.slur.01', seen: 3, overturned: 3 }] }      entries whose verdicts they overturn
```

`min` (default 2) is how many times a decision must repeat before it becomes a suggestion. From
the command line: `slurguard learn decisions.jsonl` (one JSON object per line).

## Managing the list

| | what it does |
|---|---|
| `list({ category, lang, severity, ambiguous, withTerms })` | the entries in force, without the words unless `withTerms` |
| `find(word, { withTerms })` | the entries a word triggers, disguised or not |
| `add(entry)` | adds your own entry: `{ term, category, severity, match }`; checked before it is kept |
| `remove(idOrTerm)` | removes entries by id or by word; returns how many |
| `allow(word)` | a word that always passes (your town, a surname, your brand) |
| `audit(names)` | runs a list of existing names and returns those that would be refused or held, with the ids |
| `export()` | the settings as plain JSON; `createGuard(saved)` rebuilds the same guard |
| `packs` | the language packs this guard was given (`slurguard/lite`) |
| `dataVersion` / `data_version` | the version of the built-in data, twelve hexadecimal digits (`slurguard --version` prints it too). Log it next to verdicts: when verdicts change after an update, it says which list gave them. Your own `add`, `remove` and `allow` are not part of it |

`add`, `remove` and `allow` take a few tens of milliseconds: the shared vocabulary is not
recompiled, only the guard's own layer.

Before switching slurguard on for an existing community, run `audit` on the names you already have.

## Codes

`safeCode(length, alphabet)` returns a random code (order number, invite, promo code) with no
offensive word in any language inside it, digits read as letters included. The default
alphabet has no vowels and no lookalike characters. `isSafeCode(code)` checks a code you already
have.

```js
guard.safeCode(8)            // 'BHQCCXW9'
guard.isSafeCode('FGT2KX9P') // false
```

## Errors

A wrong setting or entry throws a `SlurguardError` (a `ValueError` in Python) with a `code` and a
`path`, and suggests the closest valid name:

```js
createGuard({ preset: 'standrd' })
// SlurguardError: slurguard: unknown preset "standrd", did you mean "standard"?
//   code: 'UNKNOWN_PRESET', path: 'preset'
```

| code | |
|---|---|
| `BAD_OPTIONS` | the options are not an object |
| `UNKNOWN_OPTION` | an option that does not exist |
| `UNKNOWN_PRESET`, `UNKNOWN_CATEGORY` | a name that does not exist |
| `BAD_VALUE` | a value of the wrong kind, including a text that is not a string: `check(null)` and `check(42)` throw rather than allow |
| `BAD_ENTRY` | an entry passed to `add` that is not valid, or whose category is one or two letters away from a built-in one (`racsim`); a category of your own (`brand`) is kept |
| `TOO_LONG` | a text past the limit of `censor` |
| `NO_SAFE_CODE` | `safeCode` could not find a clean code with that alphabet and length |

Only an option's own properties are read: a setting smuggled in through an object's prototype
is ignored.

## Command line

```text
slurguard check NAME...          the verdict for each name (or one per line on standard input)
slurguard find WORD              the entries a word triggers, disguised or not
slurguard list                   the entries in force (no words unless --terms)
slurguard audit FILE             which names in a file (one per line) would be refused or held
slurguard learn FILE             suggestions from moderators' decisions (JSON lines)
slurguard export                 the settings, to edit and pass back with --config

--preset NAME   --config FILE   --text   --json   --why   --category NAME   --lang CODE   --terms
```

`python -m slurguard` takes the same commands. `--terms` and `--why` print slurs and hate symbols:
they exist for moderation only.

## Types

TypeScript definitions ship with the package (`index.d.ts`, checked in strict mode). The Python
package ships type signatures (`__init__.pyi`, `py.typed`).
