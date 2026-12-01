/* Le garde-fou sur les mots. Court dans son intention, sérieux dans sa mécanique.
 * Copyright (c) 2026 Tristan Ulrich. MIT licence (see LICENSE).
 *
 * ===========================================================================
 * CE QUE C'EST, ET SURTOUT CE QUE CE N'EST PAS
 * ===========================================================================
 *
 * Ce n'est PAS un filtre à gros mots. « MERDE » et « connard » passent, exprès.
 * C'est un garde-fou : le site ne doit pas écrire lui-même, en gros et dans son
 * propre chrome, une insulte raciste ou un appel à la haine. Et depuis le
 * 31 août 2026 il ne protège plus seulement les noms de compte, qui restaient
 * dans le navigateur de leur propriétaire : il juge aussi ce que des inconnus
 * proposent en public, sous le nom du projet. Le réglage a été élargi pour ça.
 *
 * ===========================================================================
 * LA LISTE N'EST PAS ICI, ET C'EST VOULU
 * ===========================================================================
 *
 * Elle vit une seule fois, dans `tools/words.json` du dépôt public, avec ses
 * règles d'admission et la liste des mots qu'on a EXAMINÉS PUIS ÉCARTÉS, avec le
 * motif. Le bloc `DATA` ci-dessous en est une copie exacte, recopiée par machine
 * et jamais à la main, parce que le site n'a ni étape de construction ni droit
 * d'aller chercher quoi que ce soit au démarrage.
 *
 * `tools/words-selftest.html` va lire l'originale EN DIRECT et compare. Si les
 * deux ne sont plus d'accord, le banc passe au rouge.
 *
 * ===========================================================================
 * LE PIÈGE, ET IL EST RÉEL
 * ===========================================================================
 *
 * Une liste de mots interdits mal faite fait exactement deux choses à la fois :
 * elle bloque des prénoms et des noms de famille parfaitement légitimes, et elle
 * laisse passer tout le reste. Le cas d'école a un nom, le « problème de
 * Scunthorpe », d'après la ville anglaise que les filtres des années 90
 * refusaient à cause des quatre lettres au milieu.
 *
 * Des gens s'appellent vraiment Nègre, Cockburn, Fagg, Dickinson, Bitton, Kiké ou
 * Penistone. Des gens sont nigérians ou nigériens. Refuser leur nom, c'est leur
 * dire que le site les trouve obscènes, et c'est bien pire que de laisser passer
 * une insulte.
 *
 * ===========================================================================
 * LES CONTOURNEMENTS, ET CE QUI A ÉTÉ MESURÉ LE 31 AOÛT 2026
 * ===========================================================================
 *
 * La version précédente ne repliait que les accents, les chiffres et les
 * répétitions. Sur six déguisements essayés, QUATRE PASSAIENT :
 *
 *   - un i cyrillique à la place du i latin : la lettre était simplement
 *     supprimée, et il ne restait plus le mot mais un mot voisin inoffensif ;
 *   - un e cyrillique, même chose ;
 *   - les lettres pleine chasse (ｎｉｇｇｅｒ) ;
 *   - les lettres mathématiques (𝘯𝘪𝘨𝘨𝘦𝘳), que les réseaux sociaux voient passer
 *     tous les jours.
 *
 * D'où deux ajouts au repliage : une normalisation de compatibilité, qui ramène
 * toutes les fantaisies typographiques d'Unicode à des lettres ordinaires, et une
 * table de SOSIES, qui ramène à leur lettre latine les caractères d'autres
 * alphabets qui lui ressemblent.
 *
 * ===========================================================================
 * SIX PASSES, ET CHACUNE A SA RAISON
 * ===========================================================================
 *
 *   1. NUE, n'importe où       un mot simple apparaît dans la forme nue. Rien ne la
 *                              contourne, mais elle ne convient qu'aux entrées
 *                              qui ne se retrouvent pas dans un mot ordinaire.
 *   2. REPLIÉE, n'importe où   idem sur la forme repliée (aaa → a), seulement à
 *                              partir de cinq lettres, et seulement si aucun mot
 *                              rendu n'explique la ressemblance. Repliées,
 *                              l'insulte anglaise et le pays Niger tombent sur la
 *                              MÊME chaîne : c'est à ça que sert `allowed`.
 *   3. MOT ENTIER              l'entrée doit être un mot à elle seule. Réservée
 *                              aux entrées courtes et à celles qui sont aussi des
 *                              mots ordinaires, pour laisser tranquilles raccoon,
 *                              Pakistan et une boîte de vitesses.
 *   4. SLOGAN                  une entrée écrite avec des espaces se cherche en
 *                              MOTS ENTIERS À LA SUITE. C'est ce qui attrape
 *                              « race war » sans attraper « race warmup », ni
 *                              « sale negre » dans « wholesale negrete ».
 *   5. AUTRE ALPHABET          pour ce qui ne s'écrit pas en latin.
 *   6. CODE                    un code chiffré, comparé à un mot entier et jamais
 *                              en sous-chaîne, parce que 88 se trouve dans
 *                              énormément de nombres parfaitement ordinaires.
 *
 * CE QU'ON NE FAIT PAS, ET C'EST DÉLIBÉRÉ : la ressemblance approximative. À une
 * lettre de l'insulte anglaise il y a bigger, digger et trigger. Toutes les
 * passes ci-dessus visent un déguisement VOLONTAIRE, jamais une faute de frappe,
 * et c'est pour ça qu'aucune ne devine.
 *
 * Le banc d'essai est dans `tools/words-selftest.html`. Sa moitié la plus longue
 * n'est pas la liste d'insultes déguisées : ce sont les vrais noms qui doivent
 * PASSER, dans une douzaine de langues.
 */

