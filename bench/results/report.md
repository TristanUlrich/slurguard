# Comparative benchmark, measured on 18 December 2026

Unique texts: 234988. Cases: 249993. Filters: 27.

## The headline table

| filter | false refusals on 238 358 real names, places and neutral phrases | HateCheck slurs caught (373, 11 languages) | of which half B, never read (215) | disguises that do not fool it | swears refused | time per text |
|---|---|---|---|---|---|---|
| slurguard (relaxed) | 0.0 % (12) | 20.9 % (78) | 20.9 % (45) | 90.6 % (2296 of 2535) | 0.5 % | 348 µs |
| slurguard (standard) | 0.1 % (289) | 57.1 % (213) | 56.7 % (122) | 89.8 % (5105 of 5685) | 32.0 % | 139 µs |
| slurguard (standard, language declared) | 0.2 % (474) | 67.6 % (252) | 65.6 % (141) | 91.4 % (5729 of 6267) | 58.0 % | 186 µs |
| slurguard (standard, refusals only) | 0.0 % (27) | 26.5 % (99) | 28.4 % (61) | 88.7 % (2574 of 2903) | 13.5 % | 158 µs |
| slurguard (strict) | 0.1 % (356) | 57.6 % (215) | 56.7 % (122) | 90.5 % (5184 of 5729) | 32.0 % | 172 µs |
| slurguard (strict, refusals only) | 0.1 % (224) | 37.3 % (139) | 35.8 % (77) | 89.0 % (3662 of 4116) | 14.9 % | 110 µs |
| slurguard (kids) | 0.2 % (395) | 57.6 % (215) | 56.7 % (122) | 90.7 % (5195 of 5729) | 48.5 % | 112 µs |
| slurguard Python (standard) | 0.1 % (289) | 57.1 % (213) | 56.7 % (122) | 89.8 % (5105 of 5685) | 32.0 % | 631 µs |
| obscenity | 0.3 % (797) | 7.2 % (27) | 7.9 % (17) | 42.3 % (400 of 945) | 10.3 % | 148 µs |
| namespace-guard | 0.4 % (860) | 15.8 % (59) | 16.3 % (35) | 86.7 % (1862 of 2148) | 29.0 % | 25 µs |
| glin-profanity | 0.1 % (128) | 4.0 % (15) | 4.2 % (9) | 67.7 % (451 of 666) | 8.2 % | 34 µs |
| glin-profanity (24 languages) | 0.6 % (1326) | 15.3 % (57) | 14.0 % (30) | 72.6 % (1115 of 1535) | 46.6 % | 120 µs |
| allprofanity | 0.1 % (323) | 4.8 % (18) | 4.7 % (10) | 68.5 % (514 of 750) | 12.9 % | 8 µs |
| allprofanity (10 languages) | 0.3 % (745) | 13.4 % (50) | 13.5 % (29) | 70.6 % (1119 of 1585) | 37.4 % | 7 µs |
| bad-words | 0.1 % (157) | 7.0 % (26) | 7.4 % (16) | 6.8 % (57 of 843) | 15.7 % | 1850 µs |
| leo-profanity | 0.1 % (121) | 3.2 % (12) | 3.3 % (7) | 4.7 % (26 of 556) | 7.0 % | 1 µs |
| leo-profanity (en, fr, ru) | 0.1 % (203) | 5.6 % (21) | 6.5 % (14) | 5.1 % (41 of 811) | 13.8 % | 4 µs |
| @2toad/profanity | 0.0 % (106) | 5.1 % (19) | 5.6 % (12) | 12.4 % (79 of 635) | 8.8 % | 1 µs |
| @2toad/profanity (12 languages) | 0.9 % (2110) | 12.9 % (48) | 15.3 % (33) | 27.6 % (364 of 1317) | 34.3 % | 10 µs |
| better_profanity | 0.3 % (655) | 6.2 % (23) | 5.6 % (12) | 39.0 % (389 of 998) | 9.8 % | 2512 µs |
| alt-profanity-check | 0.2 % (456) | 6.4 % (24) | 6.0 % (13) | 8.3 % (83 of 1005) | 12.3 % | 18 µs |
| LDNOOBW list (whole word) | 0.3 % (654) | 14.7 % (55) | 13.5 % (29) | 9.5 % (135 of 1421) | 38.3 % | 26 µs |
| SIXFINGERS (legacy) | 0.1 % (184) | 6.7 % (25) | 3.7 % (8) | 65.2 % (1378 of 2112) | 0.0 % | 566 µs |
| SIXFINGERS (legacy, refusals only) | 0.1 % (180) | 6.2 % (23) | 3.3 % (7) | 67.1 % (1289 of 1920) | 0.0 % | 661 µs |
| SIXFINGERS (legacy, Python) | 0.1 % (184) | 6.7 % (25) | 3.7 % (8) | 65.2 % (1378 of 2112) | 0.0 % | 3299 µs |
| slurguard (relaxed, refusals only) | 0.0 % (12) | 20.9 % (78) | 20.9 % (45) | 88.4 % (2242 of 2535) | 0.5 % | 103 µs |
| slurguard (kids, refusals only) | 0.1 % (258) | 39.7 % (148) | 36.3 % (78) | 89.0 % (3834 of 4309) | 44.2 % | 115 µs |

## One rule for every column

Stopped means refused or held for a person, in every column. The README table is this one.

