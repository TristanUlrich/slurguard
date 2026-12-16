# Roadmap

slurguard works, is tested and measured, and is not finished. This page says what is weak today,
measured, and what comes next. Nothing here is a promise of a date.

## Weak today (measured)

On the independent set (disguises written by someone who never saw the code, `node bench/blind.mjs`),
the open half shows where disguises still get through:

- **Words written backwards, without their vowels, or in pig latin**: not caught on short words.
  These readings exist only for long hate entries, because on short words they collide with real
  names.
- **Kerning tricks** (`ri` for `n`, `l` for `i`): mostly not caught, for the same reason (`ri` is
  in thousands of names).
- **Phonetic respellings and deliberate typos**: about a quarter caught. The wide reading of
  `strict` and `kids` reads one deliberate typo on the certain slurs of six letters or more, and
  only ever holds; it stays off in `relaxed` and `standard` because a word one letter from a slur
  is also one letter from a real surname.
- **Advanced leetspeak** (letters drawn with several symbols): about a quarter caught; simple
  leetspeak about 70 %.
- **Transliteration** of a slur into another script: barely caught.

On the vocabulary:

- Most of the 325 languages have only a few entries, taken from Wiktionary and never read by a
  native speaker. Transliterated slurs (Arabic, Russian, Chinese typed in Latin letters) and
  caste slurs are mostly missing. Hindi and Urdu in Latin letters cover only the words Wiktionary
  lists (197 spellings, held for a person), which caught 2 more of the 12 Hindi slurs of the open
  half of HateCheck and none of the sealed half.
- Severity comes from Wiktionary's labels and a few anchor slurs, not from speakers.
- Slurs in the half of HateCheck the vocabulary never reads: 56.3 % stopped in the standard preset,
  27.9 % refused outright (benchmark of 14 December 2026). That number is low and is the main thing to raise. That half has been
  measured at every version and has guided decisions, so a fresh sealed set (from another source
  than HateCheck, split by root across languages) is needed before the next published figure.

On messages:

- **Sentence rules** read the threats and attacks someone wrote down and miss many others: on the
  sealed half of the threat tests, 63.8 % are caught in English and between 9.8 and 59.7 % in the
  nine other languages; Chinese has none. See [docs/sentences.md](docs/sentences.md).
- **A message whose language is guessed** wakes the words of that language; two languages that
  score alike are both woken. Short messages give little to guess from.

On speed:

- **Worst-case speed**: an adversarial 64-character username can take about 50 ms in Python and
  10 ms in JavaScript, 4,096 characters about 270 ms and 100 ms (both matchers indexed on
  7 December 2026). Python is now the slower one. See [SECURITY.md](SECURITY.md).

## Next

1. **Reviews by native speakers**, two per language, starting with Hindi and Urdu, Arabic,
   Turkish, Bengali, Indonesian, Swahili, Vietnamese. A short form per word, a severity grid with
   anchor words, and their agreement measured. See [CONTRIBUTING.md](CONTRIBUTING.md).
2. **Transliterations and caste slurs**, language by language, only where a speaker has reviewed
   them, held for a person rather than refused (they collide with first names).
3. **Provenance per entry**: which source, which rule classified it, who reviewed it, so a faulty
   rule can be undone at once and a verdict can be explained without reading the code.
4. **Benchmark**: three tiers of data (development,
   validation, a test set opened once per release), the third-party HateCheck spelling variants
   added to the attack bench, timings on an idle machine.
5. **Disguises**: the weak readings above, each measured against the real-name bench before it
   ships.
6. **Packaging**: a release after 0.1.0 with what is described as unreleased in the
   [changelog](CHANGELOG.md), provenance and a software bill of materials, a CommonJS build, a smaller bundle for edge runtimes, CI on several Unicode versions.

## How to help

A real name that gets refused, or a slur in your language that gets through: open an issue with
the templates. Each report becomes a test. Reviewing a language is the most useful thing anyone can
do for this project.