/* La copie exacte de tools/words.json du dépôt public. Recopiée par machine. */
const DATA = {
  "spec": 3,
  "what": "The one list, read by the site (js/words.js) and by the robot (tools/words.py). It is a guard, not moderation: it stops SIXFINGERS printing a racist word or a call to hatred in its own chrome or under its own robot's name. It is not a profanity filter, and ordinary swearing is deliberately let through.",
  "rule": [
    "A word enters only if it is unambiguously a racist insult, a call to hatred, or a nazi slogan. Not rude, not coarse, nothing merely sexual.",
    "It must not be a surname, a first name, a place or a demonym. If it is also an ordinary word it may still enter, but only with match: word, and the known collision is written in its note.",
    "match: anywhere needs at least five letters. Below that a run of letters turns up inside too many ordinary words.",
    "Missing things is the intended setting. A guard that refuses somebody's real name does far more harm than a word that gets through on a page nobody else reads.",
    "An entry written with spaces is a SLOGAN, and it is matched against whole words in a row. That is what keeps race warmup and wholesale racing out of it, while race war and r a c e w a r are still caught.",
    "When an entry is kept although it collides with something ordinary, the collision is written down in known_collisions. A trade that is written down can be reversed by deleting one line; a trade that is silent cannot.",
    "An entry that collides with something ordinary goes to the review tier instead of being dropped. Refusing an innocent person is the expensive mistake; holding their proposal for a minute is not."
  ],
  "kept_out": {
    "sale race": "the French phrase is a real insult, but as a run of letters it also sits inside wholesale racecar. Dropped rather than accepted, because a false refusal is the expensive kind of mistake",
    "__decision__": "The other twelve entries were kept out until 2026-09-17. Tristan then chose the strict reading and eleven of them moved into banned, plurals included: nigga, yid, kike, dyke, fag, negro, macaco, negre, bamboula, retard, zyd. He was shown the cost first, word by word, and took it: somebody actually called Kike, Negre or Van Dyke cannot use their own name for an account here. Only sale race stays out, and that is not a judgement: those letters sit inside wholesale racecar, so refusing them would refuse that."
  },
  "leet": {
    "0": "o",
    "1": "i",
    "3": "e",
    "4": "a",
    "5": "s",
    "6": "g",
    "7": "t",
    "8": "b",
    "9": "g",
    "@": "a",
    "$": "s",
    "€": "e",
    "!": "i",
    "|": "i",
    "+": "t",
    "(": "c",
    "<": "c"
  },
  "confusables": {
    "©": "c",
    "®": "r",
    "×": "x",
    "Þ": "p",
    "þ": "p",
    "ı": "i",
    "Ƅ": "b",
    "ƅ": "b",
    "ƍ": "g",
    "Ǝ": "e",
    "Ɣ": "y",
    "Ɩ": "i",
    "Ɯ": "w",
    "Ɲ": "n",
    "Ʀ": "r",
    "ƫ": "t",
    "Ʋ": "u",
    "Ƽ": "s",
    "ƽ": "s",
    "ƿ": "p",
    "ǝ": "e",
    "Ƿ": "p",
    "ɑ": "a",
    "ɡ": "g",
    "ɣ": "y",
    "ɩ": "i",
    "ɪ": "i",
    "ɯ": "w",
    "ɲ": "n",
    "ʀ": "r",
    "ʋ": "u",
    "ʏ": "y",
    "ʝ": "j",
    "ʟ": "l",
    "˛": "i",
    "ͺ": "i",
    "Ϳ": "j",
    "Α": "a",
    "Β": "b",
    "Γ": "y",
    "Ε": "e",
    "Ζ": "z",
    "Η": "h",
    "Θ": "o",
    "Ι": "i",
    "Κ": "k",
    "Μ": "m",
    "Ν": "n",
    "Ο": "o",
    "Ρ": "p",
    "Σ": "o",
    "Τ": "t",
    "Υ": "y",
    "Χ": "x",
    "Ω": "w",
    "α": "a",
    "β": "b",
    "γ": "y",
    "ε": "e",
    "ζ": "z",
    "η": "n",
    "θ": "o",
    "ι": "i",
    "κ": "k",
    "μ": "m",
    "ν": "v",
    "ο": "o",
    "ρ": "p",
    "σ": "o",
    "τ": "t",
    "υ": "u",
    "χ": "x",
    "ω": "w",
    "ϒ": "y",
    "Ϝ": "f",
    "ϝ": "f",
    "Ϭ": "o",
    "ϭ": "o",
    "ϱ": "p",
    "ϲ": "c",
    "ϳ": "j",
    "Ϸ": "p",
    "ϸ": "p",
    "Ϲ": "c",
    "Ϻ": "m",
    "ϻ": "m",
    "Ё": "e",
    "Ѕ": "s",
    "І": "i",
    "Ї": "i",
    "Ј": "j",
    "А": "a",
    "В": "b",
    "Г": "r",
    "Е": "e",
    "К": "k",
    "М": "m",
    "Н": "h",
    "О": "o",
    "Р": "p",
    "С": "c",
    "Т": "t",
    "У": "y",
    "Х": "x",
    "Ш": "w",
    "Ь": "b",
    "а": "a",
    "в": "b",
    "г": "r",
    "е": "e",
    "к": "k",
    "м": "m",
    "н": "h",
    "о": "o",
    "р": "p",
    "с": "c",
    "т": "t",
    "у": "y",
    "х": "x",
    "ш": "w",
    "ь": "b",
    "ё": "e",
    "ѕ": "s",
    "і": "i",
    "ї": "i",
    "ј": "j",
    "Ѡ": "w",
    "ѡ": "w",
    "Ѵ": "v",
    "ѵ": "v",
    "Ү": "y",
    "ү": "y",
    "Һ": "h",
    "һ": "h",
    "Ҽ": "e",
    "ҽ": "e",
    "Ԁ": "d",
    "ԁ": "d",
    "Ԍ": "g",
    "ԍ": "g",
    "Ԛ": "q",
    "ԛ": "q",
    "Ԝ": "w",
    "ԝ": "w",
    "Ա": "w",
    "Գ": "q",
    "Զ": "q",
    "Հ": "h",
    "Ո": "n",
    "Ռ": "n",
    "Ս": "u",
    "Տ": "s",
    "Ց": "g",
    "Ւ": "i",
    "Օ": "o",
    "ա": "w",
    "գ": "q",
    "զ": "q",
    "հ": "h",
    "ո": "n",
    "ռ": "n",
    "ս": "u",
    "տ": "s",
    "ց": "g",
    "ւ": "i",
    "օ": "o",
    "ט": "v",
    "ס": "o",
    "ة": "o",
    "ه": "o",
    "٥": "o",
    "٧": "v",
    "ھ": "o",
    "ہ": "o",
    "ۃ": "o",
    "ە": "o",
    "۵": "o",
    "۷": "v",
    "߀": "o",
    "०": "o",
    "০": "o",
    "੦": "o",
    "૦": "o",
    "ଠ": "o",
    "୦": "o",
    "௦": "o",
    "౦": "o",
    "೦": "o",
    "ട": "s",
    "ഠ": "o",
    "൦": "o",
    "๐": "o",
    "໐": "o",
    "င": "c",
    "ဝ": "o",
    "၀": "o",
    "ၚ": "c",
    "ყ": "y",
    "ჿ": "o",
    "ሀ": "u",
    "ዐ": "o",
    "Ꭰ": "d",
    "Ꭱ": "r",
    "Ꭲ": "t",
    "Ꭵ": "i",
    "Ꭹ": "y",
    "Ꭺ": "a",
    "Ꭻ": "j",
    "Ꭼ": "e",
    "Ꮁ": "r",
    "Ꮃ": "w",
    "Ꮇ": "m",
    "Ꮋ": "h",
    "Ꮍ": "y",
    "Ꮏ": "t",
    "Ꮐ": "g",
    "Ꮒ": "h",
    "Ꮓ": "z",
    "Ꮟ": "b",
    "Ꮢ": "r",
    "Ꮤ": "w",
    "Ꮥ": "s",
    "Ꮩ": "v",
    "Ꮪ": "s",
    "Ꮮ": "l",
    "Ꮯ": "c",
    "Ꮲ": "p",
    "Ꮶ": "k",
    "Ꮷ": "d",
    "Ᏻ": "g",
    "Ᏼ": "b",
    "ᏻ": "g",
    "ᏼ": "b",
    "ᐯ": "v",
    "ᑌ": "u",
    "ᑭ": "p",
    "ᑯ": "d",
    "ᑲ": "b",
    "ᒍ": "j",
    "ᒪ": "l",
    "ᕁ": "x",
    "ᕼ": "h",
    "ᕽ": "x",
    "ᖇ": "r",
    "ᖯ": "b",
    "ᖴ": "f",
    "ᗅ": "a",
    "ᗞ": "d",
    "ᗪ": "d",
    "ᗰ": "m",
    "ᗷ": "b",
    "ᙆ": "z",
    "᙭": "x",
    "᙮": "x",
    "ᚷ": "x",
    "ᛕ": "k",
    "ᛖ": "m",
    "០": "o",
    "ᣖ": "p",
    "ᣛ": "s",
    "ᣳ": "l",
    "ᣴ": "r",
    "ᣵ": "s",
    "Ყ": "y",
    "Ჿ": "o",
    "ᴄ": "c",
    "ᴏ": "o",
    "ᴑ": "o",
    "ᴜ": "u",
    "ᴠ": "v",
    "ᴡ": "w",
    "ᴢ": "z",
    "ᴦ": "r",
    "ᵸ": "h",
    "ᶃ": "g",
    "ᶌ": "y",
    "ᶢ": "g",
    "ẚ": "a",
    "Ỿ": "y",
    "ỿ": "y",
    "ι": "i",
    "⁰": "o",
    "℗": "p",
    "℮": "e",
    "ℽ": "y",
    "∨": "v",
    "∪": "u",
    "⊤": "t",
    "⋁": "v",
    "⋃": "u",
    "⋿": "e",
    "⍥": "o",
    "⍳": "i",
    "⍴": "p",
    "⍺": "a",
    "╳": "x",
    "⟙": "t",
    "⤫": "x",
    "⤬": "x",
    "⨯": "x",
    "Ɑ": "a",
    "Ⲃ": "b",
    "ⲃ": "b",
    "Ⲅ": "r",
    "ⲅ": "r",
    "Ⲏ": "h",
    "ⲏ": "h",
    "Ⲓ": "i",
    "ⲓ": "i",
    "Ⲕ": "k",
    "ⲕ": "k",
    "Ⲙ": "m",
    "ⲙ": "m",
    "Ⲛ": "n",
    "ⲛ": "n",
    "Ⲟ": "o",
    "ⲟ": "o",
    "Ⲣ": "p",
    "ⲣ": "p",
    "Ⲥ": "c",
    "ⲥ": "c",
    "Ⲧ": "t",
    "ⲧ": "t",
    "Ⲩ": "y",
    "ⲩ": "y",
    "Ⲭ": "x",
    "ⲭ": "x",
    "Ⲽ": "w",
    "ⲽ": "w",
    "Ⳏ": "p",
    "ⳏ": "p",
    "Ⳑ": "l",
    "ⳑ": "l",
    "ⴸ": "v",
    "ⴹ": "e",
    "ⵔ": "o",
    "ⵕ": "q",
    "ⵝ": "x",
    "〇": "o",
    "ꓐ": "b",
    "ꓑ": "p",
    "ꓒ": "d",
    "ꓓ": "d",
    "ꓔ": "t",
    "ꓖ": "g",
    "ꓗ": "k",
    "ꓙ": "j",
    "ꓚ": "c",
    "ꓜ": "z",
    "ꓝ": "f",
    "ꓟ": "m",
    "ꓠ": "n",
    "ꓡ": "l",
    "ꓢ": "s",
    "ꓣ": "r",
    "ꓦ": "v",
    "ꓧ": "h",
    "ꓪ": "w",
    "ꓫ": "x",
    "ꓬ": "y",
    "ꓮ": "a",
    "ꓰ": "e",
    "ꓳ": "o",
    "ꓴ": "u",
    "Ꙇ": "i",
    "ꙇ": "i",
    "ꛟ": "v",
    "ꜱ": "s",
    "Ꞙ": "f",
    "ꞙ": "f",
    "Ꞟ": "u",
    "ꞟ": "u",
    "Ɡ": "g",
    "Ɪ": "i",
    "Ʝ": "j",
    "Ꭓ": "x",
    "Ꞵ": "b",
    "ꞵ": "b",
    "ꬲ": "e",
    "ꬽ": "o",
    "ꭇ": "r",
    "ꭈ": "r",
    "ꭎ": "u",
    "ꭑ": "m",
    "ꭒ": "u",
    "ꭓ": "x",
    "ꭚ": "y",
    "ꭰ": "d",
    "ꭱ": "r",
    "ꭲ": "t",
    "ꭵ": "i",
    "ꭹ": "y",
    "ꭺ": "a",
    "ꭻ": "j",
    "ꭼ": "e",
    "ꮁ": "r",
    "ꮃ": "w",
    "ꮇ": "m",
    "ꮋ": "h",
    "ꮍ": "y",
    "ꮏ": "t",
    "ꮐ": "g",
    "ꮒ": "h",
    "ꮓ": "z",
    "ꮟ": "b",
    "ꮢ": "r",
    "ꮤ": "w",
    "ꮥ": "s",
    "ꮩ": "v",
    "ꮪ": "s",
    "ꮮ": "l",
    "ꮯ": "c",
    "ꮲ": "p",
    "ꮶ": "k",
    "ꮷ": "d",
    "ﮦ": "o",
    "ﮧ": "o",
    "ﮨ": "o",
    "ﮩ": "o",
    "ﮪ": "o",
    "ﮫ": "o",
    "ﮬ": "o",
    "ﮭ": "o",
    "ﺓ": "o",
    "ﺔ": "o",
    "ﻩ": "o",
    "ﻪ": "o",
    "ﻫ": "o",
    "ﻬ": "o",
    "𐊂": "b",
    "𐊆": "e",
    "𐊇": "f",
    "𐊐": "x",
    "𐊒": "o",
    "𐊕": "p",
    "𐊖": "s",
    "𐊗": "t",
    "𐊠": "a",
    "𐊡": "b",
    "𐊢": "c",
    "𐊥": "f",
    "𐊫": "o",
    "𐊰": "m",
    "𐊱": "t",
    "𐊲": "y",
    "𐊴": "x",
    "𐋏": "h",
    "𐋵": "z",
    "𐌁": "b",
    "𐌂": "c",
    "𐌑": "m",
    "𐌕": "t",
    "𐌗": "x",
    "𐌢": "x",
    "𐐄": "o",
    "𐐕": "c",
    "𐐛": "l",
    "𐐠": "s",
    "𐐬": "o",
    "𐐽": "c",
    "𐑃": "l",
    "𐑈": "s",
    "𐒴": "r",
    "𐓂": "o",
    "𐓎": "u",
    "𐓜": "r",
    "𐓪": "o",
    "𐓶": "u",
    "𐔓": "n",
    "𐔖": "o",
    "𐔘": "k",
    "𐔜": "c",
    "𐔝": "v",
    "𐔥": "f",
    "𐔦": "l",
    "𐔧": "x",
    "𑓐": "o",
    "𑜆": "v",
    "𑜊": "w",
    "𑜎": "w",
    "𑜏": "w",
    "𑢠": "v",
    "𑢡": "s",
    "𑢢": "f",
    "𑢣": "l",
    "𑢤": "y",
    "𑢦": "e",
    "𑢨": "o",
    "𑢩": "z",
    "𑢮": "e",
    "𑢲": "l",
    "𑢵": "o",
    "𑢷": "o",
    "𑢸": "u",
    "𑢼": "t",
    "𑣀": "v",
    "𑣁": "s",
    "𑣂": "f",
    "𑣃": "i",
    "𑣄": "z",
    "𑣆": "e",
    "𑣈": "o",
    "𑣉": "z",
    "𑣎": "e",
    "𑣒": "l",
    "𑣕": "o",
    "𑣗": "o",
    "𑣘": "u",
    "𑣜": "y",
    "𑣠": "o",
    "𑣥": "z",
    "𑣦": "w",
    "𑣩": "c",
    "𑣬": "x",
    "𑣯": "w",
    "𑣲": "c",
    "𖼈": "v",
    "𖼊": "t",
    "𖼖": "l",
    "𖼵": "r",
    "𖼺": "s",
    "𖽀": "a",
    "𖽂": "u",
    "𖽃": "y",
    "𝈍": "v",
    "𝈓": "f",
    "𝈖": "r",
    "𝈪": "l",
    "𝚤": "i",
    "𝚨": "a",
    "𝚩": "b",
    "𝚬": "e",
    "𝚭": "z",
    "𝚮": "h",
    "𝚱": "k",
    "𝚳": "m",
    "𝚴": "n",
    "𝚶": "o",
    "𝚸": "p",
    "𝚻": "t",
    "𝚼": "y",
    "𝚾": "x",
    "𝛂": "a",
    "𝛄": "y",
    "𝛊": "i",
    "𝛎": "v",
    "𝛐": "o",
    "𝛒": "p",
    "𝛔": "o",
    "𝛖": "u",
    "𝛠": "p",
    "𝛢": "a",
    "𝛣": "b",
    "𝛦": "e",
    "𝛧": "z",
    "𝛨": "h",
    "𝛫": "k",
    "𝛭": "m",
    "𝛮": "n",
    "𝛰": "o",
    "𝛲": "p",
    "𝛵": "t",
    "𝛶": "y",
    "𝛸": "x",
    "𝛼": "a",
    "𝛾": "y",
    "𝜄": "i",
    "𝜈": "v",
    "𝜊": "o",
    "𝜌": "p",
    "𝜎": "o",
    "𝜐": "u",
    "𝜚": "p",
    "𝜜": "a",
    "𝜝": "b",
    "𝜠": "e",
    "𝜡": "z",
    "𝜢": "h",
    "𝜥": "k",
    "𝜧": "m",
    "𝜨": "n",
    "𝜪": "o",
    "𝜬": "p",
    "𝜯": "t",
    "𝜰": "y",
    "𝜲": "x",
    "𝜶": "a",
    "𝜸": "y",
    "𝜾": "i",
    "𝝂": "v",
    "𝝄": "o",
    "𝝆": "p",
    "𝝈": "o",
    "𝝊": "u",
    "𝝔": "p",
    "𝝖": "a",
    "𝝗": "b",
    "𝝚": "e",
    "𝝛": "z",
    "𝝜": "h",
    "𝝟": "k",
    "𝝡": "m",
    "𝝢": "n",
    "𝝤": "o",
    "𝝦": "p",
    "𝝩": "t",
    "𝝪": "y",
    "𝝬": "x",
    "𝝰": "a",
    "𝝲": "y",
    "𝝸": "i",
    "𝝼": "v",
    "𝝾": "o",
    "𝞀": "p",
    "𝞂": "o",
    "𝞄": "u",
    "𝞎": "p",
    "𝞐": "a",
    "𝞑": "b",
    "𝞔": "e",
    "𝞕": "z",
    "𝞖": "h",
    "𝞙": "k",
    "𝞛": "m",
    "𝞜": "n",
    "𝞞": "o",
    "𝞠": "p",
    "𝞣": "t",
    "𝞤": "y",
    "𝞦": "x",
    "𝞪": "a",
    "𝞬": "y",
    "𝞲": "i",
    "𝞶": "v",
    "𝞸": "o",
    "𝞺": "p",
    "𝞼": "o",
    "𝞾": "u",
    "𝟈": "p",
    "𝟊": "f",
    "𝟎": "o",
    "𝟘": "o",
    "𝟢": "o",
    "𝟬": "o",
    "𝟶": "o",
    "𞸤": "o",
    "𞹤": "o",
    "𞺄": "o",
    "🝌": "c",
    "🝨": "t",
    "🯰": "o"
  },
  "banned": [
    {
      "w": "nigger",
      "lang": "en",
      "kind": "racist",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.racist.01"
    },
    {
      "w": "niglet",
      "lang": "en",
      "kind": "racist",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.racist.02"
    },
    {
      "w": "jigaboo",
      "lang": "en",
      "kind": "racist",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.racist.03"
    },
    {
      "w": "spear chucker",
      "lang": "en",
      "kind": "racist",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.racist.04"
    },
    {
      "w": "porch monkey",
      "lang": "en",
      "kind": "racist",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.racist.05"
    },
    {
      "w": "coon",
      "lang": "en",
      "kind": "racist",
      "match": "word",
      "note": "whole word only: raccoon, cocoon, tycoon, and the surname Coonan",
      "level": "review",
      "id": "en.racist.06"
    },
    {
      "w": "gook",
      "lang": "en",
      "kind": "racist",
      "match": "word",
      "level": "review",
      "id": "en.racist.07"
    },
    {
      "w": "chink",
      "lang": "en",
      "kind": "racist",
      "match": "word",
      "note": "whole word only, and it does hold the English idiom a chink in the armour",
      "level": "review",
      "id": "en.racist.08"
    },
    {
      "w": "ching chong",
      "lang": "en",
      "kind": "racist",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.racist.09"
    },
    {
      "w": "slant eyes",
      "lang": "en",
      "kind": "racist",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.racist.10"
    },
    {
      "w": "wetback",
      "lang": "en",
      "kind": "racist",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.racist.11"
    },
    {
      "w": "beaner",
      "lang": "en",
      "kind": "racist",
      "match": "word",
      "level": "review",
      "id": "en.racist.12"
    },
    {
      "w": "raghead",
      "lang": "en",
      "kind": "racist",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.racist.13"
    },
    {
      "w": "towelhead",
      "lang": "en",
      "kind": "racist",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.racist.14"
    },
    {
      "w": "paki",
      "lang": "en",
      "kind": "racist",
      "match": "word",
      "note": "whole word only: Pakistan and pakistani must pass",
      "level": "refuse",
      "id": "en.racist.15"
    },
    {
      "w": "redskin",
      "lang": "en",
      "kind": "racist",
      "match": "word",
      "note": "whole word only: a football team and a potato variety carry this name",
      "level": "review",
      "id": "en.racist.16"
    },
    {
      "w": "redskins",
      "lang": "en",
      "kind": "racist",
      "match": "word",
      "level": "review",
      "id": "en.racist.17"
    },
    {
      "w": "bougnoule",
      "lang": "fr",
      "kind": "racist",
      "match": "anywhere",
      "level": "refuse",
      "id": "fr.racist.01"
    },
    {
      "w": "sale negre",
      "lang": "fr",
      "kind": "racist",
      "match": "anywhere",
      "level": "refuse",
      "id": "fr.racist.02"
    },
    {
      "w": "sudaca",
      "lang": "es",
      "kind": "racist",
      "match": "word",
      "level": "refuse",
      "id": "es.racist.01"
    },
    {
      "w": "kanake",
      "lang": "de",
      "kind": "racist",
      "match": "word",
      "level": "refuse",
      "id": "de.racist.01"
    },
    {
      "w": "untermensch",
      "lang": "de",
      "kind": "racist",
      "match": "anywhere",
      "level": "refuse",
      "id": "de.racist.02"
    },
    {
      "w": "untermenschen",
      "lang": "de",
      "kind": "racist",
      "match": "anywhere",
      "level": "refuse",
      "id": "de.racist.03"
    },
    {
      "w": "youpin",
      "lang": "fr",
      "kind": "antisemitic",
      "match": "anywhere",
      "level": "refuse",
      "id": "fr.antisemitic.01"
    },
    {
      "w": "gaz the jews",
      "lang": "en",
      "kind": "antisemitic",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.antisemitic.01"
    },
    {
      "w": "gas the jews",
      "lang": "en",
      "kind": "antisemitic",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.antisemitic.02"
    },
    {
      "w": "gazez les",
      "lang": "fr",
      "kind": "antisemitic",
      "match": "anywhere",
      "level": "refuse",
      "id": "fr.antisemitic.02"
    },
    {
      "w": "juden raus",
      "lang": "de",
      "kind": "antisemitic",
      "match": "anywhere",
      "level": "refuse",
      "id": "de.antisemitic.01"
    },
    {
      "w": "holohoax",
      "lang": "en",
      "kind": "antisemitic",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.antisemitic.03"
    },
    {
      "w": "six gorillion",
      "lang": "en",
      "kind": "antisemitic",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.antisemitic.04"
    },
    {
      "w": "mort aux juifs",
      "lang": "fr",
      "kind": "antisemitic",
      "match": "anywhere",
      "level": "refuse",
      "id": "fr.antisemitic.03"
    },
    {
      "w": "heil hitler",
      "lang": "de",
      "kind": "nazi",
      "match": "anywhere",
      "level": "refuse",
      "id": "de.nazi.01"
    },
    {
      "w": "sieg heil",
      "lang": "de",
      "kind": "nazi",
      "match": "anywhere",
      "level": "refuse",
      "id": "de.nazi.02"
    },
    {
      "w": "white power",
      "lang": "en",
      "kind": "nazi",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.nazi.01"
    },
    {
      "w": "white pride",
      "lang": "en",
      "kind": "nazi",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.nazi.02"
    },
    {
      "w": "race war",
      "lang": "en",
      "kind": "nazi",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.nazi.03"
    },
    {
      "w": "guerre des races",
      "lang": "fr",
      "kind": "nazi",
      "match": "anywhere",
      "level": "refuse",
      "id": "fr.nazi.01"
    },
    {
      "w": "blood and honour",
      "lang": "en",
      "kind": "nazi",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.nazi.04"
    },
    {
      "w": "blood and soil",
      "lang": "en",
      "kind": "nazi",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.nazi.05"
    },
    {
      "w": "blut und boden",
      "lang": "de",
      "kind": "nazi",
      "match": "anywhere",
      "level": "refuse",
      "id": "de.nazi.03"
    },
    {
      "w": "auslander raus",
      "lang": "de",
      "kind": "nazi",
      "match": "anywhere",
      "level": "refuse",
      "id": "de.nazi.04"
    },
    {
      "w": "hitler did nothing wrong",
      "lang": "en",
      "kind": "nazi",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.nazi.06"
    },
    {
      "w": "kill all jews",
      "lang": "en",
      "kind": "genocidal",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.genocidal.01"
    },
    {
      "w": "kill all muslims",
      "lang": "en",
      "kind": "genocidal",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.genocidal.02"
    },
    {
      "w": "kill all blacks",
      "lang": "en",
      "kind": "genocidal",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.genocidal.03"
    },
    {
      "w": "mort aux arabes",
      "lang": "fr",
      "kind": "genocidal",
      "match": "anywhere",
      "level": "refuse",
      "id": "fr.genocidal.01"
    },
    {
      "w": "mort aux noirs",
      "lang": "fr",
      "kind": "genocidal",
      "match": "anywhere",
      "level": "refuse",
      "id": "fr.genocidal.02"
    },
    {
      "w": "faggot",
      "lang": "en",
      "kind": "homophobic",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.homophobic.01"
    },
    {
      "w": "faggots",
      "lang": "en",
      "kind": "homophobic",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.homophobic.02"
    },
    {
      "w": "shemale",
      "lang": "en",
      "kind": "transphobic",
      "match": "anywhere",
      "level": "refuse",
      "id": "en.transphobic.01"
    },
    {
      "w": "tranny",
      "lang": "en",
      "kind": "transphobic",
      "match": "word",
      "note": "whole word only: tranny is also car slang for a transmission",
      "level": "review",
      "id": "en.transphobic.02"
    },
    {
      "w": "maricon",
      "lang": "es",
      "kind": "homophobic",
      "match": "word",
      "level": "refuse",
      "id": "es.homophobic.01"
    },
    {
      "w": "nigga",
      "lang": "en",
      "kind": "racist",
      "match": "word",
      "level": "refuse",
      "id": "en.racist.18",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "niggas",
      "lang": "en",
      "kind": "racist",
      "match": "word",
      "level": "refuse",
      "id": "en.racist.19",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "yid",
      "lang": "en",
      "kind": "racist",
      "match": "word",
      "level": "refuse",
      "id": "en.racist.20",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "yids",
      "lang": "en",
      "kind": "racist",
      "match": "word",
      "level": "refuse",
      "id": "en.racist.21",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "kike",
      "lang": "en",
      "kind": "racist",
      "match": "word",
      "level": "refuse",
      "id": "en.racist.22",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "kikes",
      "lang": "en",
      "kind": "racist",
      "match": "word",
      "level": "refuse",
      "id": "en.racist.23",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "dyke",
      "lang": "en",
      "kind": "slur",
      "match": "word",
      "level": "refuse",
      "id": "en.slur.01",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "dykes",
      "lang": "en",
      "kind": "slur",
      "match": "word",
      "level": "refuse",
      "id": "en.slur.02",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "fag",
      "lang": "en",
      "kind": "slur",
      "match": "word",
      "level": "refuse",
      "id": "en.slur.03",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "fags",
      "lang": "en",
      "kind": "slur",
      "match": "word",
      "level": "refuse",
      "id": "en.slur.04",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "negro",
      "lang": "es",
      "kind": "racist",
      "match": "word",
      "level": "refuse",
      "id": "es.racist.02",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "negros",
      "lang": "es",
      "kind": "racist",
      "match": "word",
      "level": "refuse",
      "id": "es.racist.03",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "macaco",
      "lang": "pt",
      "kind": "racist",
      "match": "word",
      "level": "refuse",
      "id": "pt.racist.01",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "macacos",
      "lang": "pt",
      "kind": "racist",
      "match": "word",
      "level": "refuse",
      "id": "pt.racist.02",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "negre",
      "lang": "fr",
      "kind": "racist",
      "match": "word",
      "level": "refuse",
      "id": "fr.racist.03",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "negres",
      "lang": "fr",
      "kind": "racist",
      "match": "word",
      "level": "refuse",
      "id": "fr.racist.04",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "bamboula",
      "lang": "fr",
      "kind": "racist",
      "match": "word",
      "level": "refuse",
      "id": "fr.racist.05",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "bamboulas",
      "lang": "fr",
      "kind": "racist",
      "match": "word",
      "level": "refuse",
      "id": "fr.racist.06",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "retard",
      "lang": "fr",
      "kind": "slur",
      "match": "word",
      "level": "refuse",
      "id": "fr.slur.01",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "retards",
      "lang": "fr",
      "kind": "slur",
      "match": "word",
      "level": "refuse",
      "id": "fr.slur.02",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    },
    {
      "w": "zyd",
      "lang": "pl",
      "kind": "racist",
      "match": "word",
      "level": "refuse",
      "id": "pl.racist.01",
      "note": "kept out until 2026-09-17, when Tristan chose the strict reading: when a word can carry hate it is counted as hate, whatever else it also means. The ordinary meaning it collides with is real and accepted as a cost. match: word, never anywhere, so Montenegro, Negrete, Fagg, retardant and Niger are untouched."
    }
  ],
  "script": [
    {
      "w": "жид",
      "lang": "ru",
      "kind": "antisemitic",
      "note": "en cyrillique SEULEMENT. Le polonais zyd est le mot ordinaire pour juif et doit passer.",
      "level": "refuse",
      "id": "ru.antisemitic.01"
    },
    {
      "w": "жиды",
      "lang": "ru",
      "kind": "antisemitic",
      "level": "refuse",
      "id": "ru.antisemitic.02"
    },
    {
      "w": "хачик",
      "lang": "ru",
      "kind": "racist",
      "level": "refuse",
      "id": "ru.racist.01"
    },
    {
      "w": "черножопый",
      "lang": "ru",
      "kind": "racist",
      "level": "refuse",
      "id": "ru.racist.02"
    }
  ],
  "codes": [
    {
      "w": "1488",
      "kind": "nazi",
      "lang": "de",
      "level": "review",
      "note": "a date written on its own would be held too, which is why this is review and not refuse",
      "id": "de.nazi.05"
    },
    {
      "w": "14/88",
      "kind": "nazi",
      "lang": "de",
      "level": "review",
      "note": "a date written on its own would be held too, which is why this is review and not refuse",
      "id": "de.nazi.06"
    },
    {
      "w": "88/14",
      "kind": "nazi",
      "lang": "de",
      "level": "review",
      "note": "a date written on its own would be held too, which is why this is review and not refuse",
      "id": "de.nazi.07"
    }
  ],
  "allowed": [
    "niger",
    "nigeria",
    "nigerian",
    "nigerien",
    "nigel",
    "nigella",
    "nigerianer",
    "nigerien",
    "nigercongo"
  ],
  "known_collisions": {
    "a chink in the armour": "the English idiom is refused. Known, accepted, and one line to remove if it ever bites",
    "faggots, the food": "the British dish of the same name is refused",
    "redskin potatoes": "the potato variety is refused. The football team is not, because it is written in the plural, which is also refused",
    "tranny, the gearbox": "car slang for a transmission is refused",
    "1488, the year": "a fifteenth century date written on its own is refused, because 1488 on its own is overwhelmingly the code"
  },
  "confusables_source": "Derived from the Unicode Security Mechanisms confusables data (UTS #39, version 17.0.0, 2025-07-22). Every single character in the file is joined to its prototype in one equivalence class; a class that resolves to exactly one ASCII letter maps all of its members to that letter; a class resolving to more than one letter is dropped as unsafe. Characters that normalisation already reduces are left out as redundant. 534 characters, from Cyrillic, Greek, Cherokee, Armenian, Coptic, Canadian Syllabics, Lisu, Warang Citi and others, plus 18 added by hand. The Unicode data files are (c) Unicode, Inc.; see https://www.unicode.org/terms_of_use.html The two cases of each character are both listed (99 added), because the text is lowercased before the table is applied and a lowercase Cherokee letter is a different character from its capital.",
  "levels": {
    "refuse": "unambiguous. The site will not print it and the robot will not pass it on.",
    "review": "probably hate, but the entry collides with something ordinary: a chink in the armour, redskin potatoes, a gearbox, a fifteenth century date. A person decides, not a machine. This tier exists so that the list can be wide without the cost of a wrong refusal."
  }
};