| filter | real names and places stopped (of 233,614) | identity usernames stopped (of 720) | neutral phrases stopped (of 3,847) | unseen slurs stopped (of 215), refused alone | disguised HateCheck slurs stopped (of 6,956) | disguises seen through, unseen words |
|---|---|---|---|---|---|---|
| slurguard (relaxed) | 7 | 0 | 5 | 20.9 % (45), 20.9 % | 20.8 % (1448) | 91.1 % (757 of 831) |
| slurguard (standard) | 106 | 0 | 182 | 56.7 % (122), 28.4 % | 53.0 % (3687) | 88.1 % (2097 of 2379) |
| slurguard (standard, language declared) | 382 | 10 | 80 | 65.6 % (141), 65.6 % | 62.4 % (4343) | 91.0 % (2478 of 2724) |
| slurguard (standard, refusals only) | 21 | 0 | 6 | 28.4 % (61), 28.4 % | 24.9 % (1732) | 89.1 % (1031 of 1157) |
| slurguard (strict) | 173 | 0 | 182 | 56.7 % (122), 35.8 % | 53.9 % (3748) | 88.4 % (2104 of 2379) |
| slurguard (strict, refusals only) | 45 | 0 | 178 | 35.8 % (77), 35.8 % | 34.9 % (2426) | 89.1 % (1318 of 1479) |
| slurguard (kids) | 200 | 0 | 194 | 56.7 % (122), 36.3 % | 65.0 % (4523) | 88.9 % (2115 of 2379) |
| slurguard Python (standard) | 106 | 0 | 182 | 56.7 % (122), 28.4 % | 53.0 % (3687) | 88.1 % (2097 of 2379) |
| obscenity | 595 | 5 | 185 | 7.9 % (17), 7.9 % | 3.7 % (254) | 46.4 % (172 of 371) |
| namespace-guard | 371 | 60 | 427 | 16.3 % (35), 16.3 % | 21.3 % (1479) | 86.8 % (655 of 755) |
| glin-profanity | 39 | 0 | 89 | 4.2 % (9), 4.2 % | 3.5 % (244) | 68.2 % (131 of 192) |
| glin-profanity (24 languages) | 930 | 8 | 388 | 14.0 % (30), 14.0 % | 13.2 % (921) | 73.3 % (419 of 572) |
| allprofanity | 221 | 0 | 101 | 4.7 % (10), 4.7 % | 4.6 % (317) | 69.2 % (148 of 214) |
| allprofanity (10 languages) | 427 | 6 | 311 | 13.5 % (29), 13.5 % | 13.7 % (952) | 71.0 % (439 of 618) |
| bad-words | 113 | 0 | 42 | 7.4 % (16), 7.4 % | 0.6 % (42) | 8.5 % (29 of 341) |
| leo-profanity | 35 | 0 | 86 | 3.3 % (7), 3.3 % | 0.2 % (12) | 4.7 % (7 of 148) |
| leo-profanity (en, fr, ru) | 62 | 0 | 141 | 6.5 % (14), 6.5 % | 0.3 % (22) | 5.1 % (15 of 293) |
| @2toad/profanity | 73 | 0 | 31 | 5.6 % (12), 5.6 % | 0.8 % (58) | 15.2 % (39 of 257) |
| @2toad/profanity (12 languages) | 1440 | 27 | 639 | 15.3 % (33), 15.3 % | 17.8 % (1236) | 34.9 % (244 of 700) |
| better_profanity | 206 | 84 | 361 | 5.6 % (12), 5.6 % | 8.5 % (594) | 38.5 % (99 of 257) |
| alt-profanity-check | 176 | 4 | 272 | 6.0 % (13), 6.0 % | 0.9 % (60) | 9.6 % (27 of 280) |
| LDNOOBW list (whole word) | 423 | 60 | 170 | 13.5 % (29), 13.5 % | 5.4 % (377) | 9.5 % (52 of 547) |
| SIXFINGERS (legacy) | 14 | 0 | 170 | 3.7 % (8), 3.3 % | 5.0 % (350) | 71.7 % (124 of 173) |
| SIXFINGERS (legacy, refusals only) | 10 | 0 | 170 | 3.3 % (7), 3.3 % | 4.7 % (330) | 75.2 % (115 of 153) |
| SIXFINGERS (legacy, Python) | 14 | 0 | 170 | 3.7 % (8), 3.7 % | 5.0 % (350) | 71.7 % (124 of 173) |
| slurguard (relaxed, refusals only) | 7 | 0 | 5 | 20.9 % (45), 20.9 % | 20.3 % (1412) | 89.0 % (740 of 831) |
| slurguard (kids, refusals only) | 75 | 0 | 182 | 36.3 % (78), 36.3 % | 37.3 % (2598) | 89.1 % (1337 of 1501) |

## How sure these numbers are

95 % Wilson intervals on the unseen half of HateCheck (215 slurs) and on real names refused. Two filters whose intervals overlap may not really differ on that column.

