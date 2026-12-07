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
- **Phonetic respellings and deliberate typos**: about a quarter caught. Typo tolerance exists
  (`typos: true`) but is off by default because it holds about 750 more real surnames.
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
- Slurs in the half of HateCheck the vocabulary never reads: 33.5 % stopped in the standard preset,
  14.9 % refused outright. That number is low and is the main thing to raise. That half has been
  measured at every version and has guided decisions, so a fresh sealed set (from another source
  than HateCheck, split by root across languages) is needed before the next published figure.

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
4. **Benchmark**: confidence intervals, results per language, three tiers of data (development,
   validation, a test set opened once per release), the third-party HateCheck spelling variants
   added to the attack bench, timings on an idle machine.
5. **Disguises**: the weak readings above, each measured against the real-name bench before it
   ships.
6. **Packaging**: release to npm and PyPI with provenance and a software bill of materials, a
   CommonJS build, a smaller bundle for edge runtimes, CI on several Unicode versions.

## How to help

A real name that gets refused, or a slur in your language that gets through: open an issue with
the templates. Each report becomes a test. Reviewing a language is the most useful thing anyone can
do for this project.
