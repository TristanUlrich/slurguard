# Security

## What slurguard is built to withstand

- **Hostile input.** Every input is cut to `maxLength` code points (4,096 by default) before any
  work, and the letters it expands to are capped too (one Unicode character can become 18 letters).
  A word longer than 64 letters gets a single reading; an entry found more than 32 times is not
  looked for again; masked letters are only read in words of 40 letters or fewer. The e-mail and
  link patterns are bounded to the real limits (64 characters before the @, 63 per label) and run
  on chunks of at most 320 characters without spaces. Worst cases are measured by
  `bench/worst_case.py` and `bench/worst_case.mjs`: 360 adversarial texts built from the most
  expensive characters (separators, multi-symbol letters, lookalikes, ambiguous symbols, invisible
  characters, letters drawn above, right-to-left overrides, masks, upside-down letters), at 64 and
  4,096 characters, plus 64-character texts found by hill-climbing toward the slowest input
  (`--climb` in either script, against that engine). On a laptop under load (load average 3 to 8),
  7 December 2026:

  | | JavaScript | Python |
  |---|---|---|
  | adversarial 64-character username | about 10 ms | about 50 ms |
  | adversarial 4,096 characters | about 100 ms | about 270 ms |
  | an ordinary name | about 50 µs | about 190 µs |

  Python before and after the changes of 7 December 2026, same machine, same texts: 64 characters,
  320 ms to 19 ms on the texts hill-climbed against the old engine (slowest of the fixed set:
  37 ms to 18 ms); 4,096 characters, 1,181 ms to 268 ms; an ordinary name unchanged (187 and
  189 µs). JavaScript received the same changes the same day; before and after, same machine, same
  texts, three runs back to back: 64 characters, 258 to 290 ms down to 8 to 10 ms on 24 texts
  hill-climbed against the old JavaScript engine, the old Python engine and the new JavaScript one
  (slowest of the fixed set: 11 to 13 ms down to 5 to 6 ms); 4,096 characters, 288 to 574 ms down
  to 71 to 98 ms; an ordinary name 31 to 34 µs before, 22 to 27 µs after. The texts climbed
  against the old JavaScript engine are harder for Python too: 50 and 54 ms in two runs, hence
  the 50 ms above (25 ms on the texts climbed against Python itself). Meanwhile, rate-limit
  checks per account, as you would for any expensive validation. **Set `maxLength` to your field's
  real limit** (64 for usernames): the cost falls with it.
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
