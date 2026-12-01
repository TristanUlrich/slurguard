# Security

## What slurguard is built to withstand

- **Hostile input.** Every input is cut to 4,096 code points before any work. There is no
  backtracking regular expression over user text in the matcher; the three regular expressions
  used for personal data (e-mail, link, phone) are bounded and run on at most 8,192 characters.
- **No network, no eval, no dependencies.** The library reads its own JSON files and nothing
  else. Nothing runs in the background.
- **Deterministic.** The same text and settings always give the same verdict, in JavaScript and
  in Python (checked on the whole benchmark and on 20,000 random texts on every change).
- **It never echoes the word.** `check()` returns identifiers, never the matched term, so a
  verdict can be logged or shown without repeating the slur. `explain()` adds the term, for
  logs that only you read.

## What it is not

A filter of strings, not of meaning. Someone determined to write hate can write it in a way no
list catches. Use it with reporting and human review, not instead of them.

## Reporting a vulnerability

For a crash, a hang, a way to make the engine slow, or a disagreement between the JavaScript and
Python engines, open a private security advisory on GitHub ("Security" tab, "Report a
vulnerability"). For a word that gets through or an innocent name that is refused, open a normal
issue with the templates provided: those are not secrets, they make the list better.