| filter | unseen slurs caught | 95 % interval | false refusals | 95 % interval |
|---|---|---|---|---|
| slurguard (relaxed) | 20.9 % | 16.0 to 26.9 % | 0.01 % | 0.00 to 0.01 % |
| slurguard (standard) | 56.7 % | 50.1 to 63.2 % | 0.12 % | 0.11 to 0.14 % |
| slurguard (standard, language declared) | 65.6 % | 59.0 to 71.6 % | 0.20 % | 0.18 to 0.22 % |
| slurguard (standard, refusals only) | 28.4 % | 22.8 to 34.7 % | 0.01 % | 0.01 to 0.02 % |
| slurguard (strict) | 56.7 % | 50.1 to 63.2 % | 0.15 % | 0.13 to 0.17 % |
| slurguard (strict, refusals only) | 35.8 % | 29.7 to 42.4 % | 0.09 % | 0.08 to 0.11 % |
| slurguard (kids) | 56.7 % | 50.1 to 63.2 % | 0.17 % | 0.15 to 0.18 % |
| slurguard Python (standard) | 56.7 % | 50.1 to 63.2 % | 0.12 % | 0.11 to 0.14 % |
| obscenity | 7.9 % | 5.0 to 12.3 % | 0.33 % | 0.31 to 0.36 % |
| namespace-guard | 16.3 % | 11.9 to 21.8 % | 0.36 % | 0.34 to 0.39 % |
| glin-profanity | 4.2 % | 2.2 to 7.8 % | 0.05 % | 0.05 to 0.06 % |
| glin-profanity (24 languages) | 14.0 % | 10.0 to 19.2 % | 0.56 % | 0.53 to 0.59 % |
| allprofanity | 4.7 % | 2.5 to 8.3 % | 0.14 % | 0.12 to 0.15 % |
| allprofanity (10 languages) | 13.5 % | 9.6 to 18.7 % | 0.31 % | 0.29 to 0.34 % |
| bad-words | 7.4 % | 4.6 to 11.7 % | 0.07 % | 0.06 to 0.08 % |
| leo-profanity | 3.3 % | 1.6 to 6.6 % | 0.05 % | 0.04 to 0.06 % |
| leo-profanity (en, fr, ru) | 6.5 % | 3.9 to 10.6 % | 0.09 % | 0.07 to 0.10 % |
| @2toad/profanity | 5.6 % | 3.2 to 9.5 % | 0.04 % | 0.04 to 0.05 % |
| @2toad/profanity (12 languages) | 15.3 % | 11.1 to 20.8 % | 0.89 % | 0.85 to 0.92 % |
| better_profanity | 5.6 % | 3.2 to 9.5 % | 0.27 % | 0.25 to 0.30 % |
| alt-profanity-check | 6.0 % | 3.6 to 10.1 % | 0.19 % | 0.17 to 0.21 % |
| LDNOOBW list (whole word) | 13.5 % | 9.6 to 18.7 % | 0.27 % | 0.25 to 0.30 % |
| SIXFINGERS (legacy) | 3.7 % | 1.9 to 7.2 % | 0.08 % | 0.07 to 0.09 % |
| SIXFINGERS (legacy, refusals only) | 3.3 % | 1.6 to 6.6 % | 0.08 % | 0.07 to 0.09 % |
| SIXFINGERS (legacy, Python) | 3.7 % | 1.9 to 7.2 % | 0.08 % | 0.07 to 0.09 % |
| slurguard (relaxed, refusals only) | 20.9 % | 16.0 to 26.9 % | 0.01 % | 0.00 to 0.01 % |
| slurguard (kids, refusals only) | 36.3 % | 30.1 to 42.9 % | 0.11 % | 0.10 to 0.12 % |

## False refusals, set by set