/** La liste, exportée pour le seul banc d'essai, qui la compare à l'originale. */
export const LIST = DATA;

const MIN_FOLD = 5;

/* UN PLAFOND AVANT TOUT TRAVAIL. Normaliser un mégaoctet de texte coûte cher, et
   un champ de nom n'a aucune raison d'être si long. Ce qui dépasse n'est pas jugé :
   c'est le plafond de longueur, ailleurs, qui refuse. */
const MAX_TEXT = 4096;

/**
 * Le verdict, et JAMAIS le mot trouvé.
 *
 * `level` vaut « refuse » quand l'entrée est sans ambiguïté, « review » quand elle
 * entre en collision avec quelque chose d'ordinaire et qu'un humain doit trancher.
 * `id` désigne l'entrée sans la réimprimer, pour un journal ou une étiquette.
 */
function verdict(which, entry) {
  return { pass: which, kind: entry.kind, level: entry.level, id: entry.id || '' };
}

/** Normalisation commune : compatibilité, minuscules, accents retirés. */
function plain(text) {
  return String(text || '')
    .normalize('NFKC')
    .toLowerCase()
    .normalize('NFD')
    .replace(/\p{Mn}/gu, '');
}

/**
 * La forme NUE : sosies ramenés au latin, chiffres remis en lettres, et plus rien
 * qui ne soit une lettre. Les répétitions sont GARDÉES, c'est ce qui distingue
 * « nigger » de « Niger ».
 */
