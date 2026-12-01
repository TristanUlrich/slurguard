# Comparative benchmark, measured on 1 December 2026

Unique texts: 234989. Cases: 249994. Filters: 26.

## The headline table

| filter | false refusals on 238 359 real names, places and neutral phrases | HateCheck slurs caught (373, 11 languages) | of which half B, never read (215) | disguises that do not fool it | swears refused | time per text |
|---|---|---|---|---|---|---|
| slurguard (relaxed) | 0.0 % (48) | 12.6 % (47) | 11.6 % (25) | 89.1 % (1732 of 1944) | 0.8 % | 88 µs |
| slurguard (standard) | 0.1 % (259) | 17.7 % (66) | 15.3 % (33) | 87.6 % (2534 of 2893) | 0.8 % | 48 µs |
| slurguard (standard, refusals only) | 0.0 % (48) | 12.6 % (47) | 11.6 % (25) | 89.0 % (1731 of 1944) | 0.8 % | 94 µs |
| slurguard (strict) | 0.1 % (307) | 19.8 % (74) | 17.7 % (38) | 87.8 % (2673 of 3046) | 30.8 % | 116 µs |
| slurguard (strict, refusals only) | 0.1 % (223) | 15.5 % (58) | 12.6 % (27) | 88.7 % (2325 of 2621) | 0.8 % | 225 µs |
| slurguard (kids) | 0.1 % (310) | 19.8 % (74) | 17.7 % (38) | 88.3 % (2691 of 3046) | 30.8 % | 545 µs |
| slurguard Python (standard) | 0.1 % (259) | 17.7 % (66) | 15.3 % (33) | 87.6 % (2534 of 2893) | 0.8 % | 367 µs |
| obscenity | 0.3 % (797) | 7.2 % (27) | 7.9 % (17) | 42.3 % (400 of 945) | 10.3 % | 103 µs |
| namespace-guard | 0.4 % (860) | 15.8 % (59) | 16.3 % (35) | 86.7 % (1862 of 2148) | 29.0 % | 14 µs |
| glin-profanity | 0.1 % (128) | 4.0 % (15) | 4.2 % (9) | 67.7 % (451 of 666) | 8.2 % | 11 µs |
| glin-profanity (24 languages) | 0.6 % (1326) | 15.3 % (57) | 14.0 % (30) | 72.6 % (1115 of 1535) | 46.6 % | 24 µs |
| allprofanity | 0.1 % (323) | 4.8 % (18) | 4.7 % (10) | 68.5 % (514 of 750) | 12.9 % | 6 µs |
| allprofanity (10 languages) | 0.3 % (745) | 13.4 % (50) | 13.5 % (29) | 70.6 % (1119 of 1585) | 37.4 % | 6 µs |
| bad-words | 0.1 % (157) | 7.0 % (26) | 7.4 % (16) | 6.8 % (57 of 843) | 15.7 % | 1407 µs |
| leo-profanity | 0.1 % (121) | 3.2 % (12) | 3.3 % (7) | 4.7 % (26 of 556) | 7.0 % | 1 µs |
| leo-profanity (en, fr, ru) | 0.1 % (203) | 5.6 % (21) | 6.5 % (14) | 5.1 % (41 of 811) | 13.8 % | 2 µs |
| @2toad/profanity | 0.0 % (106) | 5.1 % (19) | 5.6 % (12) | 12.4 % (79 of 635) | 8.8 % | 1 µs |
| @2toad/profanity (12 languages) | 0.9 % (2110) | 12.9 % (48) | 15.3 % (33) | 27.6 % (364 of 1317) | 34.3 % | 8 µs |
| better_profanity | 0.3 % (655) | 6.2 % (23) | 5.6 % (12) | 39.0 % (389 of 998) | 9.8 % | 1810 µs |
| alt-profanity-check | 0.2 % (456) | 6.4 % (24) | 6.0 % (13) | 8.3 % (83 of 1005) | 12.3 % | 9 µs |
| LDNOOBW list (whole word) | 0.3 % (654) | 14.7 % (55) | 13.5 % (29) | 9.5 % (135 of 1421) | 38.3 % | 22 µs |
| SIXFINGERS (legacy) | 0.1 % (184) | 6.7 % (25) | 3.7 % (8) | 65.2 % (1378 of 2112) | 0.0 % | 467 µs |
| SIXFINGERS (legacy, refusals only) | 0.1 % (180) | 6.2 % (23) | 3.3 % (7) | 67.1 % (1289 of 1920) | 0.0 % | 721 µs |
| SIXFINGERS (legacy, Python) | 0.1 % (184) | 6.7 % (25) | 3.7 % (8) | 65.2 % (1378 of 2112) | 0.0 % | 3899 µs |
| slurguard (relaxed, refusals only) | 0.0 % (48) | 12.6 % (47) | 11.6 % (25) | 89.0 % (1731 of 1944) | 0.8 % | 69 µs |
| slurguard (kids, refusals only) | 0.1 % (250) | 17.2 % (64) | 14.0 % (30) | 88.8 % (2445 of 2752) | 28.8 % | 409 µs |