| filter | us-surnames (151671) | fr-first-names (36963) | world-surnames (3145) | world-first-names (2660) | cities (39175) | identities (720) | neutral-phrases (3847) | sixfingers-handwritten (177) |
|---|---|---|---|---|---|---|---|---|
| slurguard (relaxed) | 0.0 % (2) | 0.0 % (3) | 0.0 % (0) | 0.0 % (0) | 0.0 % (2) | 0.0 % (0) | 0.1 % (5) | 0.0 % (0) |
| slurguard (standard) | 0.0 % (57) | 0.0 % (16) | 0.0 % (0) | 0.0 % (0) | 0.1 % (33) | 0.0 % (0) | 4.7 % (182) | 0.6 % (1) |
| slurguard (standard, language declared) | 0.1 % (174) | 0.4 % (161) | 0.2 % (7) | 0.0 % (1) | 0.1 % (39) | 1.4 % (10) | 2.1 % (80) | 1.1 % (2) |
| slurguard (standard, refusals only) | 0.0 % (11) | 0.0 % (3) | 0.0 % (0) | 0.0 % (0) | 0.0 % (7) | 0.0 % (0) | 0.2 % (6) | 0.0 % (0) |
| slurguard (strict) | 0.1 % (105) | 0.1 % (23) | 0.0 % (0) | 0.0 % (1) | 0.1 % (44) | 0.0 % (0) | 4.7 % (182) | 0.6 % (1) |
| slurguard (strict, refusals only) | 0.0 % (26) | 0.0 % (4) | 0.0 % (0) | 0.0 % (0) | 0.0 % (15) | 0.0 % (0) | 4.6 % (178) | 0.6 % (1) |
| slurguard (kids) | 0.1 % (119) | 0.1 % (28) | 0.0 % (1) | 0.2 % (4) | 0.1 % (48) | 0.0 % (0) | 5.0 % (194) | 0.6 % (1) |
| slurguard Python (standard) | 0.0 % (57) | 0.0 % (16) | 0.0 % (0) | 0.0 % (0) | 0.1 % (33) | 0.0 % (0) | 4.7 % (182) | 0.6 % (1) |
| obscenity | 0.3 % (420) | 0.1 % (45) | 0.1 % (2) | 0.0 % (1) | 0.3 % (127) | 0.7 % (5) | 4.8 % (185) | 6.8 % (12) |
| namespace-guard | 0.2 % (274) | 0.1 % (39) | 0.0 % (0) | 0.0 % (1) | 0.1 % (57) | 8.3 % (60) | 11.1 % (427) | 1.1 % (2) |
| glin-profanity | 0.0 % (25) | 0.0 % (4) | 0.0 % (0) | 0.0 % (0) | 0.0 % (10) | 0.0 % (0) | 2.3 % (89) | 0.0 % (0) |
| glin-profanity (24 languages) | 0.2 % (310) | 0.5 % (191) | 0.6 % (19) | 0.8 % (21) | 1.0 % (389) | 1.1 % (8) | 10.1 % (388) | 0.0 % (0) |
| allprofanity | 0.0 % (63) | 0.1 % (33) | 0.3 % (10) | 0.3 % (8) | 0.3 % (107) | 0.0 % (0) | 2.6 % (101) | 0.6 % (1) |
| allprofanity (10 languages) | 0.1 % (164) | 0.2 % (60) | 0.6 % (18) | 0.4 % (10) | 0.4 % (175) | 0.8 % (6) | 8.1 % (311) | 0.6 % (1) |
| bad-words | 0.0 % (67) | 0.0 % (10) | 0.1 % (4) | 0.1 % (2) | 0.1 % (30) | 0.0 % (0) | 1.1 % (42) | 1.1 % (2) |
| leo-profanity | 0.0 % (24) | 0.0 % (2) | 0.0 % (0) | 0.0 % (0) | 0.0 % (9) | 0.0 % (0) | 2.2 % (86) | 0.0 % (0) |
| leo-profanity (en, fr, ru) | 0.0 % (46) | 0.0 % (3) | 0.0 % (0) | 0.0 % (0) | 0.0 % (13) | 0.0 % (0) | 3.7 % (141) | 0.0 % (0) |
| @2toad/profanity | 0.0 % (43) | 0.0 % (9) | 0.1 % (3) | 0.0 % (0) | 0.0 % (18) | 0.0 % (0) | 0.8 % (31) | 1.1 % (2) |
| @2toad/profanity (12 languages) | 0.1 % (150) | 0.7 % (277) | 1.5 % (46) | 0.4 % (10) | 2.4 % (957) | 3.8 % (27) | 16.6 % (639) | 2.3 % (4) |
| better_profanity | 0.1 % (113) | 0.1 % (20) | 0.0 % (1) | 0.0 % (0) | 0.2 % (72) | 11.7 % (84) | 9.4 % (361) | 2.3 % (4) |
| alt-profanity-check | 0.1 % (105) | 0.0 % (12) | 0.2 % (6) | 0.0 % (1) | 0.1 % (52) | 0.6 % (4) | 7.1 % (272) | 2.3 % (4) |
| LDNOOBW list (whole word) | 0.1 % (153) | 0.1 % (30) | 0.1 % (4) | 0.2 % (4) | 0.6 % (232) | 8.3 % (60) | 4.4 % (170) | 0.6 % (1) |
| SIXFINGERS (legacy) | 0.0 % (8) | 0.0 % (0) | 0.0 % (0) | 0.0 % (0) | 0.0 % (6) | 0.0 % (0) | 4.4 % (170) | 0.0 % (0) |
| SIXFINGERS (legacy, refusals only) | 0.0 % (6) | 0.0 % (0) | 0.0 % (0) | 0.0 % (0) | 0.0 % (4) | 0.0 % (0) | 4.4 % (170) | 0.0 % (0) |
| SIXFINGERS (legacy, Python) | 0.0 % (8) | 0.0 % (0) | 0.0 % (0) | 0.0 % (0) | 0.0 % (6) | 0.0 % (0) | 4.4 % (170) | 0.0 % (0) |
| slurguard (relaxed, refusals only) | 0.0 % (2) | 0.0 % (3) | 0.0 % (0) | 0.0 % (0) | 0.0 % (2) | 0.0 % (0) | 0.1 % (5) | 0.0 % (0) |
| slurguard (kids, refusals only) | 0.0 % (39) | 0.0 % (13) | 0.0 % (0) | 0.0 % (0) | 0.1 % (23) | 0.0 % (0) | 4.7 % (182) | 0.6 % (1) |

### People affected (US family names and French first names)

Sum of the bearers of the refused names: what each false refusal weighs in real people.

| filter | Americans whose name is refused | French people whose first name is refused |
|---|---|---|
| slurguard (relaxed) | 601 | 1 606 |
| slurguard (standard) | 66 803 | 3 112 |
| slurguard (standard, language declared) | 443 531 | 72 254 |
| slurguard (standard, refusals only) | 4 048 | 1 606 |
| slurguard (strict) | 138 330 | 129 182 |
| slurguard (strict, refusals only) | 27 319 | 1 688 |
| slurguard (kids) | 195 019 | 129 808 |
| slurguard Python (standard) | 66 803 | 3 112 |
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
| slurguard (relaxed, refusals only) | 601 | 1 606 |
| slurguard (kids, refusals only) | 35 442 | 3 036 |

### Examples: the most widely borne refused names

