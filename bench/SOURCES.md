# Benchmark sources

Downloaded by `sh bench/fetch.sh` on 1 December 2026. None of them is our own list:
that is what keeps the benchmark honest.

| set | source | license | what is taken |
|---|---|---|---|
| us-surnames | 2000 US Census, surnames borne by 100 or more people, compiled by FiveThirtyEight (github.com/fivethirtyeight/data, `most-common-name/surnames.csv`) | US federal government data (public domain); FiveThirtyEight compilation under CC BY 4.0 | 151,671 family names, with the number of bearers |
| fr-first-names | INSEE, first-names file since 1900, 2022 edition (`nat2022.csv`) | Licence Ouverte Etalab 2.0 | 36,963 first names, with the number of births |
| world-first-names, world-surnames | sigpwned/popular-names-by-country-dataset | CC0 1.0 | common first names of 106 countries and surnames of 75 countries, in their own script and romanised |
| cities | GeoNames, `cities15000` | CC BY 4.0 | usual name and ASCII name of the 33,000 cities above 15,000 inhabitants |
| neutral-phrases | HateCheck (Röttger et al. 2021) and Multilingual HateCheck (Röttger et al. 2022) | CC BY 4.0 | non-hateful sentences that name a group or use a slur homonym (`ident_neutral_nh`, `ident_pos_nh`, `slur_homonym_nh`) |
| hatecheck-slurs, slur-sentences | same | CC BY 4.0 | the `slur_h` sentences (hateful slur) in 11 languages, and the bare slur derived from them |
| hatecheck-swears | same | CC BY 4.0 | `profanity_nh`: swear words without hate, counted separately |
| identities | made by `build_cases.py` | ours | usernames that proudly state an identity (proud_gay, xX_deaf_Xx...) |
| disguised-hatecheck, disguised-sixfingers | made by `build_cases.py` | ours | 22 disguises applied to slurs in Latin script |
| toxicity (HateCheck part) | HateCheck and Multilingual HateCheck, built by `bench/toxicity/build.py` | CC BY 4.0 | threats, dehumanisation, identity attacks and their innocent counterparts (counter-speech, negation, objects, neutral mentions) in 11 languages, split into halves by template family |
| toxicity (independent part) | `bench/toxicity/independent.json`, written on 8 December 2026 by a separate agent that never read the code or the rules | ours | 1,492 English and French sentences: threats, self-harm incitement, sexual threats, intimidation, insults, and fifteen families of innocent traps (idioms, gaming, tech, news, quotes...) |
| toxicity (real comments) | Civil Comments (Jigsaw / Google), test and validation splits, huggingface.co/datasets/google/civil_comments, read by `bench/toxicity/build_civil.py` (downloaded 8 December 2026) | CC0 1.0 | 50,000 comments rated clean by every crowd score, and every comment rated as a threat, an identity attack or an insult (score 0.5 and above) |
| sixfingers-handwritten, sixfingers-list, sixfingers-swears | `tests/sixfingers-cases.json` and `data/sources/sixfingers.json` (SIXFINGERS) | Tristan Ulrich; code MIT, data CC BY-SA 4.0 (see NOTICE.md) | our own ground, measured separately |

Attributions to carry into the public README: FiveThirtyEight, INSEE, GeoNames,
Röttger et al. (HateCheck, Multilingual HateCheck), Unicode (UTS #39).

## The independent set

`bench/independent/blind-set.json`: 2,612 disguises and 150 innocent controls, written on
3 December 2026 by an attacker (a separate AI agent) who was given only the goal and never the
code, the tests or the benchmark. Ten neutral stand-in words (pineapple, turtle, banana, dog, cat,
wizard, cobra, nugget, potato, spider) take the place of slurs and are added as custom entries, so
the set measures disguises only and contains no slur. Half A (banana, cobra, nugget, spider, turtle)
may be studied to improve the engine; half B is sealed: the engine is never tuned on it, it is only
counted. Measured by `node bench/blind.mjs`; technique labels were translated from the author's
French.