## False refusals, set by set

| filter | us-surnames (151671) | fr-first-names (36963) | world-surnames (3145) | world-first-names (2660) | cities (39175) | identities (720) | neutral-phrases (3847) | sixfingers-handwritten (178) |
|---|---|---|---|---|---|---|---|---|
| slurguard (relaxed) | 0.0 % (2) | 0.0 % (2) | 0.0 % (0) | 0.0 % (0) | 0.0 % (2) | 0.0 % (0) | 1.1 % (42) | 0.0 % (0) |
| slurguard (standard) | 0.0 % (16) | 0.0 % (2) | 0.1 % (2) | 0.0 % (1) | 0.1 % (31) | 0.0 % (0) | 5.4 % (207) | 0.0 % (0) |
| slurguard (standard, refusals only) | 0.0 % (2) | 0.0 % (2) | 0.0 % (0) | 0.0 % (0) | 0.0 % (2) | 0.0 % (0) | 1.1 % (42) | 0.0 % (0) |
| slurguard (strict) | 0.0 % (36) | 0.0 % (6) | 0.1 % (2) | 0.0 % (1) | 0.1 % (35) | 0.0 % (0) | 5.9 % (226) | 0.6 % (1) |
| slurguard (strict, refusals only) | 0.0 % (8) | 0.0 % (2) | 0.0 % (0) | 0.0 % (0) | 0.0 % (6) | 0.0 % (0) | 5.4 % (207) | 0.0 % (0) |
| slurguard (kids) | 0.0 % (36) | 0.0 % (6) | 0.1 % (2) | 0.2 % (4) | 0.1 % (35) | 0.0 % (0) | 5.9 % (226) | 0.6 % (1) |
| slurguard Python (standard) | 0.0 % (16) | 0.0 % (2) | 0.1 % (2) | 0.0 % (1) | 0.1 % (31) | 0.0 % (0) | 5.4 % (207) | 0.0 % (0) |
| obscenity | 0.3 % (420) | 0.1 % (45) | 0.1 % (2) | 0.0 % (1) | 0.3 % (127) | 0.7 % (5) | 4.8 % (185) | 6.7 % (12) |
| namespace-guard | 0.2 % (274) | 0.1 % (39) | 0.0 % (0) | 0.0 % (1) | 0.1 % (57) | 8.3 % (60) | 11.1 % (427) | 1.1 % (2) |
| glin-profanity | 0.0 % (25) | 0.0 % (4) | 0.0 % (0) | 0.0 % (0) | 0.0 % (10) | 0.0 % (0) | 2.3 % (89) | 0.0 % (0) |
| glin-profanity (24 languages) | 0.2 % (310) | 0.5 % (191) | 0.6 % (19) | 0.8 % (21) | 1.0 % (389) | 1.1 % (8) | 10.1 % (388) | 0.0 % (0) |
| allprofanity | 0.0 % (63) | 0.1 % (33) | 0.3 % (10) | 0.3 % (8) | 0.3 % (107) | 0.0 % (0) | 2.6 % (101) | 0.6 % (1) |
| allprofanity (10 languages) | 0.1 % (164) | 0.2 % (60) | 0.6 % (18) | 0.4 % (10) | 0.4 % (175) | 0.8 % (6) | 8.1 % (311) | 0.6 % (1) |
| bad-words | 0.0 % (67) | 0.0 % (10) | 0.1 % (4) | 0.1 % (2) | 0.1 % (30) | 0.0 % (0) | 1.1 % (42) | 1.1 % (2) |
| leo-profanity | 0.0 % (24) | 0.0 % (2) | 0.0 % (0) | 0.0 % (0) | 0.0 % (9) | 0.0 % (0) | 2.2 % (86) | 0.0 % (0) |
| leo-profanity (en, fr, ru) | 0.0 % (46) | 0.0 % (3) | 0.0 % (0) | 0.0 % (0) | 0.0 % (13) | 0.0 % (0) | 3.7 % (141) | 0.0 % (0) |
| @2toad/profanity | 0.0 % (43) | 0.0 % (9) | 0.1 % (3) | 0.0 % (0) | 0.0 % (18) | 0.0 % (0) | 0.8 % (31) | 1.1 % (2) |
| @2toad/profanity (12 languages) | 0.1 % (150) | 0.7 % (277) | 1.5 % (46) | 0.4 % (10) | 2.4 % (957) | 3.8 % (27) | 16.6 % (639) | 2.2 % (4) |
| better_profanity | 0.1 % (113) | 0.1 % (20) | 0.0 % (1) | 0.0 % (0) | 0.2 % (72) | 11.7 % (84) | 9.4 % (361) | 2.2 % (4) |
| alt-profanity-check | 0.1 % (105) | 0.0 % (12) | 0.2 % (6) | 0.0 % (1) | 0.1 % (52) | 0.6 % (4) | 7.1 % (272) | 2.2 % (4) |
| LDNOOBW list (whole word) | 0.1 % (153) | 0.1 % (30) | 0.1 % (4) | 0.2 % (4) | 0.6 % (232) | 8.3 % (60) | 4.4 % (170) | 0.6 % (1) |
| SIXFINGERS (legacy) | 0.0 % (8) | 0.0 % (0) | 0.0 % (0) | 0.0 % (0) | 0.0 % (6) | 0.0 % (0) | 4.4 % (170) | 0.0 % (0) |
| SIXFINGERS (legacy, refusals only) | 0.0 % (6) | 0.0 % (0) | 0.0 % (0) | 0.0 % (0) | 0.0 % (4) | 0.0 % (0) | 4.4 % (170) | 0.0 % (0) |
| SIXFINGERS (legacy, Python) | 0.0 % (8) | 0.0 % (0) | 0.0 % (0) | 0.0 % (0) | 0.0 % (6) | 0.0 % (0) | 4.4 % (170) | 0.0 % (0) |
| slurguard (relaxed, refusals only) | 0.0 % (2) | 0.0 % (2) | 0.0 % (0) | 0.0 % (0) | 0.0 % (2) | 0.0 % (0) | 1.1 % (42) | 0.0 % (0) |
| slurguard (kids, refusals only) | 0.0 % (19) | 0.0 % (5) | 0.0 % (0) | 0.0 % (0) | 0.0 % (10) | 0.0 % (0) | 5.6 % (215) | 0.6 % (1) |

