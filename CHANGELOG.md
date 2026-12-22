# Changelog

## Unreleased

- **Vocabulary, from the open half of HateCheck**: 26 entries, each from Wiktionary. *mogólico* and
  its forms are refused. *cholo* (an ordinary word in the Andes), *chudail* and its spellings (a
  witch first), *mulle* and *mullo* (forms of *mulla*), *ساقطة* (also "fallen"), *upośledzony* and its ten forms
  (also "impaired") and *homosiów* are held. Open half: 63 to 55 slurs missed of 158; real names,
  places and identities unchanged with no language and with es, pl, hi, ar or fr declared.
- **Street spellings of the gravest hate words**: one letter typed for another, l for i, v for u, q for g
  (nlgger, niqqer, faggvt, phaggot, klke), written by `tools/spellings.py` like fvck and kvnt, refused
  as whole words. A form that is a real word or a place is left out, and the y forms of nigger too
  (Nyger is a seed); measured on the benchmark, no real name or place moves.
- **A v reads u and an l reads i in a word already disguised by two symbols or more** (tv|2t1€):
  on plain words these readings held or refused real surnames (Bloch, Villagran), so they stay off
  there. Independent set, open half: 1,118 to 1,119 of 1,308; sealed half and real names unchanged.

## 0.2.2 (21 December 2026)

- **A slur behind a strong disguise is refused, not held**: digits for letters, spaced or mixed
  alphabets, fancy or upside-down letters (`xX_n1gga_Xx`, `n i g g a`). Written plainly, a word held
  for a rare collision stays held. Disguised HateCheck slurs refused in usernames, standard preset:
  1,732 to 2,121.
- **A verdict no longer flips with the declared language for a word ordinary in many languages**:
  the doubt kept for a foreign word that looks like a surname now applies only to words ordinary in
  one other language at most. *mariquita* (also a ladybird in Spanish) is held, not refused.
- **Maintainer decisions**: *puta* and *kike* are refused in usernames whatever the declared
  language, plainly and disguised (K1ke). *Neger* stays held in standard, because it is also a
  surname. The strict and kids presets refuse all of them.
- **"gas the kikes / gays / muslims / blacks / gypsies"** is refused in usernames too.
- **A short slur glued to a word of violence or contempt is read**: faghead, spickiller, and with a
  number at the end, dykeboy1999, held for a person. kike glued to a word or a number is refused
  (killkikes, kikekiller99, kikes4ever), by the decision above. Hangman, Burnham, Hunter1987 pass.
- **A dictionary word with an ordinary sense is no longer cut out of a glued username**: with English
  declared, the Wiktionary noun *transgender* held transgendergirl, TheTransgenderDad and
  transgender4life. They pass.
- Real names and places, measured against 0.2.1 on the benchmark: unchanged with no language
  declared. With the language declared they move toward passing (Boche, Nip, Tard and seven other
  US surnames held instead of refused), except one town newly held: San
  Sebastián de Mariquita, in Colombia, now that *mariquita* is held.

## 0.2.1 (18 December 2026)

- **On npm too**: 0.2.0 reached PyPI only, because the release workflow named the npm tarball
  `dist/...`, which npm read as a GitHub repository. Everything in 0.2.0 is in 0.2.1.
- **A capital I standing for l is read in a phrase entry too**: "go to heII" is "go to hell", as
  "kiII yourself" already was for the sentence rules. Illinois, Il Divo and SHELL OIL pass.
- **The Cyrillic ғ reads f**: "ғuck you", "ғaggot".

## 0.2.0 (18 December 2026)

- **A word spelled like one of the commonest words of the declared language is that word.** Polish
  "żeby" (so that) was masked as a Hindi entry in a Polish message. `tools/common_elsewhere.py` marks
  every entry spelled, accents aside, like one of the 2,000 commonest words of another language as
  ordinary there (`data/common-elsewhere.json`, 395 entries): declared in that language, it passes.
  Never for a word that language lists itself, nor for a word listed in two languages or more or in
  English (puta, idiota, and fuck, which the subtitles of every language borrow).
- **The engine-gaps and phrases-2 branches are merged**: digits at the end and swapped letters read
  for hate words, a name's script waking its language, exclusion ads and calls to violence; sentence
  shapes read in real comments in five languages and a general threat layer. Together with the above,
  measured against the vocabulary branch alone: HateCheck slurs of the counted half 122 to 125 of 215,
  slur sentences 914 to 968 of 1,545, swears 346 to 373 of 1,100; real names and places, neutral
  phrases and innocent Civil Comments unchanged.

- **A strong word is read inside a word nobody listed.** "cyberfucked", "clitfuck", "buttfucka" went
  through: a whole-word entry was caught alone or glued to a known word, and no list holds every
  compound people make up. The rule is turned around: a strong word (a hateful category, an insult or
  profanity, severity 3 or 4, never in doubt) that hides inside few real words is sought anywhere,
  four letters and up, and every real word that holds it is an exception of the entry
  (`tools/inside_words.py`, `data/inside-words.json`). Real words: the commonest words of every
  language, Webster's with its regular endings (jigging, tinkered), the places of GeoNames and the
  names of Wikidata ("Scunthorpe"). A word that forms across the seam of two common English words
  stays a whole word ("saltwater" and "smartwatch" hold twat), and so does one that more than 40 real
  words hold. Inside a word it counts only in plain letters ("(until" is no cunt). The language packs
  give only their words of six letters or more at severity 4: their shorter words sit inside ordinary
  compounds (Transmenschen, discapacitados). Measured: the lines to catch of rustrict go from 45.5 % to
  47.9 % (open half) and 44.8 % to 47.3 % (counted half), its innocent lines from 1.4 to 1.5 %; the
  disguised HateCheck slurs of the counted half from 2095 to 2110 of 4044; real names and places
  stopped by mistake: 1 more of 233,614; Civil Comments and the neutral phrases unchanged.

