# Security

## What slurguard is built to withstand

- **Hostile input.** Every input is cut to `maxLength` code points (4,096 by default) before any
  work, and the letters it expands to are capped too (one Unicode character can become 18 letters).
  A word longer than 64 letters gets a single reading; an entry found more than 32 times is not
  looked for again; masked letters are only read in words of 40 letters or fewer. The e-mail and
  link patterns are bounded to the real limits (64 characters before the @, 63 per label) and run
  on chunks of at most 320 characters without spaces. Measured worst cases on 330 adversarial texts
  built from the most expensive characters (separators, multi-symbol letters, lookalikes, invisible
  characters, letters drawn above, right-to-left overrides), on a laptop under moderate load,
  6 December 2026: **about 70 ms in JavaScript and 270 ms in Python for a 64-character username;
  about 210 ms in JavaScript and 1.8 s in Python for 4,096 characters.** Ordinary names take tens
  of microseconds. These worst cases are too slow for Python and will be brought down; meanwhile,
  rate-limit checks per account, as you would for any expensive validation.
  **Set `maxLength` to your field's real limit** (64 for usernames): the cost falls with it.
- **Hostile settings.** Settings may come from a file you do not fully trust: unknown actions,
  presets and entry fields are rejected when the guard is built, never at check time; category
  names are plain keys (`__proto__` or `constructor` change nothing).
- **No network, no eval, no dependencies.** The library reads its own JSON files and nothing
  else. Nothing runs in the background.
- **Deterministic.** The same text and settings always give the same verdict, in JavaScript and
  in Python (checked on the whole benchmark and on 20,000 random texts on every change).
- **It never echoes the word.** `check()` returns identifiers, never the matched term, and no
  identifier spells its word (checked on every entry by `tests/forms.mjs`). `list()` and `find()`
  leave out terms, their precomputed forms and their exceptions unless you ask for terms.
  `explain()` adds the term, for logs that only you read.
- **Censoring long text.** `censor()` works piece by piece past `maxLength`, up to 65,536
  characters per call (longer input is refused with `TOO_LONG`).
- **Exhaustion.** Reading budgets are counted per word, not per text, and on visible characters:
  padding a text with invisible characters or junk words does not switch a reading off. A text
  cut before reading is reported (`TOO_LONG`) and held, never silently allowed.

## What it is not

A filter of strings, not of meaning. Someone determined to write hate can write it in a way no
list catches. Use it with reporting and human review, not instead of them.

## Reporting a vulnerability

For a crash, a hang, a way to make the engine slow, or a disagreement between the JavaScript and
Python engines, open a private security advisory on GitHub ("Security" tab, "Report a
vulnerability"). For a word that gets through or an innocent name that is refused, open a normal
issue with the templates provided: those are not secrets, they make the list better.
