# Changelog

## 0.1.0 (unreleased)

First version.

- Attack bench (`bench/attacks.py`, `bench/attacks.mjs`): 61 disguising techniques applied to the
  same slurs, every filter measured, in the report. Disguises seen through, standard preset:
  73.7 % before the changes below, 89.8 % after; same real names refused or held (48 and 211 on
  238,358).
- New readings: right-to-left override read as displayed; letters in parentheses; braille; small
  letters drawn above (U+0363 to U+036F); letters drawn with several symbols (`|\|`, `/\`, `()`);
  a symbol standing for the last letter of a word; emoji between letters skipped; every letter
  doubled; turned letters read by what they are turned from; slogans read word by word through
  stretched, doubled and reversed words; a mask for every vowel.
- Whole-word readings (a whole entry only): a word in one other alphabet with rough lookalikes,
  phonetic transliteration from Cyrillic, the Russian keyboard layout; held for a person at most:
  a word split by a space or glued behind a usual prefix (short entries), written backwards (seven
  letters or more), without its vowels (hate entries).
- The emoji table (Extended_Pictographic) is frozen in the data, so both engines skip the same
  emoji whatever their Unicode version.
- Faster on adversarial input: multi-symbol letters indexed by their first symbol, at most eight
  masked readings, the script pass made linear.

- Vocabulary recall (measured on the half of HateCheck the vocabulary may be read against, then
  on the half it never reads): inflected forms of the slurs taken from Wiktionary's own tables, each
  with its own collision check and its lemma's doubts; glosses that are English slurs classify the
  word (a slur glossed "faggot" is homophobic, not a mere swear word); words of two Chinese,
  Japanese or Korean characters kept; simplified Chinese spellings; the Arabic article. 51,544
  entries. Same real names refused or held as before, in every preset.
- "Written exactly, accents included" now looks through a disguise on top (fullwidth, lookalike
  letters, separators, invisible characters, an accent typed as a combining mark): "ｐéｄé" and
  "p.é.d.é" are still exact, "pede" still is not. Same rule in both engines.
- `tools/find_false_positives.py` writes source ids again (built data has opaque ids), and
  `tools/build_data.py` accepts either.
- Engines in JavaScript and Python, zero dependencies, identical verdicts.
- 51,544 entries in 325 languages: a hand-written core, a curated English list, and the bulk
  vocabulary of Wiktionary with five safety rules (ambiguity by language, no folding, whole
  words, own script, real-name collisions).
- Four presets (relaxed, standard, strict, kids), per-category rules with severity thresholds,
  per-word management, project language, polysemous words on request.
- Disguises: lookalike letters (UTS #39 plus upside-down, small capitals, letter emoji),
  leetspeak with several readings, separators, invisible characters, stretched letters, masks,
  glued slogans, spelled-out letters, zalgo.
- Reserved names, impersonation of protected names, personal data in names.
- Safe random codes (`safeCode`, `isSafeCode`).
- Language packs: `slurguard/lite` plus `slurguard/packs/<lang>.json`; `languages=[...]` in Python.
- A public benchmark against 17 filters and settings.
