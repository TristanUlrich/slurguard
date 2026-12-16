# Licences, attributions and content notice

> **Content warning.** slurguard's data contains slurs, insults and hate symbols in 325
> languages, including nazi codes and slogans. They are published for one purpose: to detect them
> and keep them out of public spaces (moderation, defence against hate). Showing them serves that
> purpose when it explains a verdict, documents what a filter stops or helps a person review the
> list; never use them to endorse or spread what they say.

## The code

Everything under `js/src`, `python/slurguard/*.py`, `tools`, `tests`, `bench` and `examples` is under
the MIT licence (`LICENSE`), copyright (c) 2026 Tristan Ulrich.

## The data

The word data (`data/`, and the built files in `js/data` and `python/slurguard/data`) is under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), because part of it is derived from
Wiktionary.

**What this means for you.** Using slurguard in a product, commercial or not, is fine. Running it on
a server is not a redistribution of the data. If you **redistribute the data itself** (in an app, a
browser bundle, a modified list), keep this notice and the attributions below; if you **modify the
data** and redistribute it, share your modified data under CC BY-SA 4.0 too. Your own code stays
under your own licence.

| part of the data | source | licence | changes made |
|---|---|---|---|
| Hand-written core (80 entries) | written for SIXFINGERS by Tristan Ulrich | CC BY-SA 4.0 here | |
| English list (682 entries) | [dsojevic/profanity-list](https://github.com/dsojevic/profanity-list), (c) 2021 David Sojevic | MIT (full text in THIRD_PARTY_LICENSES.md) | curated form by form; some entries removed or recategorised (`docs/import-dsojevic.md`) |
| Bulk vocabulary (48,074 entries, 325 languages) | [Wiktionary](https://en.wiktionary.org), the free dictionary, by its contributors; extracted by [Kaikki.org / wiktextract](https://kaikki.org) (Tatu Ylonen, *Wiktextract: Wiktionary as Machine-Readable Structured Data*, LREC 2022), extraction of 30 October 2026 | CC BY-SA 4.0 | only the headword and its language are kept; the category, severity, certainty and collisions are slurguard's own classification; definitions are never kept in the data. The source page of an entry is `https://en.wiktionary.org/wiki/<term>`, whose history lists its authors |
| Chat vocabulary (475 entries, 13 languages) | written by us for the words players actually type (`data/sources/chat.json`); pending review by native speakers | CC BY-SA 4.0 here | replaces an imported entry of the same word and language |
| Research vocabulary (787 entries, 28 languages) | slurs and insults read on 9 and 11 December 2026 in the English Wiktionary (CC BY-SA 4.0), the English Wikipedia lists of ethnic and religious slurs (CC BY-SA 4.0), LDNOOBW (List of Dirty, Naughty, Obscene and Otherwise Bad Words, CC BY 4.0), cuss by Titus Wormer (MIT) and SexHateLex (CC BY 4.0); target and severity annotated by us (`data/sources/veille.json`), pending review by native speakers | CC BY-SA 4.0 here | only words nothing caught before; one that is also an ordinary word, a name or a place is active where its language is declared |
| Vocabulary from nine Wiktionaries (10,612 entries) | the French, German, Spanish, Italian, Dutch, Polish, Portuguese, Russian and Chinese Wiktionaries, each read in its own language through the extracts of [kaikki.org](https://kaikki.org) (wiktextract, Tatu Ylonen) on 11 December 2026 (`data/sources/native.json`): senses marked pejorative, offensive or derogatory that target a group named in their gloss, and insults the dictionary calls offensive; pending review by native speakers | CC BY-SA 4.0 | only words the vocabulary did not have; an ordinary or frequent word is active only on request, a name or a place only where its language is declared |
| Swear words from the same nine Wiktionaries (6,216 words and forms) | the French, German, Spanish, Italian, Dutch, Polish, Portuguese, Russian and Chinese Wiktionaries, read in their own language through [kaikki.org](https://kaikki.org) (wiktextract, Tatu Ylonen), 11 December 2026 (`data/sources/native-vulgar.json`): words whose every sense is marked vulgar, with their inflected forms; pending review by native speakers | CC BY-SA 4.0 | read only in a message of their language, declared or guessed; a word that stops a name or a place of the learning sources is contextual even there |
| Slurs, insults and swear words from five more Wiktionaries (5,282 words and forms) | the Czech, Greek, Turkish, Vietnamese and Malay Wiktionaries (insults), and the Czech, Turkish, Vietnamese and Korean Wiktionaries (swear words), read in their own language through [kaikki.org](https://kaikki.org) (wiktextract, Tatu Ylonen), 14 December 2026 (`data/sources/native.json`, `data/sources/native-vulgar.json`); the 10,000 commonest words of each language and forms that do not start like their word are left out; pending review by native speakers | CC BY-SA 4.0 | read only in a message of their language, declared or guessed; a word that stops a name or a place of the learning sources is contextual even there |
| Polish words and inflected forms (126 words, 19,991 forms of 1,462 words) | SGJP, Grammatical Dictionary of Polish (sgjp.pl), Copyright 2007-2026 Marcin Woliński, Zbigniew Bronk, Włodzimierz Gruszczyński, Witold Kieraś, Zygmunt Saloni, Danuta Skowrońska, Robert Wołosz, release of 16 November 2026 (`data/sources/pl-forms.json`, and the entries of `data/sources/native.json` whose source is SGJP) | 2-clause BSD | words SGJP marks vulgar, or contemptuous of a person, that the vocabulary did not have; forms of the senses SGJP marks, or else of the nouns and adjectives; a form another sense or word shares is left out |
| Inflected forms from the English Wiktionary (2,098 forms of 497 words, 12 languages) | the English Wiktionary through [kaikki.org](https://kaikki.org) (wiktextract, Tatu Ylonen), 11 December 2026 (`data/sources/wikt-forms.json`) | CC BY-SA 4.0 | forms of words that came without them (hand-written core, research, native Wiktionaries); a form that is a word of its own, or among the 10,000 most frequent of its language, is left out |
| Word frequency | the 50,000 commonest words of 44 languages in OpenSubtitles, from FrequencyWords by Hermit Dave (CC BY-SA 4.0, https://github.com/hermitdave/FrequencyWords): read by `tools/holdable.mjs` to leave frequent words out of `data/holdable.json`, and the 300 commonest of each language ship in `data/sources/guess.json` to guess the language of a message (`tools/make_guess.py`); the Hindi function words in Latin letters of that file are written by hand | CC BY-SA 4.0 | the guess lists only; no word of them is a filtered word |
| Chinese in both scripts | [Unicode Han Database (Unihan)](https://www.unicode.org/charts/unihan.html), `Unihan_Variants.txt` (`kSimplifiedVariant`, `kTraditionalVariant`), © Unicode, Inc. | Unicode License v3 (full text in THIRD_PARTY_LICENSES.md) | one character to one character, first variant only (`data/sources/zh-script.json`) |
| Review sheets (`review/`) | Wiktionary definitions, usage labels and romanizations of the listed words, quoted to help native speakers review them, same extraction and attribution as above | CC BY-SA 4.0 | definitions shortened to their last gloss, at most four senses per word; em dashes replaced by commas. Not used by the filter |
| Codes and symbols (15 entries) | written by us; the ADL, KAS and Bellingcat glossaries were read as a map, not copied | CC BY-SA 4.0 here | |
| Lookalike letters | [Unicode UTS #39](https://www.unicode.org/reports/tr39/) confusables, version 17.0.0, © Unicode, Inc. | Unicode License v3 (full text in THIRD_PARTY_LICENSES.md) | reduced to single-letter Latin prototypes; letters added (upside-down, small capitals, letter emoji) |
| Extended reserved names | [shouldbee/reserved-usernames](https://github.com/shouldbee/reserved-usernames) | MIT (full text in THIRD_PARTY_LICENSES.md) | merged with our own short list |
| Exceptions (real words that contain an entry) | found by `tools/find_false_positives.py` in [GeoNames](https://www.geonames.org) place names (CC BY 4.0), [Wikidata](https://www.wikidata.org) names (CC0) and Webster's Second International Dictionary, 1934 (public domain) | as their sources | only the words, reviewed one by one where they look like the slur |

## The benchmark

The benchmark downloads its sources and never redistributes them: HateCheck and Multilingual
HateCheck (Röttger et al. 2021, 2022; CC BY 4.0), US Census surnames via FiveThirtyEight (CC BY 4.0),
INSEE *Fichier des prénoms* 2022 (Licence Ouverte 2.0), GeoNames `cities15000` (CC BY 4.0),
sigpwned/popular-names-by-country-dataset (CC0). A few names from these sources appear as examples
in `tests/cases.json` and `bench/results/report.md`.