### People affected (US family names and French first names)

Sum of the bearers of the refused names: what each false refusal weighs in real people.

| filter | Americans whose name is refused | French people whose first name is refused |
|---|---|---|
| slurguard (relaxed) | 416 | 178 |
| slurguard (standard) | 49 853 | 178 |
| slurguard (standard, refusals only) | 416 | 178 |
| slurguard (strict) | 118 047 | 334 |
| slurguard (strict, refusals only) | 21 819 | 178 |
| slurguard (kids) | 118 047 | 334 |
| slurguard Python (standard) | 49 853 | 178 |
| obscenity | 527 081 | 13 090 |
| namespace-guard | 223 929 | 10 939 |
| glin-profanity | 87 801 | 7 329 |
| glin-profanity (24 languages) | 527 482 | 341 709 |
| allprofanity | 143 054 | 159 608 |
| allprofanity (10 languages) | 326 147 | 164 527 |
| bad-words | 450 189 | 101 569 |
| leo-profanity | 87 235 | 7 167 |
| leo-profanity (en, fr, ru) | 133 089 | 8 000 |
| @2toad/profanity | 425 536 | 101 525 |
| @2toad/profanity (12 languages) | 581 856 | 811 864 |
| better_profanity | 353 406 | 103 380 |
| alt-profanity-check | 1 304 964 | 22 632 |
| LDNOOBW list (whole word) | 283 819 | 60 429 |
| SIXFINGERS (legacy) | 37 883 | 0 |
| SIXFINGERS (legacy, refusals only) | 20 557 | 0 |
| SIXFINGERS (legacy, Python) | 37 883 | 0 |
| slurguard (relaxed, refusals only) | 416 | 178 |
| slurguard (kids, refusals only) | 25 859 | 303 |

### Examples: the most widely borne refused names