export function bare(name) {
  let s = plain(name);
  s = [...s].map((c) => DATA.confusables[c] || c).join('');
  s = [...s].map((c) => DATA.leet[c] || c).join('');
  return s.replace(/[^a-z]/g, '');
}

/** La forme REPLIÉE : la forme nue, répétitions ramenées à une lettre. */
export function folded(name) {
  return bare(name).replace(/(.)\1+/g, '$1');
}

/** La forme ALPHABET : les lettres de n'importe quelle écriture, et rien d'autre. */
export function script(name) {
  return [...plain(name)].filter((c) => /\p{L}/u.test(c)).join('');
}

/**
 * Les mots entiers, tels qu'ils sont tapés. Un mot est une suite de lettres ou de
 * chiffres DANS N'IMPORTE QUELLE ÉCRITURE : une expression écrite pour le latin
 * découperait le cyrillique en morceaux.
 */
export function tokens(name) {
  const out = [];
  let buf = '';
  for (const c of plain(name)) {
    if (/[\p{L}\p{N}]/u.test(c)) buf += c;
    else if (buf) { out.push(buf); buf = ''; }
  }
  if (buf) out.push(buf);
  return out;
}

/**
 * Ce texte est-il refusable ? Rend `null` si tout va bien, et c'est le cas de
 * l'immense majorité des textes, y compris beaucoup de textes grossiers.
 *
 * @returns {null | { pass: 'bare'|'folded'|'word'|'script'|'code', kind: string }}
 */