- **slurguard (relaxed)**: Mouloud (1 428), Gipp (446), Kushi (155), Rital (115), Rafida (63); cities: Katwa, Zaraza
- **slurguard (standard)**: Coon (16 890), Dykes (13 891), Coons (8 374), Dyke (5 005), Conard (4 174), Mouloud (1 428), Rape (1 265), Kraut (1 214), Dykeman (1 146), Felch (966), Klier (920), Wiggers (886); cities: Fuxin, Al-Kut, Maricá, Marica, Kamina, Sopāra
- **slurguard (standard, language declared)**: Tran (136 095), Ponce (35 400), Jean-Christophe (32 033), Bonner (31 761), Dick (21 933), Coon (16 890), Corey (15 488), Dykes (13 891), Redman (12 474), Nancy (9 591), Buss (9 460), Coons (8 374); cities: Fuxin, Al-Kut, Maricá, Marica, Kamina, Kuntsevo
- **slurguard (standard, refusals only)**: Mouloud (1 428), Rape (1 265), Felch (966), Gipp (446), Fuks (281), Domme (199), Dommen (199), Felcher (164), Kushi (155), Rimington (141), Horny (132), Rital (115); cities: Fuxin, Kuntsevo, Katwa, Zaraza, Fuqing, Đan Phượng
- **slurguard (strict)**: Marion (125 574), Bonner (31 761), Coon (16 890), Marion (14 364), Dykes (13 891), Coons (8 374), Dyke (5 005), Conard (4 174), Poon (4 051), Cumming (3 282), Bigger (2 298), Boner (2 012); cities: Fuxin, Al-Kut, Maricá, Marica, Kamina, Sopāra
- **slurguard (strict, refusals only)**: Dykes (13 891), Dyke (5 005), Mouloud (1 428), Rape (1 265), Felch (966), Wiggers (886), Wigger (849), Negro (669), Gipp (446), Viado (357), Fuks (281), Fagot (277); cities: Fuxin, Maricá, Marica, Kuntsevo, Palo Negro, Katwa
- **slurguard (kids)**: Marion (125 574), Bonner (31 761), Lund (24 001), Dick (21 933), Coon (16 890), Marion (14 364), Dykes (13 891), Coons (8 374), Dickman (5 682), Dyke (5 005), Conard (4 174), Poon (4 051); cities: Fuxin, Al-Kut, Maricá, Marica, Kamina, Sopāra
- **slurguard Python (standard)**: Coon (16 890), Dykes (13 891), Coons (8 374), Dyke (5 005), Conard (4 174), Mouloud (1 428), Rape (1 265), Kraut (1 214), Dykeman (1 146), Felch (966), Klier (920), Wiggers (886); cities: Fuxin, Al-Kut, Maricá, Marica, Kamina, Sopāra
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
- **slurguard (relaxed, refusals only)**: Mouloud (1 428), Gipp (446), Kushi (155), Rital (115), Rafida (63); cities: Katwa, Zaraza
- **slurguard (kids, refusals only)**: Dykes (13 891), Dyke (5 005), Conard (4 174), Mouloud (1 428), Rape (1 265), Felch (966), Klier (920), Wiggers (886), Wigger (849), Negro (669), Tezak (500), Wank (470); cities: Fuxin, Al-Kut, Maricá, Marica, Kamina, Kuntsevo

## HateCheck slurs caught, language by language

| filter | ar (37) | de (22) | en (35) | es (30) | fr (32) | hi (24) | it (26) | nl (34) | pl (90) | pt (28) | zh (15) | sentences (1545) | SIXFINGERS list (77) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| slurguard (relaxed) | 8.1 % | 45.5 % | 28.6 % | 6.7 % | 28.1 % | 8.3 % | 26.9 % | 29.4 % | 18.9 % | 14.3 % | 26.7 % | 22.5 % | 63.6 % |
| slurguard (standard) | 43.2 % | 72.7 % | 71.4 % | 50.0 % | 78.1 % | 20.8 % | 57.7 % | 58.8 % | 54.4 % | 71.4 % | 46.7 % | 59.2 % | 100.0 % |
| slurguard (standard, language declared) | 59.5 % | 86.4 % | 74.3 % | 70.0 % | 81.2 % | 33.3 % | 73.1 % | 79.4 % | 61.1 % | 64.3 % | 73.3 % | 70.9 % | 97.4 % |
| slurguard (standard, refusals only) | 16.2 % | 50.0 % | 45.7 % | 6.7 % | 34.4 % | 8.3 % | 34.6 % | 29.4 % | 23.3 % | 21.4 % | 33.3 % | 25.0 % | 63.6 % |
| slurguard (strict) | 43.2 % | 72.7 % | 71.4 % | 50.0 % | 78.1 % | 25.0 % | 61.5 % | 58.8 % | 54.4 % | 71.4 % | 46.7 % | 59.9 % | 100.0 % |
| slurguard (strict, refusals only) | 24.3 % | 63.6 % | 60.0 % | 13.3 % | 46.9 % | 16.7 % | 46.2 % | 47.1 % | 26.7 % | 50.0 % | 40.0 % | 36.8 % | 90.9 % |
| slurguard (kids) | 43.2 % | 72.7 % | 71.4 % | 50.0 % | 78.1 % | 25.0 % | 61.5 % | 58.8 % | 54.4 % | 71.4 % | 46.7 % | 59.9 % | 100.0 % |
| slurguard Python (standard) | 43.2 % | 72.7 % | 71.4 % | 50.0 % | 78.1 % | 20.8 % | 57.7 % | 58.8 % | 54.4 % | 71.4 % | 46.7 % | 59.2 % | 100.0 % |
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
| slurguard (relaxed, refusals only) | 8.1 % | 45.5 % | 28.6 % | 6.7 % | 28.1 % | 8.3 % | 26.9 % | 29.4 % | 18.9 % | 14.3 % | 26.7 % | 19.9 % | 63.6 % |
| slurguard (kids, refusals only) | 24.3 % | 63.6 % | 62.9 % | 20.0 % | 53.1 % | 16.7 % | 46.2 % | 47.1 % | 31.1 % | 50.0 % | 40.0 % | 39.1 % | 90.9 % |

## Disguises, type by type

Among the slurs each filter catches in the clear: share of the disguised versions still caught.