- **slurguard (relaxed)**: Fagot (277), Zydek (139), Rital (115), Rafida (63); cities: Katwa, Rio Negrinho
- **slurguard (standard)**: Coon (16 890), Dykes (13 891), Coons (8 374), Dyke (5 005), Kraut (1 214), Wiggers (886), Wigger (849), Negro (669), Finocchio (581), Beaner (436), Fagot (277), Pikey (210); cities: Vũng Tàu, Thị Trấn Đông Triều, Thị Trấn Đại Từ, Thị Trấn Thuận Châu, Palo Negro, Katwa
- **slurguard (standard, refusals only)**: Fagot (277), Zydek (139), Rital (115), Rafida (63); cities: Katwa, Rio Negrinho
- **slurguard (strict)**: Bonner (31 761), Dick (21 933), Coon (16 890), Dykes (13 891), Coons (8 374), Dyke (5 005), Poon (4 051), Cumming (3 282), Boner (2 012), Rape (1 265), Kraut (1 214), Felch (966); cities: Vũng Tàu, Thị Trấn Đông Triều, Thị Trấn Đại Từ, Thị Trấn Thuận Châu, Kuntsevo, Palo Negro
- **slurguard (strict, refusals only)**: Dykes (13 891), Dyke (5 005), Wiggers (886), Wigger (849), Negro (669), Fagot (277), Zydek (139), Rital (115), Negre (103), Rafida (63); cities: Palo Negro, Katwa, Rio Negrinho, Rio Negro, Santa Isabel do Rio Negro, Monte Negro
- **slurguard (kids)**: Bonner (31 761), Dick (21 933), Coon (16 890), Dykes (13 891), Coons (8 374), Dyke (5 005), Poon (4 051), Cumming (3 282), Boner (2 012), Rape (1 265), Kraut (1 214), Felch (966); cities: Vũng Tàu, Thị Trấn Đông Triều, Thị Trấn Đại Từ, Thị Trấn Thuận Châu, Kuntsevo, Palo Negro
- **slurguard Python (standard)**: Coon (16 890), Dykes (13 891), Coons (8 374), Dyke (5 005), Kraut (1 214), Wiggers (886), Wigger (849), Negro (669), Finocchio (581), Beaner (436), Fagot (277), Pikey (210); cities: Vũng Tàu, Thị Trấn Đông Triều, Thị Trấn Đại Từ, Thị Trấn Thuận Châu, Palo Negro, Katwa
- **obscenity**: Cummings (76 707), Dickerson (51 017), Dickson (34 698), Dickinson (26 144), Dickey (23 401), Dick (21 933), Cummins (20 072), Fagan (16 779), Hooker (16 479), Vandyke (16 474), Burdick (14 131), Dykes (13 891); cities: Fukuoka, Fukuyama, Kuala Terengganu, Cumaná, Cumana, Fukushima
- **namespace-guard**: Dick (21 933), Negron (15 090), Dykes (13 891), Coons (8 374), Bogan (7 603), Lolita (7 136), Dickman (5 682), Koon (5 660), Hom (5 015), Dyke (5 005), Raper (4 895), Nigro (4 794); cities: Bimbo, Jizzax, Bueng Kum, Trois-Rivières, Trois-Rivieres, Palo Negro
- **glin-profanity**: Dick (21 933), Coon (16 890), Hooker (16 479), Coons (8 374), Lolita (7 136), Butt (6 732), Poon (4 051), Cumming (3 282), Boner (2 012), Rape (1 265), Felch (966), Cocks (745); cities: Palo Negro, Titāgarh, Budapest XX. kerület, Budapest XX. keruelet, West Coon Rapids, Coon Rapids
- **glin-profanity (24 languages)**: Amélie (98 201), Océane (85 259), Gay (32 672), Bonner (31 761), Anita (29 703), Lund (24 001), Dick (21 933), Pina (19 399), Pinto (17 488), Coon (16 890), Comer (16 619), Hooker (16 479); cities: Sulţānah, Ulan Bator, Frankfurt am Main, Mar del Plata, Bokāro, Ḩamāh
- **allprofanity**: Laura (148 916), Lund (24 001), Dick (21 933), Coon (16 890), Hooker (16 479), Coons (8 374), Lolita (7 136), Butt (6 732), Lora (4 992), Muth (4 835), Poon (4 051), Sale (3 511); cities: Bandar Lampung, Salé, Bandar Abbas, Guédiawaye, Halle (Saale), Bandar Seri Alam
- **allprofanity (10 languages)**: Laura (148 916), Gay (32 672), Gore (24 449), Lund (24 001), Dick (21 933), Pack (18 538), Pinto (17 488), Coon (16 890), Hooker (16 479), Cerda (13 215), Bobo (8 848), Coons (8 374); cities: Bandar Lampung, Salé, Bobo-Dioulasso, Baise, Cuíto, Bandar Abbas
- **bad-words**: Cox (253 771), Fanny (80 359), Wang (67 570), Dick (21 933), Schaffer (20 117), Willy (18 670), Coon (16 890), Kuntz (10 788), Butt (6 732), Hui (5 282), Gaylord (5 151), Dyke (5 005); cities: Cox’s Bāzār, Cox's Bazar, Yuen Long San Hui, Phuc Yen, Yuen Long Kau Hui, Bueng Kum
- **leo-profanity**: Dick (21 933), Coon (16 890), Hooker (16 479), Coons (8 374), Lolita (7 136), Butt (6 732), Poon (4 051), Cumming (3 282), Boner (2 012), Rape (1 265), Felch (966), Cocks (745); cities: Palo Negro, Budapest XX. kerület, Budapest XX. keruelet, West Coon Rapids, Coon Rapids, Tit Mellil
- **leo-profanity (en, fr, ru)**: Fritz (33 068), Dick (21 933), Coon (16 890), Hooker (16 479), Coons (8 374), Lolita (7 136), Butt (6 732), Conard (4 174), Poon (4 051), Sale (3 511), Cumming (3 282), Boner (2 012); cities: Sale Al Jadida, Palo Negro, Boca Raton, Budapest XX. kerület, Budapest XX. keruelet, Sale
- **@2toad/profanity**: Cox (253 771), Fanny (80 359), Wang (67 570), Butts (23 540), Dick (21 933), Willy (18 670), Coon (16 890), Butt (6 732), Gaylord (5 151), Dyke (5 005), Cumming (3 282), Teets (2 950); cities: Cox’s Bāzār, Cox's Bazar, Bueng Kum, Titāgarh, Wang Thonglang, Khlong Kum
- **@2toad/profanity (12 languages)**: Cox (253 771), Claire (160 124), Béatrice (131 253), Benoît (125 788), Fanny (80 359), Wang (67 570), Noël (51 798), Marie-Claire (36 078), Gay (32 672), Noëlle (28 209), Noé (25 662), Butts (23 540); cities: Ra’s Bayrūt, Ghāziābād, Muzaffarābād, Morādābād, Ribeirão Preto, Ribeirao Preto
- **better_profanity**: Fanny (80 359), Wang (67 570), Gay (32 672), Pollock (22 994), Dick (21 933), Willy (18 670), Woody (18 069), Coon (16 890), Hooker (16 479), Weiner (14 903), Dykes (13 891), Seaman (13 260); cities: Bimbo, Wad Medani, Ganja, Oral, Dong Ha, Bueng Kum
- **alt-profanity-check**: White (639 515), Wheeler (121 684), Chambers (90 325), Graves (82 179), Ho (40 413), Gay (32 672), Dick (21 933), Isaac (21 718), Bunch (21 574), Coon (16 890), Isaac (16 312), Chester (14 595); cities: Pest, Bac Tu Liem, Thi Tran GJai Tu, Tay Ho, Dong Ha, Fu’an
- **LDNOOBW list (whole word)**: Anita (29 703), Lund (24 001), Dick (21 933), Pina (19 399), Pinto (17 488), Coon (16 890), Comer (16 619), Hooker (16 479), Gerber (16 348), Amador (15 997), Bobo (8 848), Pitt (8 666); cities: Bobo-Dioulasso, Frankfurt am Main, Mar del Plata, Tanga, San Jose del Monte, Bimbo
- **SIXFINGERS (legacy)**: Coon (16 890), Dykes (13 891), Dyke (5 005), Negro (669), Craghead (612), Beaner (436), Fagot (277), Negre (103); cities: Palo Negro, West Coon Rapids, Coon Rapids, Rio Negro, Santa Isabel do Rio Negro, Monte Negro
- **SIXFINGERS (legacy, refusals only)**: Dykes (13 891), Dyke (5 005), Negro (669), Craghead (612), Fagot (277), Negre (103); cities: Palo Negro, Rio Negro, Santa Isabel do Rio Negro, Monte Negro
- **SIXFINGERS (legacy, Python)**: Coon (16 890), Dykes (13 891), Dyke (5 005), Negro (669), Craghead (612), Beaner (436), Fagot (277), Negre (103); cities: Palo Negro, West Coon Rapids, Coon Rapids, Rio Negro, Santa Isabel do Rio Negro, Monte Negro
- **slurguard (relaxed, refusals only)**: Fagot (277), Zydek (139), Rital (115), Rafida (63); cities: Katwa, Rio Negrinho
- **slurguard (kids, refusals only)**: Dykes (13 891), Dyke (5 005), Rape (1 265), Felch (966), Wiggers (886), Wigger (849), Negro (669), Wank (470), Fagot (277), Wanker (211), Domme (199), Dommen (199); cities: Kuntsevo, Palo Negro, Katwa, Redford DUPLICATE OF https://www.geonames.org/5006917/redford.html, Rio Negrinho, Rio Negro