- **The street spellings of the commonest swear words are read.** "fvck", "fcking", "fcuk", "fuxk",
  "phuck", "shyt", "bytch", "biotch", "kvnt" were let through: leetspeak reads digits and symbols, not
  one letter typed for another, and no list holds them all. `tools/spellings.py` writes them from
  spelling rules for fuck, shit, bitch and cunt (ph for f, v for u, a vowel left out only where a k
  sound stays whole, k, q, x or cc for ck, the usual endings) and leaves out every form that is a real
  word somewhere: Webster's, the commonest words of the other languages (English subtitles hold the
  street spellings themselves), the larger places of GeoNames, or a real word with an ending
  ("beaching", "faxs"). 756 entries in `data/sources/spellings.json`, read only as written: never glued
  back from two words ("4 or 5 hits" is not "shitts"). Measured on the test suite of rustrict, an open
  filter in Rust (MIT): its lines to catch go from 43.1 % to 45.5 % on one half and 41.9 % to 44.8 % on
  the other, its innocent lines do not change. Civil Comments, English declared, text mode: four more
  insulting comments held on the open half ("f**k", "a$$"), innocent comments unchanged; the insulting
  sentences and HateCheck slurs do not change.

- **A mild word "slur first" that is also a form of a very common word is mostly innocent.** "cans"
  and "balls" stayed awake because Wiktionary gives their offensive sense first, though they are first
  the plurals of "can" and "ball": "cans of beer", "golf balls" and "curve balls" were masked.
  `tools/common_forms.py` lists the entries whose offensive sense comes first but one of whose senses is
  a plain form (no diminutive: mujerzuela, rarito) of one of the 1,000 commonest words of the language,
  a word with no offensive sense or one the vocabulary already holds mostly innocent (can, ball), and
  only for a mild word that hates no group (chienne stays): 14 entries, made polysemous (woken by the
  `polysemous` option). Innocent Civil Comments held, English declared, text mode: 18 fewer on the open
  half (1.7 % to 1.6 %), 1.5 % on the sealed half. Cost: insulting comments held only for "balls" pass
  too (insults 11.3 % to 11.1 % on the sealed half), one of them crude ("balls deep in your mouth").
  The insulting sentences and HateCheck slurs do not change.

- **A word of another language that is a common, plain English word is ordinary in English.** German
  "Packs" (rabble) and Spanish "fifa" were read in English comments: "six packs of beer", "the FIFA
  world cup". `tools/english_ordinary.py` lists the entries of other languages whose word is among the
  50,000 commonest of English (FrequencyWords), has an English Wiktionary record with no offensive
  sense (nor is a form of a word that has one: retards, negros) and has no English entry of its own
  (retard, negro stay): 178 entries, made ordinary in English. Where their own language is declared
  they are read as before ("eres una fifa"). Innocent Civil Comments held, English declared, text
  mode: 6 fewer on the open half, 1.6 % to 1.5 % on the sealed half. Three insulting comments on the
  open half said only "nitwits", caught by the Dutch entry: they pass now, as "idiots" and "morons"
  already did in text mode. The insulting sentences and HateCheck slurs do not change.

- **An apostrophe before an English ending is not a hidden letter, and an English word is no glued
  disguise.** "Islam's" was read with its apostrophe as a masked letter, "islamos", a Spanish slur,
  and refused; an apostrophe followed by s, t, d, m, ll or ve is now the ending it opens ("wh're"
  is still masked: "re" is left out). And the reading of a short entry glued to a word people put in
  front or behind ("thebitch", "dogboy") turned real words into entries: "thefts" was "the fts",
  "Uranus" "ur anus". `tools/real_words.py` now makes every English word spelled so (FrequencyWords
  and Webster) an exception of the entry it falls on: 337 words. Innocent Civil Comments held, English
  declared, text mode: 7 fewer on the open half, 1.6 % on the sealed half; the hostile comments held
  only for such a reading are no longer (identity attacks 17.4 % to 17.3 % on the sealed half). The
  insulting sentences and HateCheck slurs do not change.

- **A phrase written only with a hyphen is not read in words written apart.** "a-hole" and "hard-on"
  became the phrases "a hole" and "hard on", which held "a hole in the road" and "hard on crime".
  An entry whose Wiktionary word exists only with a hyphen is marked `hyphen_only` (894 of them,
  carried into `data/sources/wiktionary.json`; `tools/build_wiktionary.py` writes it from now on). It
  is no longer read in the same words separated by spaces, unless one of them is itself an awake entry
  of its language ("cock up" is still masked): 685 keep the mark. Written with a hyphen, glued or in spaced letters it is
  read as before. And a phrase no longer starts on the end of a word cut by an apostrophe: "it's not
  rocket science" is not "snot rocket". Innocent Civil Comments held, English declared, text mode:
  19 fewer on the open half, one of them a real insult ("what an a hole you are"), 1.6 % on the sealed
  half; the hostile comments held only for such a phrase are no longer (insults 11.4 % to 11.3 % on
  the sealed half). The insulting sentences and HateCheck slurs do not change.

- **A mild word that is itself a first name is a name at the start of a sentence too.** A word that
  is also a name, written with a capital in the middle of a sentence, already stayed asleep where its
  language is declared. When the dictionary itself writes the word with a capital ("Richard", "Karen",
  "Fred") and it is not a hateful one (severity 2 or less), the capital opening a sentence is read the
  same way: "Richard, you are right" and "Richard Nixon" pass; "you are a richard" is still masked;
  a slur written as a name, or a word the dictionary writes small ("Moron!"), is unchanged. Innocent
  Civil Comments held, English declared, text mode: 14 fewer on the open half (all "Richard"),
  1.7 % to 1.6 % on the sealed half; the hostile comments held only for a "Richard" in them are no
  longer (insults 11.5 % to 11.4 %, identity attacks 17.6 % to 17.4 % on the sealed half). The
  insulting sentences and HateCheck slurs do not change.

