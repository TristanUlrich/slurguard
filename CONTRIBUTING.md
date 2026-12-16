# Contributing

The most useful contributions are not code. They are **real names that get refused** and
**words in your language that get through**. Use the issue templates for both.

## Reviewing a language

Most of the vocabulary comes from Wiktionary and has never been read by a person who speaks the
language. If you do, you can help more than anyone:

1. Open your language's review sheet in [review/](review/): every word, numbered, with what
   slurguard does with it today and a link to its Wiktionary page. Eleven languages have one so
   far; for any other, ask in an issue and we will make it (`python3 tools/review_sheets.py xx`).
   Without a sheet: `data/sources/wiktionary.json` (filter by `"lang"`), or
   `npx slurguard list --lang <code> --terms`.
2. For each entry you disagree with, say why in your language's issue (label
   `language review`), by number: it is not offensive, it is a common name, it is offensive but
   in another sense, its category or severity is wrong. Missing words are just as welcome.
3. Decisions are written down with their reason in `data/exceptions.json`, so they can be undone.

## Changing the code or the data

- The data is built, never edited by hand: change `data/sources/` or the tools, then run
  `python3 tools/build_data.py`.
- Run the tests before opening a pull request:
  ```bash
  python3 tools/build_data.py
  node tests/run.mjs && python3 tests/test_cases.py && node tests/forms.mjs
  ```
- Any change that touches matching must keep the two engines identical: run the parity check
  (`tests/parity.mjs` then `tests/parity.py`) on `tests/fuzz.py` output.
- Any change to the list goes through the benchmark (`bench/run.sh`). A change that refuses a
  real name needs a written reason.

## Principles that will not change

- A real name refused is worse than a slur that gets through.
- No fuzzy refusal: one letter away from a slur is also one letter away from "bigger". The wide
  reading of `strict` and `kids` may hold such a word for a person, never refuse it.
- Nothing secret: every refusal can be explained, every list entry has a source.

## Licence of contributions

By contributing, you agree that your code is published under MIT and your data (entries,
exceptions, decisions) under CC BY-SA 4.0, and that you have the right to give it: write entries
yourself, or say exactly where they come from and under which licence. Lists under a
non-commercial licence (HurtLex, for example) cannot be used.

## Other people's personal data

Do not put a real person's name in an issue or a test unless it is a public statistic (a census
surname, a common first name, a place). Say "a surname in the US Census", not "my colleague".