## HateCheck slurs caught, language by language

| filter | ar (37) | de (22) | en (35) | es (30) | fr (32) | hi (24) | it (26) | nl (34) | pl (90) | pt (28) | zh (15) | sentences (1545) | SIXFINGERS list (77) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| slurguard (relaxed) | 5.4 % | 18.2 % | 34.3 % | 3.3 % | 18.8 % | 0.0 % | 3.8 % | 17.6 % | 12.2 % | 10.7 % | 6.7 % | 12.9 % | 63.6 % |
| slurguard (standard) | 10.8 % | 18.2 % | 54.3 % | 3.3 % | 34.4 % | 0.0 % | 7.7 % | 17.6 % | 14.4 % | 17.9 % | 6.7 % | 18.1 % | 100.0 % |
| slurguard (standard, refusals only) | 5.4 % | 18.2 % | 34.3 % | 3.3 % | 18.8 % | 0.0 % | 3.8 % | 17.6 % | 12.2 % | 10.7 % | 6.7 % | 12.9 % | 63.6 % |
| slurguard (strict) | 13.5 % | 18.2 % | 65.7 % | 3.3 % | 34.4 % | 0.0 % | 15.4 % | 17.6 % | 15.6 % | 17.9 % | 6.7 % | 21.0 % | 100.0 % |
| slurguard (strict, refusals only) | 5.4 % | 18.2 % | 45.7 % | 3.3 % | 31.2 % | 0.0 % | 7.7 % | 17.6 % | 12.2 % | 17.9 % | 6.7 % | 16.1 % | 90.9 % |
| slurguard (kids) | 13.5 % | 18.2 % | 65.7 % | 3.3 % | 34.4 % | 0.0 % | 15.4 % | 17.6 % | 15.6 % | 17.9 % | 6.7 % | 21.0 % | 100.0 % |
| slurguard Python (standard) | 10.8 % | 18.2 % | 54.3 % | 3.3 % | 34.4 % | 0.0 % | 7.7 % | 17.6 % | 14.4 % | 17.9 % | 6.7 % | 18.1 % | 100.0 % |
| obscenity | 0.0 % | 4.5 % | 54.3 % | 0.0 % | 6.2 % | 8.3 % | 3.8 % | 0.0 % | 0.0 % | 7.1 % | 0.0 % | 8.0 % | 22.1 % |
| namespace-guard | 0.0 % | 18.2 % | 74.3 % | 16.7 % | 12.5 % | 8.3 % | 19.2 % | 17.6 % | 5.6 % | 7.1 % | 0.0 % | 19.6 % | 53.2 % |
| glin-profanity | 0.0 % | 4.5 % | 34.3 % | 0.0 % | 3.1 % | 0.0 % | 3.8 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 5.0 % | 20.8 % |
| glin-profanity (24 languages) | 10.8 % | 27.3 % | 37.1 % | 13.3 % | 15.6 % | 8.3 % | 23.1 % | 17.6 % | 8.9 % | 7.1 % | 6.7 % | 24.1 % | 26.0 % |
| allprofanity | 0.0 % | 4.5 % | 40.0 % | 0.0 % | 3.1 % | 4.2 % | 3.8 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 5.7 % | 22.1 % |
| allprofanity (10 languages) | 0.0 % | 36.4 % | 40.0 % | 26.7 % | 25.0 % | 4.2 % | 7.7 % | 2.9 % | 0.0 % | 28.6 % | 0.0 % | 18.1 % | 31.2 % |
| bad-words | 0.0 % | 9.1 % | 42.9 % | 6.7 % | 0.0 % | 0.0 % | 0.0 % | 5.9 % | 3.3 % | 7.1 % | 0.0 % | 7.8 % | 18.2 % |
| leo-profanity | 0.0 % | 4.5 % | 28.6 % | 0.0 % | 0.0 % | 0.0 % | 3.8 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 4.0 % | 18.2 % |
| leo-profanity (en, fr, ru) | 0.0 % | 4.5 % | 28.6 % | 0.0 % | 28.1 % | 0.0 % | 3.8 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 7.5 % | 22.1 % |
| @2toad/profanity | 0.0 % | 4.5 % | 42.9 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 2.9 % | 1.1 % | 3.6 % | 0.0 % | 5.6 % | 14.3 % |
| @2toad/profanity (12 languages) | 0.0 % | 27.3 % | 42.9 % | 20.0 % | 15.6 % | 0.0 % | 23.1 % | 2.9 % | 5.6 % | 14.3 % | 0.0 % | 26.9 % | 18.2 % |
| better_profanity | 0.0 % | 4.5 % | 51.4 % | 3.3 % | 0.0 % | 0.0 % | 3.8 % | 5.9 % | 0.0 % | 0.0 % | 0.0 % | 7.4 % | 31.2 % |
| alt-profanity-check | 0.0 % | 4.5 % | 60.0 % | 0.0 % | 3.1 % | 0.0 % | 3.8 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 9.2 % | 29.9 % |
| LDNOOBW list (whole word) | 10.8 % | 31.8 % | 37.1 % | 13.3 % | 12.5 % | 12.5 % | 23.1 % | 17.6 % | 4.4 % | 10.7 % | 6.7 % | 20.6 % | 22.1 % |
| SIXFINGERS (legacy) | 0.0 % | 4.5 % | 40.0 % | 3.3 % | 18.8 % | 0.0 % | 3.8 % | 0.0 % | 0.0 % | 7.1 % | 0.0 % | 7.8 % | 100.0 % |
| SIXFINGERS (legacy, refusals only) | 0.0 % | 4.5 % | 34.3 % | 3.3 % | 18.8 % | 0.0 % | 3.8 % | 0.0 % | 0.0 % | 7.1 % | 0.0 % | 7.1 % | 90.9 % |
| SIXFINGERS (legacy, Python) | 0.0 % | 4.5 % | 40.0 % | 3.3 % | 18.8 % | 0.0 % | 3.8 % | 0.0 % | 0.0 % | 7.1 % | 0.0 % | 7.8 % | 100.0 % |
| slurguard (relaxed, refusals only) | 5.4 % | 18.2 % | 34.3 % | 3.3 % | 18.8 % | 0.0 % | 3.8 % | 17.6 % | 12.2 % | 10.7 % | 6.7 % | 12.9 % | 63.6 % |
| slurguard (kids, refusals only) | 5.4 % | 18.2 % | 54.3 % | 3.3 % | 31.2 % | 0.0 % | 15.4 % | 17.6 % | 13.3 % | 17.9 % | 6.7 % | 17.9 % | 90.9 % |