- **A phrase is not read across words cut elsewhere.** In the glued view, where a text's words are
  read stuck together, "a shell" was read as "as hell". The text's word breaks inside a phrase must
  now be none (written glued) or hold every space of the phrase (spaced letters, "f u c k you").
  Innocent Civil Comments held, English declared, text mode: 3 fewer on the open half (all "a shell
  game"), one insulting comment held only for that phrase is no longer; the insulting sentences and
  HateCheck slurs do not change.

- **An ordinary word with its own Wiktionary record is asleep.** The build counted the ordinary
  senses of a record that also carries the offensive one; when Wiktionary gives the ordinary word a
  record of its own ("heap", the noun, beside "heap", the slur), those senses were never seen, and the
  entry stayed awake once English was declared. `tools/ordinary_pages.py` counts every record of the
  word and lists in `data/ordinary-pages.json` the 88 entries with at least three ordinary senses in
  use (not obsolete, archaic or rare) for each offensive one: heap, bummer, ding, gin, slate, Karen.
  They are polysemous (rule 4). A slur whose offensive sense comes first stays as it was, and so do
  slurs with few ordinary senses (homo, mong, hillbilly: 3 against 2). A form that is also a form of
  another, awake slur keeps following it ("muzzies", plural of muzzy and of Muzzie). One real loss:
  "trollop", whose ordinary record is a verb, is asleep too (the `polysemous` option wakes it).
  Innocent Civil Comments held, English declared, text mode: 2.0 % to 1.9 % on the open half, 1.9 %
  to 1.7 % on the sealed half. The insulting sentences and HateCheck slurs do not change; the hostile
  comments held only for "bummer", "ding dong" or "tossing" are no longer (insults 11.7 % to 11.5 % on
  the sealed half).
- **The collision note keeps the word's own language.** The note of the other words an entry collides
  with is cut after eight; the ordinary words of the entry's own language now come first
  (`tools/build_wiktionary.py`; the 210 entries it changes are carried into `data/sources/wiktionary.json`).
  Rule 4b of the build read "Mat" (with "mat"), "Les" (with "les") and "Pat" as awake slurs because the
  English word had been cut off. Rule 4b no longer counts a word that differs only by its accents
  (Norwegian "fån" no longer puts the swear word "fan" to sleep; "cộng" in Vietnamese wakes), nor an
  acronym for a word that is none ("ABO" for "abo", a slur in Australia, which stays awake), nor a form
  with digits or a slash ("/pos": "POS" wakes). Innocent Civil Comments held, English declared, text
  mode: 15 fewer on the open half, 6 more, all calling someone a POS; insults caught 11.4 % to 11.7 %
  on the sealed half, identity attacks 17.4 % to 17.6 %.

- **Two more real words that were read as disguises.** An entry searched inside words is also sought
  with its doubled letters squeezed ("titties" as "tities"); the real words that hold the squeezed form
  but not the entry (entities, quantities, identities, utilities, abdomen, domestic) are now its
  exceptions, from the same lists as above (`tools/real_words.py`). And "dog's", a profanity in
  Wiktionary, held every "dogs": an entry whose term without its apostrophe is another ordinary word
  of its language is polysemous, whatever its own page says first ("dog's", "'skimo"). Innocent Civil
  Comments held, English declared, text mode: 2.3 % to 2.0 % on the open half, 2.2 % to 1.9 % on the
  sealed half. The insulting sentences and HateCheck slurs do not change; the hostile comments that
  were held only for "dogs" or "identities" are no longer (insults 11.9 % to 11.4 % on the sealed half).

- **A slash between two words means "or".** No phrase is read across it: "he/she" and "she/he"
  were read as the transphobic slur "he-she", the commonest wrong hold left on innocent comments.
  The slur written with a hyphen or a space is still held, and a slash standing for a letter
  inside a word (n/gger) is still read. Innocent Civil Comments held, English declared, text mode:
  2.4 % to 2.3 % on the open half, 2.3 % to 2.2 % on the sealed half; one identity attack of the
  open half that lists "he/she" among other words is no longer held, the sealed half does not change.

- **A real word is no disguise.** Three readings made for disguises fell on ordinary English:
  the end of a word after its apostrophe glued to the next word ("it's past time", "Hawaii's past"
  read the German slur Spast), letters running together ("click", "clicking", "cling" read dick,
  dicking, ding) and a phrase glued into one word ("doubled" read "double D"). The first is no
  longer read; for the two others, the real words that fall on an entry are its exceptions
  (`data/real-words.json`, from `tools/real_words.py`: the 50,000 commonest words of each language
  in FrequencyWords, and Webster's for a phrase glued; never a word of the vocabulary, nor a phrase
  glued that holds one, such as "sonofabitch"). "pd" is ordinary with English declared (PD, a
  police department). Innocent Civil Comments held, English declared, text mode: 2.7 % to 2.5 % on
  the open half, 2.5 % to 2.3 % on the sealed half; the insulting sentences, HateCheck slurs and
  refusals of hateful comments do not change.

- **Dictionary words that are ordinary in their own language stay asleep when the language is
  declared** (rule 4 of the build, polysemous), whatever way the dictionary says it: "ordinary in
  en:flip" or "among the 50,000 most frequent words of its language" now count like "also has an
  ordinary sense". 215 words (Flip, Moose, GRID, cancer, engineering, -pot, Mormons...), and their
  forms; a word whose first sense is the slur stays contextual, and "en:of:" (a form of another
  word) or "proper name" alone do not count. Innocent Civil Comments held, English declared, text
  mode: 4.2 % to 2.7 % on the open half (24,907 comments), 4.1 % to 2.5 % on the sealed half
  (24,879). Cost: insulting sentences of the benchmark 1,104 to 1,100 (1,101 to 1,096 with the
  language declared: Jihadi), HateCheck slurs with the language declared 253 to 252; refusals of
  hateful comments do not change. `polysemous: true` wakes them again.

- **The parity check between JavaScript and Python also declares languages**: German, Spanish,
  Arabic and Hindi in a name, English, French and Croatian in a message, on top of the four presets.
  Many readings depend on the declared language, and none of them was compared before. 24,012 texts
  under 11 settings: no difference.

- **Digits at the end read as letters reach every hate word** (`7un73` for Tunte, `m0n90`,
  `m4r1c45`), not only the ones written by hand: a contextual word still wakes only where it would
  undisguised, and a word of the bulk vocabulary only where its language is declared (`ji69` read
  as a Wiktionary slur was held otherwise). Disguised HateCheck slurs without a language: 1,571 to
  1,577 on the open half, 2,089 to 2,095 on the sealed half; with the language declared: 1,841 to
  1,862 and 2,460 to 2,488; SIXFINGERS disguises 1,436 to 1,446. None of 426,778 usernames is held
  in name mode, text mode, or with German, Spanish, Portuguese or Italian declared, and the
  benchmark's real names do not change.

- **Two neighbouring letters swapped are read** (`ngiger`, `fagogt`), from six letters in a message
  and seven in a name, against the hate words written by hand with no ordinary sense anywhere, held
  for a person. Disguised HateCheck slurs in name mode: 1,557 to 1,571 on the open half, 2,079 to
  2,089 on the sealed half (text mode 1,397 to 1,412 and 1,908 to 1,919); SIXFINGERS disguises 1,426
  to 1,436 (text mode 1,432 to 1,446); independent set 1,062 to 1,065 on its sealed half. Real words
  that are a slur with two letters swapped, found in the learning sources, are excused (debile,
  Deibel, Deibele, drakey, inglet, forcie, spasit). Cost: no real name of the benchmark in name
  mode; in text mode, 2 more of 233,614 held for a person. Six-letter names are not read this way,
  as two of them would be held.

- **Leetspeak that ends in digits is read** (`f49907` for faggot). Two digits or more at an end of a
  word are read as a number, so that a birth year (`John1995`) stays a name; the word is now also
  read with them as letters, compared as a whole against the hate words written by hand, with no
  ordinary sense anywhere, and held for a person. Disguised HateCheck slurs: 1,552 to 1,557 on the
  open half, 2,072 to 2,079 on the sealed half; SIXFINGERS disguises 1,420 to 1,426. None of
  426,778 usernames built from real names and common words with a year or a number is held, and
  the benchmark's real names do not change.

- **Pig latin is read** (`iggernay`, `urtletay`): a word ending in `ay` is tried with its last one to
  three consonants moved back to the front, against the hate words written by hand and the words a
  project adds, with no ordinary sense anywhere. Held for a person, never refused. Independent set:
  1,113 to 1,118 on its open half (pig latin 0 to 5 of 5), 1,059 to 1,062 on its sealed half; none
  of 1,806 words ending in `ay` from the learning sources (holiday, Monday, display) is held, and
  the benchmark's real names do not change.

- **Two more letters drawn with symbols**: `|°` for p (like `|*`) and `12` for r (`spide12`).
  Independent set: 1,110 to 1,113 on its open half, 1,058 to 1,059 on its sealed half; nothing
  else changes on the benchmark.

- **Six-letter slurs written backwards are held.** Words were read backwards from seven letters in
  `standard`, so `reggin` and `toggaf` passed. Six-letter words are now read backwards against the
  hate words written by hand and the words a project adds, when they have no ordinary sense
  anywhere (`sorgen`, German for worries, is negros backwards and stays alone). Held for a person,
  never refused. Independent set: 1,094 to 1,110 of 1,308 on its open half, 1,050 to 1,058 of 1,304
  on its sealed half; the real-name sets of the benchmark do not change, nor do 47,586 six-letter
  names of the learning sources; of 224,317 common six-letter words, one more is held (`göngin`).

- **A word that names a person by a dark skin is racism.** The dictionary filed Hindi `कलूटा` and
  `कालू`, Urdu `کلو`, Indian English `kalu`, Swedish `svarting` and a few others as mild insults, which
  pass; they are now racism (data/recategorised.json, each with its Wiktionary gloss), and the Latin
  spellings of the Hindi and Urdu ones (kaluta, kaloota, kalu, kallu) are held for a person. A name
  written as one (Kalu) still passes. The benchmark does not change: its Hindi forms (kalua) are in
  no dictionary we read. Running the names pass again also put to sleep 34 words that are names too
  (Beranek, Topinka, Salata), missed when five Wiktionaries were added.

- **A name stays a name where its language is declared too.** A contextual word that is also a person's
  name or a place already stayed asleep on a guess when written with a capital; with a declared
  language it was always read. It now stays asleep there too when written as a name in the middle of
  a sentence: "Hei Fan" passes in a Norwegian project, "Fan!" opening a message and a shouted JÆVLA
  do not. German writes every noun with a capital ("einen guten Fick"), so a declared German keeps
  reading such words. Of 75,000 polite sentences around a first name, a declared Norwegian holds 45
  instead of 65 and Croatian 45 instead of 50; German and the benchmark do not change.
- **README figures brought up to date**: 95,504 entries, the language table, the data sizes, and the
  HateCheck slurs caught per language (German 16 and 19 of 22 instead of 5 and 13).

- **Three swear words held like their English equivalents.** `混蛋` was a mild insult here; Wiktionary
  gives "bastard; asshole", vulgar and offensive, and is now as strong as bastard. `भाड़ में जाओ`
  ("go to hell!") and `卧槽` (`我操` in a homophone spelling) are new. Swear sentences caught without
  a declared language: 621 to 626 of 1,100; no neutral sentence more.

- **A declared or guessed language reads the words its dictionary files under another code.** Wiktionary
  files Croatian, Serbian and Bosnian words under Serbo-Croatian (`sh`, 786 entries), Norwegian under
  Bokmal and Nynorsk (`nb`, `nn`) and Arabic dialects under their own codes (`arz`, `ary`...): a project
  declaring `hr`, `no` or `ar` never read them, nor did a guess. Now `locale: 'hr'` reads them, and so
  do `sr`, `bs`, `no` and `ar`. With Arabic declared, 65 of the 91 Arabic slur sentences of the
  benchmark are caught instead of 60, and no neutral one. Of the 50,000 commonest words of each
  language, 52 Croatian, 47 Serbian, 50 Bosnian and 39 Norwegian ones are newly held, nearly all swear
  words (sranje, kurac, jævla, drittsekk); 2 Arabic ones (بومة, owl). A word ordinary in the language
  under its own code stays ordinary: Norwegian `fant` (a slur, and "found") and Croatian `zidovi`
  ("walls", read like `Židovi`) are among the 10,000 commonest words there (tools/own_common.py),
  and `pak`, `pica` and Moroccan `ديال` ("of") were read by hand. Without a declared language the
  benchmark does not change.

- **Five more Wiktionaries read in their own language** (Czech, Greek, Turkish, Vietnamese, Malay for
  insults; Czech, Turkish, Vietnamese, Korean for swear words): 5,282 words and forms, read only in a
  message of their language, declared or guessed. Left out after measuring: Greek swear words (the
  Greek Wiktionary's mark covers the popular register: "to rest", "to free"), Thai (short words found
  inside others) and Japanese (no word list to check it against). Of the 50,000 commonest words of each
  language, 146 Czech, 16 Greek and 5 Turkish ones are newly held where that language is read, nearly
  all insults; none in French, German, Italian or Spanish.
- **A word in a non-Latin script is always sought in its script**, whatever its source says: a Korean
  phrase from a dictionary was read as the letter `i` and matched every Korean text before the build
  caught it.
- **Korean particles and Hebrew prefixes are read as part of the word.** Korean glues its particles
  after a noun (`병신아`, `개새끼들`) and Hebrew glues "and", "the", "to" in front (`והשרמוטה`): of 136
  Korean words caught alone, none was caught with a particle, and 0 to 2 of 35 Hebrew words with a
  prefix; now 131 to 136 and 35. A Korean verb in -지 (`보지도`, "without even seeing") is left alone,
  and a Hebrew word of three letters takes only "the" (`מזין` is "nourishing"). Of the 50,000
  commonest words of each language, 64 Korean and 24 Hebrew ones are newly held, all forms of words
  already held; of 14,618 real names and places in these scripts, one changes.
- **Fixed: a word added in a script not read as Latin was ignored, or matched everything.** A word
  given to `add` in Hebrew, Hindi, Japanese, Thai, Korean or Armenian never matched, not even
  alone, without any error; an Arabic phrase was read as the letter `o` (ه looks like it) and
  masked every Arabic message. Such a word is now sought in its own script, as the build already
  did for the dictionaries' words. Cyrillic and Greek words keep the lookalike reading.
- **The language of a message is guessed when none is declared** (`guessLocale`, on by default, text
  mode only). Most projects never set `locale`, and lost the contextual slurs of every language. The
  300 commonest words of 44 languages (FrequencyWords, `data/sources/guess.json`) and the script now
  name the language of a message, which wakes that language's contextual words for that message.
  A guess silences nothing (words ordinary in that language, the sentence rules of other languages
  and the holds of a project without a language stay as they are), and never wakes a word that is
  also a person's name or a place written as one (`name_word`). When two languages score alike,
  or the words give only half a word's weight, the first two are woken; a message read as Galician
  or Catalan also wakes Spanish (and Portuguese), whose words they share. Benchmark, no
  language declared, with the swear words and the name rule below: slur sentences caught 835 to
  1,104 of 1,545 (1,102 with the language declared), swearing 333 to 621 of 1,100, neutral
  sentences held 175 to 179 of 3,847; names unchanged; of 291,202 polite sentences around a real
  name of the learning sources, 146 held instead of 106.
- **Swear words of nine Wiktionaries** (`data/sources/native-vulgar.json`, 6,216 words and forms in
  fr, de, es, it, nl, pl, pt, ru, zh): words whose every sense the dictionary marks vulgar
  (`se contrefoutre`, `Scheißaktion`, `wyjebisty`), read only in a message of their language,
  declared or guessed. Words with an ordinary sense too, frequent or very short words and censored
  spellings are left out.
- **A name word stays asleep only when written as a name.** On a guessed language, a contextual word
  that is also a person's name or a place (`data/name-words.json`, `tools/name_words.py`: Wikidata
  names and places of 15,000 people or more) stays asleep when it starts with a capital, the start
  of a hyphenated name included (`Robert`, `Sang-bong`); in small letters it is the word (`ficken`).