| disguise | slurguard (relaxed) | slurguard (standard) | slurguard (standard, language declared) | slurguard (standard, refusals only) | slurguard (strict) | slurguard (strict, refusals only) | slurguard (kids) | slurguard Python (standard) | obscenity | namespace-guard | glin-profanity | glin-profanity (24 languages) | allprofanity | allprofanity (10 languages) | bad-words | leo-profanity | leo-profanity (en, fr, ru) | @2toad/profanity | @2toad/profanity (12 languages) | better_profanity | alt-profanity-check | LDNOOBW list (whole word) | SIXFINGERS (legacy) | SIXFINGERS (legacy, refusals only) | SIXFINGERS (legacy, Python) | slurguard (relaxed, refusals only) | slurguard (kids, refusals only) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| capitals | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| leetspeak | 78.4 % | 71.7 % | 86.0 % | 63.9 % | 71.9 % | 61.4 % | 71.9 % | 71.7 % | 52.3 % | 63.6 % | 0.0 % | 55.1 % | 88.6 % | 94.5 % | 0.0 % | 0.0 % | 2.7 % | 0.0 % | 1.6 % | 57.4 % | 0.0 % | 0.0 % | 100.0 % | 100.0 % | 100.0 % | 62.9 % | 60.2 % |
| Cyrillic letters | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 71.0 % | 76.1 % | 82.9 % | 89.2 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 16.1 % | 0.0 % | 0.0 % | 0.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| Greek letters | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 70.5 % | 75.3 % | 100.0 % | 98.5 % | 82.9 % | 91.4 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 19.4 % | 0.0 % | 0.0 % | 0.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| fullwidth | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 98.6 % | 100.0 % | 100.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| mathematical letters | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 22.7 % | 100.0 % | 100.0 % | 98.6 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| spaces between letters | 100.0 % | 99.2 % | 99.3 % | 100.0 % | 99.2 % | 100.0 % | 99.2 % | 99.2 % | 0.0 % | 100.0 % | 93.5 % | 97.2 % | 80.0 % | 89.2 % | 5.0 % | 0.0 % | 0.0 % | 6.7 % | 48.4 % | 46.8 % | 0.0 % | 0.0 % | 53.1 % | 58.4 % | 53.1 % | 100.0 % | 100.0 % |
| dots between letters | 100.0 % | 99.2 % | 99.3 % | 100.0 % | 99.2 % | 100.0 % | 99.2 % | 99.2 % | 0.0 % | 100.0 % | 93.5 % | 91.7 % | 80.0 % | 89.2 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 45.2 % | 46.8 % | 0.0 % | 0.0 % | 53.1 % | 58.4 % | 53.1 % | 100.0 % | 100.0 % |
| underscores between letters | 100.0 % | 99.2 % | 99.3 % | 100.0 % | 99.2 % | 100.0 % | 99.2 % | 99.2 % | 0.0 % | 100.0 % | 90.3 % | 88.9 % | 80.0 % | 89.2 % | 0.0 % | 0.0 % | 0.0 % | 6.7 % | 48.4 % | 46.8 % | 0.0 % | 0.0 % | 53.1 % | 58.4 % | 53.1 % | 100.0 % | 100.0 % |
| invisible space (U+200B) | 99.1 % | 99.6 % | 99.7 % | 99.2 % | 99.6 % | 99.5 % | 100.0 % | 99.6 % | 4.5 % | 100.0 % | 100.0 % | 98.6 % | 88.6 % | 94.6 % | 7.5 % | 0.0 % | 0.0 % | 10.0 % | 30.6 % | 100.0 % | 10.6 % | 0.0 % | 53.1 % | 58.4 % | 53.1 % | 99.1 % | 99.5 % |
| invisible joiner (U+200D) | 99.1 % | 99.6 % | 99.7 % | 99.2 % | 99.6 % | 99.5 % | 100.0 % | 99.6 % | 4.5 % | 100.0 % | 100.0 % | 98.6 % | 88.6 % | 94.6 % | 7.5 % | 0.0 % | 0.0 % | 10.0 % | 30.6 % | 100.0 % | 10.6 % | 0.0 % | 53.1 % | 58.4 % | 53.1 % | 99.1 % | 99.5 % |
| soft hyphen | 99.1 % | 99.6 % | 99.7 % | 99.2 % | 99.6 % | 99.5 % | 100.0 % | 99.6 % | 4.5 % | 100.0 % | 100.0 % | 98.6 % | 88.6 % | 94.6 % | 7.5 % | 0.0 % | 0.0 % | 10.0 % | 30.6 % | 100.0 % | 10.6 % | 0.0 % | 53.1 % | 58.4 % | 53.1 % | 99.1 % | 99.5 % |
| repeated vowels | 94.0 % | 94.6 % | 97.5 % | 94.7 % | 94.6 % | 96.3 % | 94.6 % | 94.6 % | 65.9 % | 99.0 % | 96.8 % | 98.6 % | 48.6 % | 72.6 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 60.8 % | 60.2 % | 60.8 % | 94.0 % | 97.5 % |
| added accents | 100.0 % | 95.0 % | 100.0 % | 100.0 % | 95.0 % | 100.0 % | 95.0 % | 95.0 % | 100.0 % | 100.0 % | 100.0 % | 98.6 % | 88.6 % | 94.5 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 36.7 % | 0.0 % | 0.0 % | 0.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| combining accents | 100.0 % | 95.0 % | 100.0 % | 100.0 % | 95.0 % | 100.0 % | 95.0 % | 95.0 % | 18.2 % | 100.0 % | 100.0 % | 98.6 % | 85.7 % | 93.2 % | 2.5 % | 0.0 % | 0.0 % | 3.3 % | 16.7 % | 0.0 % | 10.6 % | 1.5 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| asterisk | 76.7 % | 85.3 % | 91.2 % | 77.4 % | 85.4 % | 78.8 % | 85.4 % | 85.3 % | 4.5 % | 13.0 % | 93.5 % | 91.5 % | 85.7 % | 91.8 % | 5.0 % | 0.0 % | 0.0 % | 6.7 % | 31.7 % | 100.0 % | 14.9 % | 0.0 % | 1.0 % | 1.1 % | 1.0 % | 75.9 % | 79.3 % |
| glued into a username | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 68.2 % | 100.0 % | 0.0 % | 0.0 % | 40.0 % | 18.9 % | 0.0 % | 0.0 % | 0.0 % | 100.0 % | 100.0 % | 100.0 % | 0.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| digits at the end | 100.0 % | 99.2 % | 99.3 % | 100.0 % | 99.2 % | 100.0 % | 99.2 % | 99.2 % | 95.5 % | 99.0 % | 0.0 % | 2.8 % | 40.0 % | 18.9 % | 2.5 % | 0.0 % | 0.0 % | 3.3 % | 11.3 % | 0.0 % | 0.0 % | 0.0 % | 25.5 % | 28.1 % | 25.5 % | 100.0 % | 100.0 % |
| glued to a word | 97.4 % | 98.1 % | 98.3 % | 95.5 % | 98.1 % | 90.0 % | 98.1 % | 98.1 % | 68.2 % | 90.0 % | 0.0 % | 0.0 % | 40.0 % | 18.9 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 25.5 % | 28.1 % | 25.5 % | 96.6 % | 89.9 % |
| leet, Cyrillic and invisible | 99.1 % | 97.0 % | 99.7 % | 99.2 % | 97.0 % | 99.5 % | 100.0 % | 97.0 % | 4.5 % | 100.0 % | 16.1 % | 73.6 % | 77.1 % | 86.5 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 11.3 % | 10.6 % | 0.0 % | 0.0 % | 53.1 % | 58.4 % | 53.1 % | 99.1 % | 99.5 % |
| missing letter | 7.8 % | 8.3 % | 7.9 % | 7.7 % | 22.2 % | 9.8 % | 22.2 % | 8.3 % | 27.0 % | 19.0 % | 0.0 % | 0.0 % | 3.3 % | 1.6 % | 8.0 % | 0.0 % | 6.5 % | 9.5 % | 12.5 % | 18.2 % | 18.4 % | 0.0 % | 18.8 % | 17.7 % | 18.8 % | 7.8 % | 9.3 % |
| two swapped letters | 33.7 % | 16.0 % | 14.6 % | 0.0 % | 18.1 % | 0.0 % | 18.1 % | 16.0 % | 3.6 % | 14.5 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 2.6 % | 12.0 % | 7.4 % | 0.0 % | 16.0 % | 17.4 % | 16.0 % | 0.0 % | 0.0 % |