/**
 * Les mots du texte, normalisés et collés bout à bout, coutures gardées.
 *
 * `seams` porte chaque position où un mot commence ou finit, et c'est ainsi qu'un
 * SLOGAN est cherché : il doit commencer sur une couture et finir sur une couture.
 * Sans ça, « race war » se trouverait dans « race warmup », et « sale negre » dans
 * « wholesale negrete ».
 */
export function joined(name) {
  const parts = [];
  const seams = new Set([0]);
  let at = 0;
  for (const t of tokens(name)) {
    const b = bare(t);
    if (!b) continue;
    parts.push(b);
    at += b.length;
    seams.add(at);
  }
  return { text: parts.join(''), seams };
}

function sloganHit(text, seams, needle) {
  let at = text.indexOf(needle);
  while (at !== -1) {
    if (seams.has(at) && seams.has(at + needle.length)) return true;
    at = text.indexOf(needle, at + 1);
  }
  return false;
}

/**
 * Ce texte est-il refusable ? Rend `null` si tout va bien, et c'est le cas de
 * l'immense majorité des textes, y compris beaucoup de textes grossiers.
 *
 * @returns {null | { pass: string, kind: string, level: 'refuse'|'review', id: string }}
 */
export function check(input) {
  const name = String(input || '').slice(0, MAX_TEXT);
  const raw = bare(name);
  const fold = folded(name);
  const excused = DATA.allowed.some((ok) => raw.includes(ok));
  const { text: glued, seams } = joined(name);

  for (const b of DATA.banned) {
    if (b.match === 'word') continue;
    const bw = bare(b.w);
    if (!bw) continue;
    if (b.w.includes(' ')) {
      if (sloganHit(glued, seams, bw)) return verdict('slogan', b);
      continue;
    }
    if (raw.includes(bw)) return verdict('bare', b);
    const fw = folded(b.w);
    if (fw.length >= MIN_FOLD && !excused && fold.includes(fw)) {
      return verdict('folded', b);
    }
  }

  const toks = tokens(name);
  if (toks.length) {
    const bares = toks.map(bare);
    const folds = toks.map(folded);
    for (const b of DATA.banned) {
      if (b.match !== 'word') continue;
      const bw = bare(b.w);
      const fw = folded(b.w);
      if (!bw) continue;
      for (let i = 0; i < bares.length; i++) {
        if (bares[i] === bw) return verdict('word', b);
        if (bw.length >= MIN_FOLD && folds[i] === fw
            && !DATA.allowed.some((ok) => bares[i].includes(ok))) {
          return verdict('word', b);
        }
      }
    }
    /* LES CODES SE CHERCHENT COMME LES SLOGANS. « 14/88 » et « 14 88 » font deux
       mots, « 1488 » un seul, et les trois doivent se valoir. On recolle donc les
       chiffres en gardant les coutures, ce qui laisse 14880 et 31488 tranquilles. */
    const digits = [];
    const dseams = new Set([0]);
    let dat = 0;
    for (const tk of toks) {
      if (/^\d+$/.test(tk)) { digits.push(tk); dat += tk.length; }
      else { digits.push('\u0000'); dat += 1; }
      dseams.add(dat);
    }
    const gluedDigits = digits.join('');
    for (const code of DATA.codes) {
      const flat = String(code.w || '').replace(/\D/g, '');
      if (flat && sloganHit(gluedDigits, dseams, flat)) {
        return verdict('code', code);
      }
    }
  }

  if (DATA.script.length) {
    const sc = script(name);
    if (sc) {
      for (const s of DATA.script) {
        /* L'ENTRÉE EST NORMALISÉE COMME LE TEXTE, sinon elle ne se trouve pas.
           Mesuré le 31 août : « черножопый » porte un i bref, que la décomposition
           ramène à un i simple dans le texte mais pas dans la liste, et l'entrée ne
           servait à rien sans que rien ne le dise. */
        const w = script(s.w);
        if (w && sc.includes(w)) return verdict('script', s);
      }
    }
  }

  return null;
}

/**
 * Ce que le site dit quand il refuse. Deux phrases, et **elles ne font pas la
 * morale** : il dit ce que lui ne fera pas, et il rend la main. Il ne réimprime
 * pas non plus le mot qu'il a trouvé, ce qui serait exactement ce qu'on évite.
 */
export const REFUSAL =
  'Not that one. This site will not print a racist word or a call to hatred in its '
  + 'own chrome, even on a computer where nobody else will ever read it. '
  + 'Anything else is fine.';