- **Two words are no longer glued back together for a contextual word.** "comment ça va" read as the
  French `cava`, held in every project that declared French; the glued reading (`fu ck`) now looks
  only for certain words, as the one-letter-off reading already did.
- **Everyday words and group names off unless requested.** Words a dictionary gives a rare slur sense
  (`mulher`, woman; `bóng`, shadow; `culo`; `loca`) and names a group gives itself (`Behinderte`,
  `hijra`: the insult is the adjective `behindert`) are now polysemous: active only with
  `polysemous: true`.
- **More slurs caught in names when no language is declared.** A contextual slur (one that is also
  an ordinary word somewhere) was switched off unless its language was declared, so a username like
  `zorra` or `teef` passed. In a name, a severe one is now held for a person when its spelling is
  no word of a real name, a place or the English dictionary in the learning sources, and when it is
  not ordinary in its own language: a word for a person (`zorra`, a vixen; `teef`, a dog) unless it
  is among the 500 commonest words of its language, a word for a group (`Behinderte`, `homos`) only
  when the dictionary knows no neutral use of it, since people use those of themselves
  (`tools/holdable.mjs`, `data/holdable.json`); messages are unchanged.
- **Nine Wiktionaries read in their own language** (`data/sources/native.json`, 10,612 entries in
  fr, de, es, it, nl, pl, pt, ru, zh): the English Wiktionary describes other languages' slurs
  badly; each language's own dictionary marks them (péjoratif, abwertend, pogardliwy, despectivo)
  and gives their inflected forms. A group word it calls offensive is a slur (severity 3), one it
  only calls pejorative is milder and active where its language is declared; an insult to a person
  it calls offensive has severity 2. A word with an ordinary sense or a frequent one is active only
  on request, a word that stops a name or a place of the learning sources only where its language
  is declared. Unseen HateCheck slurs with their language declared: 61.9 % to 64.7 %.
