# Configuration

Every option works the same in JavaScript (`createGuard({...})`) and Python
(`create_guard(preset, ...)`). Settings are plain JSON: `guard.export()` gives them back, and
passing that object to `createGuard` rebuilds the same guard.

## Presets

| preset | for | in one line |
|---|---|---|
| `relaxed` | adult communities | only unambiguous hate is refused; insults and swearing pass |
| `standard` (default) | social apps, games | hate refused; insults and swearing hidden in a message (`mask`), refused in a name when they hit hard (severity 3) and held otherwise; a word that is also a real name or an ordinary word is held for a person, never refused |
| `strict` | brands, public services | strong insults refused, swearing hidden, rare collisions refused, personal data held |
| `kids` | under 13 | everything of severity 2 and up refused; frequent collisions and disguise attempts held |

`mask` is the verdict a game chat wants for swearing: the message is shown with the words hidden.
The result carries the text to show in `masked` (`"shut up *****"`), so the client never cuts it
itself. A name cannot be shown half-hidden, so in name mode a `mask` rule refuses (severity 3 and up) or holds for a person (below). A swear word known only from the bulk dictionary is hidden only where its language is declared with `locale`.

See [severity.md](severity.md) for exactly what each preset does with each kind of word.

## Options

| option | type | default | what it does |
|---|---|---|---|
| `preset` | string | `standard` | the starting point |
| `mode` | `name` or `text` | `name` | `name`: words glued together count (`xXslurXx`). `text`: sentences, word by word |
| `categories` | object | from the preset | per category: `allow`, `mask`, `review`, `refuse`, `{ action, minSeverity }`, or by severity: `{ severity: { 2: 'mask', 3: 'refuse' } }` (each severity takes the nearest rule at or below it; below the lowest, `allow`) |
| `ambiguous` | `{ low, high }` | from the preset | what to do with words that collide with real names or ordinary words |
| `evasive` | action | from the preset | what to do when a disguise is attempted but no known word is found |
| `phraseDoubt` | action | `allow` in `relaxed`, `review` in `standard` and `strict`, `refuse` in `kids` | text mode: the most a threat gets when it may be innocent (a question, quotation marks, reported speech, game or joke talk, a third person). See [sentences.md](sentences.md) |
| `locale` | string or list | none | your project's language(s): words ordinary there pass, ambiguous words of that language wake up. `hr`, `sr` and `bs` also read the words the dictionary files under Serbo-Croatian (`sh`), `no` those under Bokmal and Nynorsk, `ar` the Arabic dialects (`arz`, `ary`, `apc`...). A word that is also a name stays asleep when written as one in the middle of a sentence (Hei Fan), except in German, which capitalizes every noun |
| `guessLocale` | boolean | `true` | text mode, when no `locale` is set: the language a message's common words point to wakes its contextual words for that message (two languages when they score alike; Spanish and Portuguese too for Galician, Spanish for Catalan). A word ordinary in that language stays asleep, and so does a word that is also a name or a place when it is written as one, with a capital (Robert; ficken in small letters is the word), and the guess silences nothing. `false` keeps the behaviour of earlier versions |
| `languages` | list | all | load only these languages' entries (nazi slogans always stay) |
| `packs` | list | none | (`slurguard/lite`) language packs to add: `import fr from 'slurguard/packs/fr.json'` |
| `polysemous` | boolean | `false` | also use words their own language mostly uses innocently (apple, banana) |
| `typos` | boolean | `false` | forgive a deliberate typo (one letter off) on the certain hate slurs of six letters or more (and your own `custom` words), held for a person; the wide reading includes it |
| `wide` | boolean | `true` in `strict` and `kids`, else `false` | the wide reading: `typos`, plus words written backwards from five letters instead of six or seven; held for a person, never refused; 40 more real names held of 233,614 on the benchmark in `strict` |
| `maxLength` | number | 4096 | judge at most this many characters; set it to your field's limit (64 for usernames) so no input can cost more |
| `allow` | list | none | words that always pass (your town, a surname, your brand) |
| `remove` | list | none | entries to take out, by id or by word |
| `add` | list | none | your own entries: `{ term, category, severity, match }` |
| `reserved` | `true`, `'extended'` or list | none | names nobody may take: a short built-in list, 600+ web paths and roles, or yours |
| `protect` | list | none | names that must not be imitated with lookalike letters (`paypaI` for PayPal) |

In Python, options are keyword arguments in snake_case: `max_length=64`, `locale='fr'`. The saved JSON from
`export()` keeps the JavaScript names (`maxLength`), so one file works in both languages, and
`create_guard(**saved)` accepts them.

Every function (verdicts, reason codes, user messages, fingerprints, whole profiles, learning
from moderators, codes, errors) is described in [api.md](api.md).

## Managing the list

| | JavaScript | Python | command line |
|---|---|---|---|
| see the list (no words unless asked) | `guard.list({ category, lang })` | `guard.list(category=..., lang=...)` | `slurguard list --lang fr` |
| find what a word triggers, disguised or not | `guard.find('n3gr0')` | `guard.find('n3gr0')` | `slurguard find n3gr0` |
| explain a verdict | `guard.explain(text)` | `guard.explain(text)` | `slurguard check "..." --why` |
| remove, add, allow | `guard.remove(id)`, `guard.add({...})`, `guard.allow('Scunthorpe')` | same names | in a settings file |
| test your settings on your real users' names | `guard.audit(names)` | `guard.audit(names)` | `slurguard audit names.txt` |
| save and reload settings | `guard.export()` / `createGuard(saved)` | `guard.export()` / `Guard(saved)` | `slurguard export > rules.json`, then `--config rules.json` |

Before switching slurguard on for an existing community, run `audit` on the names you already
have: it shows exactly which ones would be refused or held, and why.

## Codes

`guard.safeCode(8)` returns a random code (order number, invite, promo code) that contains no
offensive word in any language, digits read as letters included. `guard.isSafeCode(code)` checks
one you already have. The default alphabet has no vowels and no lookalike characters.
