# Threat model and limits

What slurguard is meant to stop, who it is up against, and what it cannot do. Read this before
relying on it.

## What it protects

A name or a short public text (username, display name, team name, bio, chat line) that would put a
slur, a hate slogan or a hate code in front of other people. And, just as important, the people
who must never be refused: someone called Dickinson, Cox, Nguyen or Van Dyke, a town called
Scunthorpe, a user called `proud_gay` or `juive_et_fiere`.

## Who it is up against

| attacker | what they do | what slurguard does |
|---|---|---|
| **casual** | types the word, maybe with capitals or digits | caught: the plain vocabulary, digits glued on, stretched letters |
| **practiced** | leetspeak, separators, lookalike letters from other alphabets, fancy-text generators, invisible characters, zalgo, upside-down text | caught for most techniques: 62 techniques are measured on the attack bench, and an independent set written by someone who never read the code is caught at 80.5 % on its sealed half (84.1 % in `strict`) |
| **adaptive** | tries spellings until one passes | `fingerprint()` gives every disguise of a word the same key, so you can count distinct attempts per account and act on the pattern; `message()` never says what was caught |
| **using an AI to find a bypass** | asks a model for spellings a filter will miss | the techniques such a model proposes (transliteration, phonetic respellings, words split across fields, a letter per line) are in the attack bench; many are caught, some are not (see below) |
| **reading the code** | studies the readings and their limits | budgets are per word, not per text, so filling a text with junk does not switch the reading off; truncation is reported (`TOO_LONG`) and held |
| **hostile input** | very long text, characters that expand to many letters, catastrophic patterns | every input is cut before any work; costs are bounded (see [SECURITY.md](../SECURITY.md)) |
| **hostile settings** | a settings file with a smuggled `allow`, a prototype property | own properties only, every value checked, errors at build time |

## What no word filter can catch

These are limits of reading strings, not bugs we will fix next week. They are the reason a filter
must sit beside reporting and human moderation, never replace them.

- **Meaning without words.** "You know what you are", a dog whistle the list does not know yet, a
  slur implied by context. slurguard reads characters, not intent.
- **Euphemisms and new coded words.** Communities invent new codes faster than any list. The ones
  documented by the ADL, Bellingcat and the KAS are in the list; next month's are not.
- **The concept, drawn.** An emoji or a sequence of emoji standing for a slur, ASCII art, a slur
  written one letter per line or one letter per message.
- **Truncations and near misses.** Half a word, or a word one letter off. One letter away from a
  slur is also one letter away from a real word or name, so this is off in `relaxed` and
  `standard`. The wide reading of `strict` and `kids` (`wide: true` anywhere) forgives one letter on
  the certain hate slurs of six letters or more, held for a person, and costs 40 more real names
  held on the benchmark.
- **Quoting is not using.** A sentence condemning a slur by naming it is treated like one using it.
- **Another language.** A slur in a language whose vocabulary is thin (most of the 325 have only
  a few entries, read from Wiktionary without a native speaker's review) will often pass. So will
  a slur from a well covered language typed in Latin letters (Hindi, Arabic, Russian, Chinese
  transliterations are mostly missing).

## What it can get wrong the other way

- **Real names.** On the benchmark, 4 real names and places out of about 233,600 are refused in
  the standard preset and a few dozen are held for a person. Every collision found becomes a
  rule; report the ones we miss.
- **Ordinary words of a language you declare.** `locale` wakes up the ambiguous words of that
  language, and some of them are ordinary there. Words a person has decided are ordinary are
  listed in `data/ordinary-words.json` and never woken.
- **Severity.** Most severities come from Wiktionary's labels and a set of anchor slurs, not from
  speakers of each language. See [severity.md](severity.md).

## What it does not do at all

No network calls, no telemetry, no model, no storage. It keeps nothing about the texts it reads.