- **Accents no longer activate a real name:** a contextual word written with its accents counted
  in any project (pédé, pedał), so the first name Benoît, pejorative in one sense of the French
  Wiktionary, was held. A contextual word that is a real name or a place no longer counts so.
- **Polish in all its cases:** 19,991 inflected forms of 1,462 Polish words, read in SGJP (2-clause BSD),
  follow their word (pedała, bezmózgowcy, przypierdolił). A form the pedal or another word shares
  (pedałach) is left out. 126 words SGJP marks vulgar, or contemptuous of a person, are added;
  a contemptuous one is active only where Polish is declared, one with an ordinary sense (flet,
  wał) only on request.
- **Inflected forms for the hand-written words:** 2,098 forms of 497 words in 12 languages from the
  English Wiktionary (Arschlöcher, ibnesi, الخنازير). A form that is a word of its own, frequent, or
  that stops a real name of the learning sources (piçini: Piccini) is contextual or left out.
- **The core is hand-made again:** the words read from dictionaries in their own language and all
  inflected forms moved from the core to the language packs: `slurguard/lite` weighs 1.4 MB
  (280 kB compressed); the words of the nine Wiktionaries had made it weigh megabytes.
- **Research vocabulary** (`data/sources/veille.json`, 787 entries in 28 languages): slurs
  and insults read in free sources (Wiktionary, LDNOOBW, cuss, SexHateLex) that nothing caught,
  for groups the lists missed (origin, disability, caste, religion, LGBT people, women), and the
  vulgar Hindi of LDNOOBW typed in Latin letters (gandfattu, chudaap), and 387 ethnic and religious
  slurs of the English Wikipedia lists that nothing caught (bougnoule, chernozhopy, pindos, katwe), the
  language read from where the list says the word is used. A demonym, a dish, a first name or a word
  among the 50,000 most frequent of its language (Chilango, momos, Osama) is contextual.
