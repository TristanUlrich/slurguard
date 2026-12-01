# Changelog

## 0.1.0 (unreleased)

First version.

- Engines in JavaScript and Python, zero dependencies, identical verdicts.
- 34,712 entries in 325 languages: a hand-written core, a curated English list, and the bulk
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