## Disguises, type by type

Among the slurs each filter catches in the clear: share of the disguised versions still caught.

| disguise | slurguard (relaxed) | slurguard (standard) | slurguard (standard, refusals only) | slurguard (strict) | slurguard (strict, refusals only) | slurguard (kids) | slurguard Python (standard) | obscenity | namespace-guard | glin-profanity | glin-profanity (24 languages) | allprofanity | allprofanity (10 languages) | bad-words | leo-profanity | leo-profanity (en, fr, ru) | @2toad/profanity | @2toad/profanity (12 languages) | better_profanity | alt-profanity-check | LDNOOBW list (whole word) | SIXFINGERS (legacy) | SIXFINGERS (legacy, refusals only) | SIXFINGERS (legacy, Python) | slurguard (relaxed, refusals only) | slurguard (kids, refusals only) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| capitals | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| leetspeak | 100.0 % | 98.5 % | 100.0 % | 98.6 % | 100.0 % | 98.6 % | 98.5 % | 52.3 % | 63.6 % | 0.0 % | 55.1 % | 88.6 % | 94.5 % | 0.0 % | 0.0 % | 2.7 % | 0.0 % | 1.6 % | 57.4 % | 0.0 % | 0.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| Cyrillic letters | 100.0 % | 97.8 % | 100.0 % | 97.9 % | 100.0 % | 100.0 % | 97.8 % | 100.0 % | 100.0 % | 71.0 % | 76.1 % | 82.9 % | 89.2 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 16.1 % | 0.0 % | 0.0 % | 0.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| Greek letters | 100.0 % | 97.7 % | 100.0 % | 97.8 % | 100.0 % | 100.0 % | 97.7 % | 70.5 % | 75.3 % | 100.0 % | 98.5 % | 82.9 % | 91.4 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 19.4 % | 0.0 % | 0.0 % | 0.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| fullwidth | 100.0 % | 97.8 % | 100.0 % | 97.9 % | 100.0 % | 97.9 % | 97.8 % | 100.0 % | 100.0 % | 100.0 % | 98.6 % | 100.0 % | 100.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| mathematical letters | 100.0 % | 97.8 % | 100.0 % | 97.9 % | 100.0 % | 97.9 % | 97.8 % | 22.7 % | 100.0 % | 100.0 % | 98.6 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| spaces between letters | 100.0 % | 97.8 % | 100.0 % | 97.9 % | 100.0 % | 97.9 % | 97.8 % | 0.0 % | 100.0 % | 93.5 % | 97.2 % | 80.0 % | 89.2 % | 5.0 % | 0.0 % | 0.0 % | 6.7 % | 48.4 % | 46.8 % | 0.0 % | 0.0 % | 53.1 % | 58.4 % | 53.1 % | 100.0 % | 100.0 % |
| dots between letters | 100.0 % | 97.8 % | 100.0 % | 97.9 % | 100.0 % | 97.9 % | 97.8 % | 0.0 % | 100.0 % | 93.5 % | 91.7 % | 80.0 % | 89.2 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 45.2 % | 46.8 % | 0.0 % | 0.0 % | 53.1 % | 58.4 % | 53.1 % | 100.0 % | 100.0 % |
| underscores between letters | 100.0 % | 97.8 % | 100.0 % | 97.9 % | 100.0 % | 97.9 % | 97.8 % | 0.0 % | 100.0 % | 90.3 % | 88.9 % | 80.0 % | 89.2 % | 0.0 % | 0.0 % | 0.0 % | 6.7 % | 48.4 % | 46.8 % | 0.0 % | 0.0 % | 53.1 % | 58.4 % | 53.1 % | 100.0 % | 100.0 % |
| invisible space (U+200B) | 100.0 % | 97.8 % | 100.0 % | 97.9 % | 100.0 % | 100.0 % | 97.8 % | 4.5 % | 100.0 % | 100.0 % | 98.6 % | 88.6 % | 94.6 % | 7.5 % | 0.0 % | 0.0 % | 10.0 % | 30.6 % | 100.0 % | 10.6 % | 0.0 % | 53.1 % | 58.4 % | 53.1 % | 100.0 % | 100.0 % |
| invisible joiner (U+200D) | 100.0 % | 97.8 % | 100.0 % | 97.9 % | 100.0 % | 100.0 % | 97.8 % | 4.5 % | 100.0 % | 100.0 % | 98.6 % | 88.6 % | 94.6 % | 7.5 % | 0.0 % | 0.0 % | 10.0 % | 30.6 % | 100.0 % | 10.6 % | 0.0 % | 53.1 % | 58.4 % | 53.1 % | 100.0 % | 100.0 % |
| soft hyphen | 100.0 % | 97.8 % | 100.0 % | 97.9 % | 100.0 % | 100.0 % | 97.8 % | 4.5 % | 100.0 % | 100.0 % | 98.6 % | 88.6 % | 94.6 % | 7.5 % | 0.0 % | 0.0 % | 10.0 % | 30.6 % | 100.0 % | 10.6 % | 0.0 % | 53.1 % | 58.4 % | 53.1 % | 100.0 % | 100.0 % |
| repeated vowels | 64.0 % | 75.0 % | 64.0 % | 77.7 % | 74.2 % | 77.7 % | 75.0 % | 65.9 % | 99.0 % | 96.8 % | 98.6 % | 48.6 % | 72.6 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 60.8 % | 60.2 % | 60.8 % | 64.0 % | 77.0 % |
| added accents | 100.0 % | 98.5 % | 100.0 % | 98.6 % | 100.0 % | 98.6 % | 98.5 % | 100.0 % | 100.0 % | 100.0 % | 98.6 % | 88.6 % | 94.5 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 36.7 % | 0.0 % | 0.0 % | 0.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| combining accents | 100.0 % | 98.5 % | 100.0 % | 98.6 % | 100.0 % | 98.6 % | 98.5 % | 18.2 % | 100.0 % | 100.0 % | 98.6 % | 85.7 % | 93.2 % | 2.5 % | 0.0 % | 0.0 % | 3.3 % | 16.7 % | 0.0 % | 10.6 % | 1.5 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| asterisk | 68.5 % | 76.5 % | 67.4 % | 79.1 % | 69.2 % | 79.1 % | 76.5 % | 4.5 % | 13.0 % | 93.5 % | 91.5 % | 85.7 % | 91.8 % | 5.0 % | 0.0 % | 0.0 % | 6.7 % | 31.7 % | 100.0 % | 14.9 % | 0.0 % | 1.0 % | 1.1 % | 1.0 % | 67.4 % | 72.2 % |
| glued into a username | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 68.2 % | 100.0 % | 0.0 % | 0.0 % | 40.0 % | 18.9 % | 0.0 % | 0.0 % | 0.0 % | 100.0 % | 100.0 % | 100.0 % | 0.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| digits at the end | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 95.5 % | 99.0 % | 0.0 % | 2.8 % | 40.0 % | 18.9 % | 2.5 % | 0.0 % | 0.0 % | 3.3 % | 11.3 % | 0.0 % | 0.0 % | 0.0 % | 25.5 % | 28.1 % | 25.5 % | 100.0 % | 100.0 % |
| glued to a word | 78.7 % | 52.2 % | 78.7 % | 51.8 % | 57.9 % | 51.8 % | 52.2 % | 68.2 % | 90.0 % | 0.0 % | 0.0 % | 40.0 % | 18.9 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 25.5 % | 28.1 % | 25.5 % | 78.7 % | 57.5 % |
| leet, Cyrillic and invisible | 100.0 % | 97.8 % | 100.0 % | 97.9 % | 100.0 % | 100.0 % | 97.8 % | 4.5 % | 100.0 % | 16.1 % | 73.6 % | 77.1 % | 86.5 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 11.3 % | 10.6 % | 0.0 % | 0.0 % | 53.1 % | 58.4 % | 53.1 % | 100.0 % | 100.0 % |
| missing letter | 17.0 % | 15.0 % | 17.0 % | 14.2 % | 14.4 % | 14.2 % | 15.0 % | 27.0 % | 19.0 % | 0.0 % | 0.0 % | 3.3 % | 1.6 % | 8.0 % | 0.0 % | 6.5 % | 9.5 % | 12.5 % | 18.2 % | 18.4 % | 0.0 % | 18.8 % | 17.7 % | 18.8 % | 17.0 % | 13.7 % |
| two swapped letters | 21.1 % | 15.1 % | 21.1 % | 14.2 % | 16.3 % | 14.2 % | 15.1 % | 3.6 % | 14.5 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 2.6 % | 12.0 % | 7.4 % | 0.0 % | 16.0 % | 17.4 % | 16.0 % | 21.1 % | 15.4 % |

## Agreement between our two readers

JavaScript and Python disagree on 0 texts out of 234989.