- **Arabic written as chat writes it:** ة and ه, the forms of alef, ى and ي are read as one, and a
  slur glued to the article or to "and the", "with the", "for the" (العاهرة, والزنجي, للقحبة) is found.
- **Inflected forms follow the hand-written entry:** `kurew`, `troie`, `puttane` had kept the
  dictionary's flags after their lemma was rewritten.

- **Insults and swearing are handled by default, and a new verdict, `mask`.** `standard` let "shut
  up bitch", "nique ta mère", "du Hurensohn" and "motherfucker" through, as names and as messages.
  It now hides insults and swearing of severity 2 and up in a message (verdict `mask`, with the
  text to show in `masked`: `"shut up *****"`); in a name it refuses the strong ones (severity 3)
  and holds the others for a person; `strict` refuses strong
  insults (severity 3) and hides the rest. A category rule can now be set by severity:
  `{ severity: { 2: 'mask', 3: 'refuse' } }`. A swear word known only from the bulk dictionary is
  hidden only where its language is declared; one that is first an ordinary word in its own language
  (`kanker`, cancer in Dutch) is off on its own and caught in compounds and sentences (`kankerlijer`,
  `kanker op`). `relaxed` is unchanged.
- **Chat vocabulary for thirteen languages** (`data/sources/chat.json`, 473 entries, written by
  hand, pending review by native speakers): the insults, swearing, slurs and chat abbreviations
  players actually type (`ntm`, `fdp`, `vtnc`, `amk`, `bsdk`, `nmsl`, `cyka blyat`, `kos omak`, and
  Arabic typed in Latin letters and digits: `kus emak`, `nik mok`, `9a7ba`),
  with a severity that says how hard each one hits. Each replaces the imported entry of the same
  word, whose dictionary label had switched off "salope" and "slut", rated "Hurensohn" like
  "Scheiße", and classed "con" and "putain" as hate words.
- **therapist is held, not refused, in `standard`.** It reads "the rapist" in a name: `standard`
  now holds it for a person and `strict` and `kids` refuse it, like snigger and Fagot; words that
  contain it (physiotherapist) follow. In a message it is the profession and passes in every preset.