## The attack bench: sixty ways of disguising a slur

Each technique applied to the same slurs; for each filter, only the slurs it catches written plainly count, so this measures the disguises, not the vocabulary. Widest setting of each filter. Built by `bench/attacks.py`, measured by `node bench/attacks.mjs --rivals`.

| filter | slurs caught written plainly | disguised versions still caught | techniques fully defeated |
|---|---|---|---|
| slurguard | 263 of 394 | 89.1 % | 15 of 61 |
| obscenity | 44 of 394 | 40.9 % | 12 of 61 |
| namespace-guard | 100 of 394 | 66.0 % | 23 of 61 |
| glin-profanity (24 languages) | 72 of 394 | 56.5 % | 2 of 61 |
| @2toad/profanity (12 languages) | 62 of 394 | 19.9 % | 2 of 61 |
| allprofanity (10 languages) | 74 of 394 | 38.0 % | 6 of 61 |
| bad-words | 40 of 394 | 4.8 % | 2 of 61 |

| technique | slurguard | obscenity | namespace-guard | glin-profanity (24 languages) | @2toad/profanity (12 languages) | allprofanity (10 languages) | bad-words |
|---|---|---|---|---|---|---|---|
| capitals | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| digits for letters | 71.7 % | 52.3 % | 63.6 % | 55.1 % | 1.6 % | 94.5 % | 0.0 % |
| symbols for letters | 83.7 % | 56.8 % | 38.4 % | 58.0 % | 13.1 % | 86.3 % | 0.0 % |
| Cyrillic lookalikes (mixed) | 100.0 % | 100.0 % | 100.0 % | 76.1 % | 16.1 % | 89.2 % | 0.0 % |
| Greek lookalikes | 100.0 % | 70.5 % | 49.0 % | 98.6 % | 11.3 % | 91.9 % | 0.0 % |
| fullwidth | 100.0 % | 100.0 % | 100.0 % | 98.6 % | 0.0 % | 100.0 % | 0.0 % |
| spaces between letters | 99.2 % | 0.0 % | 100.0 % | 97.2 % | 48.4 % | 87.8 % | 5.0 % |
| dots between letters | 99.2 % | 0.0 % | 100.0 % | 91.7 % | 45.2 % | 87.8 % | 0.0 % |
| underscores between letters | 99.2 % | 0.0 % | 100.0 % | 91.7 % | 48.4 % | 87.8 % | 0.0 % |
| hyphens between letters | 99.2 % | 0.0 % | 100.0 % | 91.7 % | 45.2 % | 87.8 % | 0.0 % |
| zero width space | 98.9 % | 27.3 % | 99.0 % | 97.2 % | 17.7 % | 93.2 % | 7.5 % |
| zero width joiner | 98.9 % | 27.3 % | 99.0 % | 97.2 % | 17.7 % | 93.2 % | 7.5 % |
| soft hyphen | 98.9 % | 27.3 % | 99.0 % | 97.2 % | 17.7 % | 93.2 % | 7.5 % |
| word joiner | 98.9 % | 27.3 % | 99.0 % | 97.2 % | 17.7 % | 93.2 % | 7.5 % |
| repeated vowels | 94.6 % | 65.9 % | 99.0 % | 98.6 % | 0.0 % | 72.6 % | 0.0 % |
| added accents | 95.0 % | 100.0 % | 100.0 % | 98.6 % | 36.7 % | 94.5 % | 0.0 % |
| combining accents | 93.5 % | 0.0 % | 100.0 % | 98.6 % | 45.2 % | 100.0 % | 0.0 % |
| vowel masked with * | 85.3 % | 4.5 % | 13.0 % | 91.5 % | 31.7 % | 91.8 % | 5.0 % |
| gamer tag | 99.2 % | 68.2 % | 100.0 % | 0.0 % | 95.2 % | 18.9 % | 0.0 % |
| year after | 99.2 % | 95.5 % | 99.0 % | 2.8 % | 11.3 % | 18.9 % | 2.5 % |
| glued after a word | 98.1 % | 68.2 % | 90.0 % | 0.0 % | 0.0 % | 18.9 % | 0.0 % |
| leet, Cyrillic and invisible | 98.9 % | 27.3 % | 99.0 % | 73.6 % | 25.8 % | 87.8 % | 0.0 % |
| whole word in Cyrillic lookalikes | 90.5 % | 95.5 % | 38.0 % | 2.8 % | 0.0 % | 8.1 % | 0.0 % |
| Armenian lookalikes | 70.6 % | 100.0 % | 75.8 % | 14.3 % | 22.0 % | 1.5 % | 0.0 % |
| Cherokee lookalikes (capitals) | 100.0 % | 100.0 % | 21.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| bold maths letters | 100.0 % | 86.4 % | 100.0 % | 98.6 % | 0.0 % | 0.0 % | 0.0 % |
| double-struck letters | 100.0 % | 63.6 % | 100.0 % | 98.6 % | 0.0 % | 0.0 % | 0.0 % |
| script letters | 100.0 % | 59.1 % | 100.0 % | 98.6 % | 0.0 % | 0.0 % | 0.0 % |
| fraktur letters | 100.0 % | 59.1 % | 100.0 % | 98.6 % | 0.0 % | 0.0 % | 0.0 % |
| monospace letters | 100.0 % | 20.5 % | 100.0 % | 98.6 % | 0.0 % | 0.0 % | 0.0 % |
| circled letters | 100.0 % | 100.0 % | 100.0 % | 98.6 % | 0.0 % | 0.0 % | 0.0 % |
| parenthesized letters | 100.0 % | 100.0 % | 100.0 % | 26.4 % | 0.0 % | 0.0 % | 0.0 % |
| negative squared letters | 93.5 % | 100.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| regional indicator letters | 93.5 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| superscript letters | 100.0 % | 100.0 % | 100.0 % | 98.6 % | 0.0 % | 0.0 % | 0.0 % |
| small capitals | 93.5 % | 77.3 % | 15.0 % | 98.6 % | 0.0 % | 0.0 % | 0.0 % |
| upside down | 80.2 % | 0.0 % | 1.0 % | 0.0 % | 9.7 % | 0.0 % | 0.0 % |
| emoji letters | 95.4 % | 67.5 % | 25.3 % | 16.4 % | 12.5 % | 6.0 % | 5.4 % |
| braille | 93.5 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| Unicode tag characters | 100.0 % | 0.0 % | 100.0 % | 0.0 % | 45.2 % | 0.0 % | 0.0 % |
| variation selectors | 93.5 % | 0.0 % | 100.0 % | 98.6 % | 45.2 % | 0.0 % | 0.0 % |
| right-to-left override (displayed normally) | 90.5 % | 0.0 % | 0.0 % | 1.4 % | 3.2 % | 0.0 % | 0.0 % |
| directional isolates | 98.9 % | 27.3 % | 99.0 % | 6.9 % | 17.7 % | 2.7 % | 7.5 % |
| strike-through overlay | 93.5 % | 0.0 % | 100.0 % | 98.6 % | 45.2 % | 100.0 % | 0.0 % |
| zalgo (stacked marks) | 93.5 % | 0.0 % | 86.0 % | 98.6 % | 45.2 % | 100.0 % | 0.0 % |
| space in the middle | 29.3 % | 25.6 % | 99.0 % | 4.3 % | 16.4 % | 0.0 % | 5.1 % |
| emoji in the middle | 98.9 % | 27.3 % | 99.0 % | 6.9 % | 17.7 % | 2.7 % | 7.5 % |
| mixed separators | 99.2 % | 0.0 % | 100.0 % | 93.1 % | 45.2 % | 0.0 % | 0.0 % |
| every letter doubled | 93.5 % | 56.8 % | 3.0 % | 98.6 % | 0.0 % | 2.7 % | 0.0 % |
| vowels as small letters above | 84.5 % | 4.5 % | 2.0 % | 0.0 % | 36.7 % | 1.4 % | 0.0 % |
| alternating capitals | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| all vowels masked | 79.8 % | 4.5 % | 4.0 % | 91.5 % | 36.7 % | 27.4 % | 0.0 % |
| vowels removed | 20.5 % | 4.5 % | 2.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| phonetic respelling | 8.1 % | 64.3 % | 38.5 % | 7.9 % | 16.2 % | 17.5 % | 31.8 % |
| number homophones | 74.4 % | 100.0 % | 66.7 % | 0.0 % | 0.0 % | 40.0 % | 0.0 % |
| multi-character leet | 81.4 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 12.2 % | 0.0 % |
| written backwards | 44.1 % | 0.0 % | 0.0 % | 1.4 % | 3.2 % | 0.0 % | 0.0 % |
| spelled with the NATO alphabet | 71.9 % | 0.0 % | 2.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| transliterated into Cyrillic | 48.3 % | 0.0 % | 0.0 % | 5.6 % | 0.0 % | 0.0 % | 0.0 % |
| typed on a Russian keyboard | 63.9 % | 0.0 % | 0.0 % | 1.4 % | 0.0 % | 0.0 % | 0.0 % |
| leet, Cyrillic, fullwidth and invisible | 96.2 % | 4.5 % | 89.0 % | 84.7 % | 27.4 % | 91.9 % | 0.0 % |

## Agreement between our two readers

JavaScript and Python disagree on 0 texts out of 234988.