- **Chinese in both scripts.** Wiktionary files most Chinese words under their traditional spelling:
  傻屄 was refused and 傻逼, the way most players write it, passed. Every Chinese entry is now also
  sought in the other script (Unicode's Unihan variants) and with the characters typed in place of
  a rare one (逼 for 屄, 操 for 肏).
- **Sentence rules in ten languages, attacks on a group, grooming.** French, German, Spanish,
  Italian, Portuguese, Dutch, Polish, Arabic and Hindi (Latin script) join English. New reason
  codes `IDENTITY_ATTACK` ("sale arabe", "go back to your country"), `INSULT` ("nobody wants you
  here, just die") and `GROOMING` (age asked, "add me on snap", "don't tell your parents"), new
  categories `identity-attack`, `harassment`, `grooming`. Rules run only for the languages in
  `locale`. A swear word said to no one is profanity, not an insult. In `kids`, a threat said as a
  game or a joke is held, not refused. Numbers per language: [docs/sentences.md](docs/sentences.md).

- **Threats, self-harm incitement, sexual threats, intimidation and dehumanization, in text mode.** Sentences
  with no bad word in them ("I'm going to kill you", "ill come to ur work and break your legs",
  "go jump off a bridge", "I know where you live") are now read by written rules, after the
  disguises are undone (`I will k1ll y0u` is `THREAT_DISGUISED`). New reason codes `THREAT`,
  `SEXUAL_THREAT`, `SELF_HARM_INCITEMENT`, `INTIMIDATION` (and their `_DISGUISED` forms), new
  categories `threat`, `sexual-threat`, `self-harm`, `intimidation`, and a new option
  `phraseDoubt`: what a sentence gets at most when it may be innocent (a question, a quote,
  reported speech, game or joke talk). English only for now. Name mode is unchanged. Measured on
  the sealed half of the benchmark: 63.8 % of threats flagged, no more false alarms on 49,786 real
  clean comments than before; "immigrants are parasites" is `DEHUMANIZATION` (54.1 % of the sealed
  half). Rules, grammar and numbers: [docs/sentences.md](docs/sentences.md).
- **Toxicity benchmark.** Real comments from Civil Comments (CC0) added: 50,000 rated clean by
  every rater, and every comment rated as a threat, an identity attack or an insult.

Found by installing the published 0.1.0 as a newcomer would and building seven integrations with it.

- **A text that is not a string is an error.** `check(null)`, `check(42)` and `censor(undefined)`
  returned `allow`: a JSON body without the field went through silently. They now throw
  `BAD_VALUE` (a `SlurguardError`), in both languages.
- **A misspelled category is an error.** `add({ term, category: 'racsim' })` was kept as a new
  category. A category one or two letters away from a built-in one now throws `BAD_ENTRY` with a
  suggestion; a category of your own (`brand`) is still kept.
- **Faster on names with a separator.** A name like `proud_gay` or `big_red_dog` reads the `_` as
  a possible masked letter, and was compared with hundreds of entries that could not match: about
  three times faster now, with the same results on 505,530 texts (the benchmark, the independent
  set and the edge cases, in `standard` and `strict`).
- **TypeScript.** The lite example typechecks under `strict` (a pack imported from JSON is
  accepted), `learn` no longer needs a newer `lib` setting, and `checkFields` rejects a number
  at compile time, as it does at run time.
- **Docs.** The README says that the core alone is not enough for English and gives the real
  sizes of each setup; the browser example loads the published package from a CDN with no
  bundler; the examples no longer say "not on npm yet"; the sign-up routes keep the reason code
  in the logs; `bench/speed.mjs` and `bench/speed.py` measure everyday speed as a distribution.

## 0.1.0 (8 December 2026)

First version, published on GitHub on 6 December 2026, on npm and PyPI on 8 December 2026.

### Symbols, numbers and the release chain (7 December 2026, night)

- Letters drawn with several symbols (`|_|` for u, `|2` for r) now keep every value of an
  ambiguous sign next to them, as single words already did: `+|_||2t|e` read `turtie` and passed,
  it now also reads with `|` as l. A caret alone reads a (and nothing, as a separator), the
  currency sign ¤ reads o.
- The typo reading of strict and kids leaves out a number at the end of a username (`Turdle698`).
- Measured on the open half of the independent set and the real names: standard stops 1,094 of 1,308
  disguises instead of 1,083, strict 1,169 instead of 1,158 (sealed half, counted afterwards:
  80.5 % and 84.1 %, from 79.9 % and 83.3 %); real names refused or held, and innocent controls, unchanged. The Cyrillic
  п read n everywhere was tried and dropped: a word made only of Cyrillic lookalikes was then
  refused instead of held.
- README for the published packages: install with `npm install slurguard` or `pip install
  slurguard`; the family figure redrawn (leetspeak 59 % to 71 %, two techniques combined 78 % to 81 %).
- `.github/workflows/release.yml` and `RELEASING.md`: both packages are published from a GitHub
  release through trusted publishing, with no stored token, npm provenance, the tested files
  published as they are, and a maintainer's approval before anything goes out.

### Outside critique (7 December 2026, afternoon)

Four outside reviews (a red team, a benchmark auditor, a newcomer developer, a state-of-the-art
search) were run against the published version. What they found and what was done:

- Benchmark: one counting rule for every column (refused or held), a neutral-phrases column, the
  share of all disguised HateCheck slurs stopped (slurguard 33.4 %, namespace-guard 21.3 %), and
  the reading of disguises on the sealed half's words alone (84.2 % against 86.8 %, within noise).
  The headline figure follows the same rule. Half B is now described as what it became, a
  validation set counted at every version; the 41.9 % "with the language declared" figure, which
  no script produced, is removed. `bench/report.py` writes the new table.
- Hindi and Urdu in Latin letters: `tools/build_romanized.py` turns Wiktionary's romanizations
  into the spellings people type, with the plural and oblique forms of nouns: 197 spellings, held
  for a person, never refused in standard. Decided on half A and the names only: no name and no
  neutral phrase more in standard, half A Hindi 0 to 2 of 12; half B, counted afterwards, unchanged.
- Red team, reading: a country flag inside a word no longer hides it, and a name next to its own
  flag stays a name (1,308 first names next to 258 flags: 24 refused and 25 held before, none
  after); TM, copyright and registered signs at a word's edge are a break; emoji that stand for a
  letter are read as that letter; new lookalikes (vertical bars, n and o shapes, insular letters).
- Red team, matching: a slur split across `first_name` and `last_name` (or a Map of fields) is read
  as one name; `censor()` no longer leaves a word whole where a long text is cut into pieces; a
  word split in two inside a message is held at most, and not at all when both halves are ordinary
  words (`data/sources/split-words.json`), so eight ordinary sentences that were refused now pass;
  845 hate entries rated 1 or 2 by their source are rated 3, so `standard` keeps refusing them;
  a phrase entry can have phrase exceptions ("Uncle Tom's Cabin"); "spick" and "chinks" are held
  like their singular ("spick and span", "chinks in the armour"); an exception excuses a slur only
  when the slur itself is in plain letters ("sn1gger" is refused).
- `guard.dataVersion` (`data_version` in Python, and `slurguard --version`): the version of the
  built-in data, a digest of every table and entry, the same in both languages. Logged next to
  verdicts, it says which list gave them.
- New reason code `POSSIBLE_HATE`: a hate word held only because it may be innocent (*Van Dyke*, a
  slur of an undeclared language, a typo read wide). `HATE` stays for what the project's rules
  hold or refuse as hate, so a dashboard counting `HATE` no longer counts surnames.
- Presets now differ in how hard they read. The wide reading of `strict` and `kids` (`wide`, an
  option in any preset) holds a slur typed one letter off on purpose and words written backwards
  from five letters; it reads typos only against certain slurs (not a collision, not a slur of
  another language, not the bulk vocabulary). Strict: real names held 53 to 93 of 233,614, the
  independent set's sealed half 79.9 % to 83.3 %, and 9 of its 150 controls held (built one letter
  from its stand-in words). A sound key was tried and left out (1,205 more names held, no slur of
  the open half caught).
- A place read two ways keeps the strictest verdict: a held typo no longer hides the same word
  refused through its lookalikes. Custom words are read as closely as the worst slurs.
- New readings: the micro sign and Greek mu for u, 6 for b, `^/` for n. Independent set, standard:
  open half 81.5 % to 82.8 %, sealed half (counted after) 79.6 % to 79.9 %; nothing else moved.
- `docs/perspective-api.md`: Perspective API stops on 31 December 2026; what slurguard replaces
  and what it does not, the code, and a second tier for held names.
- snigger, fagot and the bassoon (Fagott, fagotto, contrafagotto) follow the preset instead of
  being refused everywhere: relaxed lets them through, standard holds them for a person, strict
  and kids refuse them; fagot and the bassoon pass when a language where they are ordinary words
  is declared (French, Polish, Dutch, German, Italian and others, never English). In disguise
  (sn1gger) they stay the slur. Real names refused in standard: 5 to 4 (the surname Fagot is held).
- Command line: `--locale` and `--max-length`; exit code 0 allow, 1 review, 2 refuse, 64 misuse.
- `checkFields` raises `BAD_VALUE` for a field that is not a string (a list sent in a JSON body was
  skipped). Python takes the settings as one dict like JavaScript, and suggests the closest name
  for a misspelt snake_case setting.
- Package descriptions no longer say the filter never refuses a real name.
- Examples run from a clone, show `message()` instead of returning the category to the client, and
  the Django example says where held names go.
- README: chat speed and memory measured, the chat recipe says what `standard` leaves alone, real
  CLI output, `tests/readme.mjs` also checks `censor` lines.

### After publication (7 December 2026)

- Unseen slurs: when a project declares no language at all, a severe slur (severity 4, aimed at a
  group) that is ordinary in at most one other language and is not a real name is now held for a
  person instead of dropped (`hold_without_locale`, set by `tools/build_data.py`). On the half of
  HateCheck the vocabulary never reads: 65 to 72 of 215 caught. Real names held: 23 to 31 of
  233,614, none refused; identity usernames and neutral phrases unchanged. A declared language
  switches the rule off, and `relaxed` lets these words through as before.
- Benchmark report: 95 % Wilson intervals on unseen slurs and false refusals.
- README rewritten for people who have never used a filter, with figures drawn from the benchmark
  (`tools/figures.py`) and five articles in `docs/articles/`; `tests/readme.mjs` checks in CI that
  every verdict printed in the README is the engine's real answer.
- `CITATION.cff`, so the repository can be cited from GitHub.

### Worst-case speed, Python (7 December 2026)

Same verdicts, matches and reasons as before (compared on 506,613 checks: the fuzz set in every
preset, the attack bench, the whole benchmark, the adversarial texts). The matcher skips an entry
whose three-letter pieces are not all in the text before scanning it, finds occurrences once in the
joined readings instead of reading by reading, looks up a word's exceptions once per word and
entry, pairs masked words only with the long entries whose first letters fit, and returns early on
an occurrence already reported. Adversarial 64 characters: 320 ms to 19 ms; 4,096 characters:
1.2 s to 270 ms; ordinary names unchanged. New: `bench/worst_case.py` and `bench/worst_case.mjs`.

### Worst-case speed, JavaScript (7 December 2026)

The same changes as in Python, brought to the JavaScript matcher. Same verdicts, matches, actions,
disguises, passes and reasons as the previous JavaScript engine on 2,388,232 checks (the fuzz set,
the benchmark texts, the attack bench and the adversarial texts, in every preset and both modes). Adversarial 64 characters: about 270 ms to under 10 ms; 4,096 characters: 290 to 570 ms
to under 100 ms; ordinary names 31 to 34 µs before, 22 to 27 µs after.
`bench/worst_case.mjs --climb` hill-climbs against the JavaScript engine, `--save` keeps the texts.

### After an outside critique (3 to 6 December 2026)

Five reviewers attacked the project (a red team that read the code, an audit of the benchmark, an
audit of the vocabulary, a false-positive hunt on 2.45 million innocent texts, a product and
security review), and an attacker who never read the code wrote an independent set of 2,612
disguises (`bench/independent/`, measured by `bench/blind.mjs`). Disguises blocked on its sealed
half: 73.1 % before, 79.6 % after.

- Unicode frozen in the data (letters, numbers, marks, scripts, normalisation): both engines give
  the same verdict whatever the Unicode version of the runtime.
- Lookalikes read on the character as typed; 201 Latin letters with hooks and strokes; I-like
  letters read as i and as l; the fonts of fancy-text generators; symbol letters (`†` t, `®` r,
  `£` l or e...); digits of every script; small letters drawn above as an extra reading.
- Budgets per word and on visible characters (padding no longer switches a reading off); a text
  cut before reading is reported and held; control characters held; every exact occurrence judged;
  the right-to-left override applied only to what follows it.
- Names: birth years read as digits (`John1995` passes); no gluing across spaces in names; the
  exact-spelling rule only for Latin accented words (Arabic names no longer held); risky readings
  (transliteration, Russian keyboard, Persian and kana spellings) held, never refused.
- New: reason codes, `message()` in six languages, `fingerprint()`, `checkFields()`, `learn()`,
  `typos` (off by default), `SlurguardError` with code and path, settings checked (own
  properties only, suggestions for typos), `add()` atomic, `export()` keeps packs, `safeCode()`
  refuses vowel-less offensive codes, `censor()` bounded.
- Command line rebuilt in both languages (standard input, `--help`, `--version`, `--json`,
  `learn`, clear errors). TypeScript definitions checked in strict mode; Python type signatures.
- One compiled vocabulary shared by every guard with the same languages: a second guard in a few
  milliseconds, `allow()`, `add()` and `remove()` in tens of milliseconds instead of up to 1.9 s.
- Vocabulary: a slur's group comes from Wiktionary's own slur categories; a pattern on the English
  gloss alone only holds it, and a nationality alone never names a group; severity anchored on the
  hand-written English slurs a gloss names; a slur filed under a slur category no longer switched
  off by a single ordinary sense; vowel signs count as letters (Indic, Thai, Khmer...); incitement
  to suicide in five languages; words decided ordinary by a person (`data/ordinary-words.json`).
  Neutral phrases refused on the benchmark: 40 before, 5 after; unseen slurs blocked unchanged.

### Before the critique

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
