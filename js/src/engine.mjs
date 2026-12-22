// slurguard engine. Entry points: index.mjs (all languages), lite.mjs (core only).
// slurguard: keeps slurs out of usernames and short public text, sees through
// disguised letters, and holds a name it is unsure of for a person instead of refusing it.
// MIT licence. Zero dependencies. The Python port (python/slurguard) gives the same
// verdict on every case of the shared test table and of the public bench.


// mask: show the text with the words hidden (text mode only; a name cannot be shown half-hidden, so
// a mask rule refuses it in name mode)
const RANK = Object.freeze(Object.assign(Object.create(null), { allow: 0, mask: 1, review: 2, refuse: 3 }));
// the actions a setting other than a category rule may take (ambiguous, evasive, phraseDoubt)
const isAction3 = (a) => a === 'allow' || a === 'review' || a === 'refuse';
import { compilePhrases, layout, phraseMatches, exclamations, MAX_PHRASE_WORDS } from './phrases.mjs';

const own = (o, k) => o != null && Object.prototype.hasOwnProperty.call(o, k);
const MATCH_KINDS = new Set(['anywhere', 'word', 'phrase', 'script', 'code', 'symbol', 'echo']);
const MAX_INPUT = 4096;         // code points; past this only the beginning is judged
const MAX_CENSOR = 65536;       // characters censor() accepts in one call
const CENSOR_WINDOW = 64;       // characters read on each side of a cut between two pieces in censor()
const MIN_ANYWHERE = 5;         // below this, a run of letters hides in too many words
// A short hate word glued to a usual word (kikekiller, kikeking) is refused, not held, when the
// entry is hand-written in the core (not a word a project added), without any doubt and of the gravest level: the doubt that holds short
// glued words is a collision inside an ordinary word, and such an entry has none.
function gluedSure(v, c) {
  const e = c.entry;
  return v.tag === 'glued-words' && !v.pair && HATE_CODE.has(e.category) && (e.severity ?? 4) >= 4 &&
    !e.ambiguous && !e.requires_locale && !e.polysemous && !e.ordinary_in && !e.foreign_doubt &&
    !/^(wikt|veille|native|custom)\./.test(String(c.id));
}
const MAX_VARIANTS = 8;         // leetspeak readings tried per word
const MIN_GLUED_PHRASE = 9;      // a slogan this long is sought inside words too
const MAX_HITS_PER_ENTRY = 32;  // occurrences of one entry worth reporting
const TYPO_MIN = 6;              // letters; a typo is only forgiven in a slur this long or longer
const LONG_TOKEN = 64;           // letters; past this a word gets one reading only

const VOWELS = /[aeiouy]/;
const SCRIPT_NAMES = ['latin', 'cyrillic', 'greek', 'armenian', 'cherokee'];

// Unicode, as frozen in the data (tools/unicode_table.mjs): letters, numbers, marks, invisible
// characters, scripts and normalisation are read from the same table in both engines, never from
// the runtime, whose Unicode version differs (Python 3.9 knows Unicode 13, Node 22 Unicode 16).
function inRanges(cp, r) {
  let lo = 0, hi = r.length - 1;
  while (lo <= hi) {
    const m = (lo + hi) >> 1;
    if (cp < r[m][0]) hi = m - 1; else if (cp > r[m][1]) lo = m + 1; else return true;
  }
  return false;
}
let U = null;   // the frozen table of the data being compiled
const cpOf = (ch) => ch.codePointAt(0);
const isL = (ch) => inRanges(cpOf(ch), U.L);
const isN = (ch) => inRanges(cpOf(ch), U.N);
const isM = (ch) => inRanges(cpOf(ch), U.M);
const isLN = (ch) => isL(ch) || isN(ch);
const fold1 = (ch) => U.map[ch] ?? ch;                 // NFKC, lowercase, NFD of one character
const folded = (s) => { let o = ''; for (const ch of s) o += fold1(ch); return o; };
function digitValue(cp) {
  const z = U.digits;
  let lo = 0, hi = z.length - 1;
  while (lo <= hi) {
    const m = (lo + hi) >> 1;
    if (cp < z[m]) hi = m - 1; else if (cp > z[m] + 9) lo = m + 1; else return cp - z[m];
  }
  return -1;
}

// ------------------------------------------------------------------ compiling

function compileData(data) {
  U = data.unicode;
  return {
    data,
    conf: new Map(Object.entries(data.confusables)),
    fold: new Map(Object.entries(data.fold)),
    leet: new Map(Object.entries(data.leet)),
    spelled: new Map(Object.entries(data.spelled ?? {})),
    flipped: new Set([...data.flipped]),
    upside: new Map(Object.entries(data.upside_down ?? {})),
    combining: new Map(Object.entries(data.combining_letters ?? {})),
    masks: new Set([...data.masks]),
    whole: data.whole_script ?? { rough: {}, translit: {}, keyboard: {} },
    // letters drawn with several symbols, longest first, grouped by their first symbol
    sequences: (() => {
      const m = new Map();
      for (const k of Object.keys(data.sequences ?? {}).sort((a, b) => b.length - a.length)) {
        if (!m.has(k[0])) m.set(k[0], []);
        m.get(k[0]).push([k, data.sequences[k]]);
      }
      return m;
    })(),
    glue: [...(data.glue ?? [])].sort((a, b) => b.length - a.length),
    glueEnd: [...(data.glue_end ?? [])].sort((a, b) => b.length - a.length),
    pict: data.pictographic ?? [],
    il: new Map(Object.entries(data.il_like ?? {})),
    twin: data.latin_to_cyrillic ?? {},
    sfold: new Map(Object.entries(data.script_fold ?? {})),
    silent: new Set(data.silent ?? []),
    styledMap: new Map(Object.entries(data.styled ?? {})),
    invisibleExtra: new Set(data.invisible_extra),
    flags: new Set(data.flags ?? []),
    breaks: new Set([...(data.edge_breaks ?? '')]),
    // sentence rules (threats...), read in text mode only: see phrases.mjs
    phrases: compilePhrases(data.phrases),
    guess: compileGuess(data.guess),
    memo: new Map(),
  };
}


// Is this code point an emoji (Extended_Pictographic)? From the frozen table in the data.
function isPict(cp, t) {
  let lo = 0, hi = t.pict.length - 1;
  while (lo <= hi) {
    const m = (lo + hi) >> 1, [a, b] = t.pict[m];
    if (cp < a) hi = m - 1; else if (cp > b) lo = m + 1; else return true;
  }
  return false;
}

function isInvisible(cp, ch, t) {
  // format characters, fillers, variation selectors, and control characters other than tab and
  // line breaks (a backspace shown by some screens erases the letter before it)
  return inRanges(cp, U.Cf) || t.invisibleExtra.has(cp) ||
    (cp >= 0xFE00 && cp <= 0xFE0F) || (cp >= 0xE0100 && cp <= 0xE01EF) ||
    (inRanges(cp, U.Cc) && cp !== 9 && cp !== 10 && cp !== 13);
}

// A spelling as written, accents kept, with only the disguise undone: compatibility forms
// (fullwidth, mathematical letters), lookalikes from another script, invisible characters and
// separators. "pédé" written in fullwidth or as "p.é.d.é" is still written exactly; "pede" is not.
function exactForm(s, t) {
  let out = '';
  for (const d of folded(s)) {
    const cp = d.codePointAt(0);
    if (isM(d)) { out += d; continue; }
    if (isInvisible(cp, d, t) || !isLN(d)) continue;
    out += isL(d) && scriptOf(d) !== 'latin' ? (t.conf.get(d) ?? d) : d;
  }
  return out.normalize('NFC');
}

// What one character becomes, computed once per code point and remembered.
function charInfo(cp, ch, t) {
  let info = t.memo.get(cp);
  if (info) return info;
  if (t.silent.has(cp)) info = { invisible: true, emoji: true, out: [] };   // the Arabic tatweel: a stretch, not a letter
  else if (isInvisible(cp, ch, t)) info = { invisible: true, out: [] };
  // an emoji between letters is skipped like a separator that is not there ("pine🔥apple"),
  // without counting as a hidden character: emoji in names are ordinary
  else if (isPict(cp, t) && !t.conf.has(ch) && !t.leet.has(ch) && ![...fold1(ch)].some(isLN)) info = { invisible: true, emoji: true, out: [] };
  else {
    let compat = fold1(ch);
    if (compat.length === 3 && compat[0] === '(' && compat[2] === ')' && isL(compat[1])) compat = compat[1];   // ⒜ is a letter in parentheses
    const out = [];
    // a lookalike is recognised as typed, before any folding: the Greek capital Ν looks like N,
    // its small form ν like v; the lunate sigma ϲ looks like c, its compatibility form ς does not
    const direct = cp > 0x7F ? t.conf.get(ch) : undefined;
    const parts = direct !== undefined
      ? [[[...compat].find((d) => !isM(d)) ?? ch, direct.toLowerCase(), false]]
      : [...compat].map((d) => [d, null, false]);
    const st = t.styledMap.get(ch);
    for (const [d, given] of parts) {
      // a small letter drawn above the previous one (U+0363 to U+036F): a letter, or a decoration
      // (zalgo uses them); read both ways, see readings()
      const above = t.combining.get(d);
      if (!given && !above && (isM(d) || isInvisible(d.codePointAt(0), d, t))) continue;   // nothing invisible survives normalisation
      let mapped = given ?? above ?? t.conf.get(d) ?? t.fold.get(d);
      if (mapped === undefined) {
        const v = digitValue(d.codePointAt(0));
        mapped = v >= 0 && !(d >= '0' && d <= '9') ? String(v) : d;   // ٣ and ३ are 3
      }
      for (const c of mapped) {
        out.push({
          c, s: t.sfold.get(d) ?? AR_SPELL[d] ?? d, sf: t.sfold.has(d), flipped: t.flipped.has(d),
          az: c >= 'a' && c <= 'z', L: isL(c), D: isN(c), d09: c >= '0' && c <= '9',
          SL: isL(d), sym: t.leet.has(c) || t.masks.has(c) || !!st, mask: t.masks.has(c), leet: t.leet.has(c),
          script: isL(d) ? scriptOf(d) : null,
          // a capital I (or a lookalike of it) is drawn like a small l; a letter that a fancy-text
          // font uses for another letter (ƚ is an l with a bar, and a t in a font) reads both ways
          alt: t.il.get(ch) ?? (st && c >= 'a' && c <= 'z' && [...st[0]].some((l) => l !== c) ? [c, ...[...st[0]].filter((l) => l !== c)] : null),
          above: !!above,
          // letters of the fancy-text fonts that copy-paste sites offer (卩 for p, ᑎ for n, ₱ for p)
          st: st ?? null,
          // a symbol that holds letters (™, ©): at the edge of a word, also read as a break
          brk: t.breaks.has(ch),
        });
      }
    }
    info = { invisible: false, styled: inRanges(cp, U.K) && isL(ch), out, pict: isPict(cp, t) };
  }
  if (t.memo.size < 50000) t.memo.set(cp, info);
  return info;
}

// One item per character the matcher sees, each remembering where it came from in
// the original text, so that a verdict can point at the exact span.
// The budget is counted on what is seen: invisible characters and marks cost nothing toward
// maxLength (4,096 of them before a slur once pushed it out of reach), while the raw work stays
// bounded (16 code points read per visible one at most). When the text goes past the budget, the
// result says so (reason "truncated").
const FLAG = Object.freeze({ invisible: true, emoji: true, out: [] });
const isRI = (cp) => cp >= 0x1F1E6 && cp <= 0x1F1FF;
// The two letters of a pair of regional indicators, "FR" for the flag of France
const riPair = (a, b) => String.fromCharCode(a - 0x1F1E6 + 65, b - 0x1F1E6 + 65);

function stream(text, t, max = MAX_INPUT, flagLetters = false) {
  const out = [];
  let i = 0, raw = 0, visible = 0, hidden = false, styled = false, rtl = false, truncated = false;
  let lastEmoji = false, control = false;
  // regional indicators pair up from the start of their run; a pair that spells a country code is
  // shown as a flag, an emoji, unless flagLetters asks for the letters (see flagRuns)
  let ri = 0, flagNext = false;
  const rawMax = 16 * max;
  for (const ch of text) {
    if (raw++ >= rawMax) { truncated = true; break; }
    const end = i + ch.length;
    const cp = ch.codePointAt(0);
    // a right-to-left override shows the letters after it backwards: stored "god", displayed "dog"
    if (cp === 0x202E) rtl = true;
    else if (cp === 0x202C || cp === 0x202D || cp === 0x202A || cp === 0x2069 || ch === '\n') rtl = false;
    let info;
    if (isRI(cp)) {
      if (flagNext) { info = FLAG; flagNext = false; }
      else if (ri % 2 === 0 && !flagLetters && isRI(text.codePointAt(end) ?? 0) && t.flags.has(riPair(cp, text.codePointAt(end)))) { info = FLAG; flagNext = true; }
      else info = charInfo(cp, ch, t);
      ri++;
    } else { ri = 0; flagNext = false; info = charInfo(cp, ch, t); }
    if (cp < 0x20 ? cp !== 9 && cp !== 10 && cp !== 13 : cp >= 0x7F && cp <= 0x9F) control = true;
    if (info.invisible) {
      // joiners that a script needs (Persian, Indic) or that build an emoji are not a disguise
      const prev = out[out.length - 1];
      const needed = (cp === 0x200C || cp === 0x200D) && (lastEmoji || (!!prev && prev.SL && prev.script !== 'latin' && prev.j === i));
      if (!info.emoji && !needed) hidden = true;
      lastEmoji = !!info.emoji || (lastEmoji && (cp === 0x200D || (cp >= 0xFE00 && cp <= 0xFE0F)));
      i = end;
      continue;
    }
    lastEmoji = !!info.pict;      // an emoji read as a letter (⭕): its joiners and selectors are not hidden
    if (info.out.length) {
      if (visible >= max || out.length >= 4 * max) { truncated = true; break; }
      visible++;
    }
    if (info.styled) styled = true;
    for (const o of info.out) {
      out.push({ c: o.c, s: o.s, flipped: o.flipped, az: o.az, L: o.L, D: o.D, d09: o.d09, SL: o.SL, sym: o.sym,
        mask: o.mask, leet: o.leet, script: o.script, alt: o.alt, above: o.above, st: o.st, sf: o.sf, brk: o.brk, i, j: end, afterHidden: hidden, rtl });
      hidden = false;
    }
    i = end;
  }
  return { items: out, styled, truncated, control };
}

function tokenize(items) {
  const tokens = [];
  let cur = null;
  for (let k = 0; k < items.length; k++) {
    const x = items[k];
    let joins = x.L || x.D;
    if (!joins && x.sym) {
      const nx = items[k + 1];
      // a symbol joins the word it is part of: before a letter, or after one ("turtl€")
      joins = (!!nx && (nx.L || nx.D || nx.sym)) || (!!cur && (x.leet || x.mask || !!x.st));
    }
    if (joins) {
      if (!cur) { cur = { from: k, to: k + 1, hiddenInside: false }; tokens.push(cur); }
      else { cur.to = k + 1; if (x.afterHidden) cur.hiddenInside = true; }
    } else cur = null;
  }
  return tokens;
}

// The readings of a run of stream items: every leetspeak choice, letters a to z only,
// masks kept as '*'. Each reading keeps, for each of its letters, the stream index.
// In a word already disguised by two symbols or more (tv|2t1€), a v is read as a u too and an l as
// an i: on plain words these readings held or refused real surnames (Bloch, Villagran), measured on
// 21 December 2026, and a real name hardly ever carries two leetspeak symbols
const SYM_ALT = Object.freeze(Object.assign(Object.create(null), { v: ['v', 'u'], l: ['l', 'i'] }));

function readings(items, from, to, t, maxVariants = MAX_VARIANTS, withAbove = false, numbersToo = false) {
  let acc = [{ s: '', at: [] }];
  let forced = false;
  // two digits or more at the start or the end of a word are a number, read as digits, not as
  // letters: a birth year (john1982, 1982) was read as letters and collided with an entry
  let lead = from, tail = to;
  while (lead < to && items[lead].d09) lead++;
  while (tail > from && items[tail - 1].d09) tail--;
  if (lead - from < 2 || numbersToo) lead = from;
  if (to - tail < 2 || numbersToo) tail = to;
  let nsym = 0;
  for (let k = lead; k < tail; k++) if (!items[k].az && (items[k].leet || items[k].mask)) nsym++;
  const symAlt = nsym >= 2 ? SYM_ALT : null;
  for (let k = from; k < to; k++) {
    const x = items[k];
    if (k < lead || k >= tail) { for (const a of acc) { a.s += x.c; a.at.push(k); } continue; }
    if (x.above && !withAbove) continue;              // a small letter above: decoration unless asked
    let opts;
    if (x.az && !x.alt && !symAlt?.[x.c]) { for (const a of acc) { a.s += x.c; a.at.push(k); } continue; }
    if (x.alt) opts = x.alt;
    else if (x.az) opts = symAlt[x.c];
    else if (x.mask) opts = ['*'];
    else if (x.leet) opts = t.leet.get(x.c);
    else continue;                                   // other scripts, other digits: not latin letters
    if (opts.length === 1 || acc.length * opts.length > maxVariants) {
      if (opts.length > 1) forced = true;
      for (const a of acc) { a.s += opts[0]; a.at.push(k); }
      continue;
    }
    const next = [];
    // an empty option (an emoji that stands for a letter, also read as nothing) adds no letter
    for (const a of acc) for (const o of opts) next.push({ s: a.s + o, at: o ? [...a.at, k] : a.at.slice() });
    acc = next;
  }
  // past the cap every further ambiguous character took its first value (i): one more reading
  // takes the last value everywhere (l), so three capital I in front cannot hide an l
  if (forced && maxVariants > 1) {
    const last = { s: '', at: [] };
    for (let k = from; k < to; k++) {
      const x = items[k];
      if (k < lead || k >= tail) { last.s += x.c; last.at.push(k); continue; }
      if (x.above && !withAbove) continue;
      const opts = x.az && !x.alt ? symAlt?.[x.c] ?? [x.c] : x.alt ? x.alt : x.mask ? ['*'] : x.leet ? t.leet.get(x.c) : null;
      if (!opts) continue;
      const o = opts[opts.length - 1];
      if (o) { last.s += o; last.at.push(k); }
    }
    acc.push(last);
  }
  return acc;
}

function trimmed(items, tok) {
  let a = tok.from, b = tok.to;
  const edge = (x) => !x.L || x.mask || x.brk;
  while (a < b && edge(items[a])) a++;
  while (b > a && edge(items[b - 1])) b--;
  return a === tok.from && b === tok.to ? null : { from: a, to: b };
}

// Runs of three or more of one letter cut down to `keep`; doubles are left alone,
// so the surname Fagg never turns into anything.
function squeeze(r, keep) {
  let s = '';
  const at = [];
  for (let k = 0; k < r.s.length;) {
    let e = k;
    while (e < r.s.length && r.s[e] === r.s[k]) e++;
    const n = e - k >= 3 ? keep : e - k;
    for (let q = 0; q < n; q++) { s += r.s[k]; at.push(r.at[k + q]); }
    k = e;
  }
  return { s, at, sq: true };
}

// Runs of one letter collapsed: "niiiggger" becomes "niger". Each letter remembers where
// its run starts (at) and ends (ends), so an exception is judged on the letters it covers.
function foldRuns(r) {
  let s = '';
  const at = [], ends = [];
  for (let k = 0; k < r.s.length; k++) {
    if (k > 0 && r.s[k] === r.s[k - 1]) { ends[ends.length - 1] = r.at[k]; continue; }
    s += r.s[k]; at.push(r.at[k]); ends.push(r.at[k]);
  }
  return { s, at, ends };
}

// The strings one letter shorter: "turtle" gives "urtle", "trtle"... Two words one letter apart
// (a letter added, removed, changed, or two swapped) share one of these.
function deletions(s) {
  const out = new Set();
  for (let k = 0; k < s.length; k++) out.add(s.slice(0, k) + s.slice(k + 1));
  return out;
}
function oneOff(a, b) {
  if (a === b) return false;
  if (Math.abs(a.length - b.length) > 1) return false;
  if (a.length === b.length) {
    const d = [];
    for (let k = 0; k < a.length; k++) if (a[k] !== b[k]) { d.push(k); if (d.length > 2) return false; }
    return d.length === 1 || (d.length === 2 && d[1] === d[0] + 1 && a[d[0]] === b[d[1]] && a[d[1]] === b[d[0]]);
  }
  const [s, l] = a.length < b.length ? [a, b] : [b, a];
  for (let k = 0; k < l.length; k++) if (l.slice(0, k) + l.slice(k + 1) === s) return true;
  return false;
}

function scriptOf(ch) {
  const cp = cpOf(ch);
  for (const name of SCRIPT_NAMES) if (inRanges(cp, U.scripts[name])) return name;
  return 'other';
}

// where the words of a phrase entry meet, counted in letters of its bare form; null when the words
// read alone do not add up to the whole
function phraseCuts(c, t) {
  if (c.cuts !== undefined) return c.cuts;
  const words = c.term.trim().split(/\s+/);
  const cuts = [];
  let n = 0;
  for (const w of words.slice(0, -1)) { n += bareTerm(w, t).length; cuts.push(n); }
  n += bareTerm(words[words.length - 1], t).length;
  c.cuts = words.length > 1 && n === c.bare.length && cuts.every((k) => k > 0 && k < n) ? cuts : null;
  return c.cuts;
}

function bareTerm(term, t) {
  const st = stream(term, t).items;
  const r = readings(st, 0, st.length, t)[0];
  return r.s.replace(/\*/g, '');
}

// Arabic letters that chat writes either way: ة as ه, every alef as ا, ى as ي, ؤ as و, ئ as ي
// ("عاهره" for "عاهرة"). Both the text and the entries are read this way, one letter for one.
const AR_SPELL = { '\u0629': '\u0647', '\u0623': '\u0627', '\u0625': '\u0627', '\u0622': '\u0627', '\u0671': '\u0627',
  '\u0649': '\u064a', '\u0624': '\u0648', '\u0626': '\u064a' };
// The article and the little words Arabic glues in front of a noun (ال "the", وال "and the", بال
// "with the", فال, كال, لل "for the"): a word found right after one of them starts a word.
const AR_PROCLITICS = ['\u0648\u0627\u0644', '\u0628\u0627\u0644', '\u0641\u0627\u0644', '\u0643\u0627\u0644', '\u0644\u0644', '\u0627\u0644'];
const AR_ONLY = /^[\u0621-\u064a]+$/;
// Hebrew glues "and", "the", "in", "to", "from", "that", "as" (ו ה ב ל מ ש כ) in front of a word
// ("והזונה", "and the whore"): the word starts after them. Two only after "and" or "that"; before a word
// of three letters only "the" (מזין is "nourishing", not מ + זין).
const HE_PREFIX = /^(?:[\u05d5\u05e9][\u05d4\u05d1\u05dc\u05de\u05db]|[\u05d5\u05d4\u05d1\u05dc\u05de\u05e9\u05db])/;
const HE_THE = /^[\u05d5\u05e9]?\u05d4$/;
const HE_ONLY = /^[\u05d0-\u05ea]+$/;
// Korean glues its particles after a noun (바보야 "you idiot", 병신들 "the cripples", 개새끼가): the word
// ends before them. Longest first.
const KO_PARTICLES = ['\ub4e4\uc544', '\ub4e4\uc774', '\ub4e4\uc740', '\ub4e4\uc744', '\uc5d0\uac8c', '\ud55c\ud14c', '\uc774\uc57c', '\uc774\ub2e4', '\uc774\ub124', '\uc774\ub791',
  '\ub4e4', '\uc774', '\uac00', '\uc740', '\ub294', '\uc744', '\ub97c', '\uc758', '\uc5d0', '\ub3c4', '\ub9cc', '\uc57c', '\uc544', '\ub791']
  .map((x) => x.normalize('NFD'));   // the text is read in jamo, the letters of a syllable
const KO_ONLY = /^[\u1100-\u11ff]+$/;
const KO_JI = '\uc9c0'.normalize('NFD');

function scriptForm(items) {
  return items.filter((x) => x.SL).map((x) => x.s).join('');
}

// A letter of a script that is not read as Latin (Arabic, Hebrew, Indic, Thai, Korean, Japanese,
// Chinese...): its lookalike reading is empty or wrong (Arabic ه reads "o"), so a word added in it at
// run time is sought in its own script, as the build does for the dictionaries' words.
function ownScript(term) {
  for (const ch of term) {
    const cp = ch.codePointAt(0);
    if (cp >= 0x530 && /\p{L}/u.test(ch) && !(cp >= 0x1c80 && cp <= 0x1cbf) && !(cp >= 0x1d00 && cp <= 0x1fff)
      && !(cp >= 0x2c00 && cp <= 0x2dff) && !(cp >= 0xa640 && cp <= 0xa7ff) && !(cp >= 0xab30 && cp <= 0xab6f)
      && !(cp >= 0xfb00 && cp <= 0xfb06) && !(cp >= 0xff21 && cp <= 0xff5a)) return true;
  }
  return false;
}

function compileEntry(e, t) {
  const term = String(e.term ?? '');
  // _k: forms precomputed by tools/build_data.py (bare, folded, script, exceptions),
  // so that 30 000 entries start in milliseconds; entries added at run time are computed here
  const k = e._k ?? null;
  let match = e.match ?? (/\s/.test(term) ? 'phrase' : 'anywhere');
  if (!k && ['anywhere', 'word', 'phrase'].includes(match) && ownScript(term)) match = 'script';
  const bare = k ? k[0] : bareTerm(term, t);
  const folded = k ? k[1] : foldRuns({ s: bare, at: [] }).s;
  const exc = k ? k[3] : (e.exceptions ?? []).map((x) => bareTerm(x, t));
  return {
    entry: e, id: String(e.id ?? term), term, match, bare, folded,
    script: k ? k[2] : scriptForm(stream(term, t).items),
    digits: term.replace(/\D/g, ''),
    exceptions: exc,
  };
}

// ------------------------------------------------------------------ policy

// ------------------------------------------------------------------ settings
// Every setting is checked the same way in both engines, with the same messages: a mistyped name
// or a wrong value is an error, never ignored (a security setting that silently does nothing is
// worse than none). Only the object's own properties are read: settings that reach it through a
// prototype (a careless merge of untrusted JSON) are never taken into account.

export class SlurguardError extends Error {
  constructor(code, message, path = '') {
    super('slurguard: ' + message);
    this.name = 'SlurguardError';
    this.code = code;
    this.path = path;
  }
}

// ------------------------------------------------------------------ the language of a message

// Each common word, with the languages it belongs to and its weight in each (one over the number
// of languages that share it: "de" says little, "nicht" says German).
function compileGuess(words) {
  const df = new Map();
  for (const ws of Object.values(words ?? {})) for (const w of new Set(ws)) df.set(w, (df.get(w) ?? 0) + 1);
  const m = new Map();
  for (const [lang, ws] of Object.entries(words ?? {})) for (const w of new Set(ws)) {
    if (!m.has(w)) m.set(w, []);
    m.get(w).push([lang, 1 / df.get(w)]);
  }
  return m;
}

// A script that is one language here (code point ranges, the same in the Python engine)
const GUESS_SCRIPTS = [[[0x3040, 0x30FF]], null,
  [[0x3400, 0x4DBF], [0x4E00, 0x9FFF], [0xF900, 0xFAFF], [0x20000, 0x2A6DF]], 'zh',
  [[0x1100, 0x11FF], [0x3130, 0x318F], [0xAC00, 0xD7AF]], 'ko',
  [[0x0900, 0x097F]], 'hi', [[0x0590, 0x05FF]], 'he', [[0x0370, 0x03FF], [0x1F00, 0x1FFF]], 'el',
  [[0x0E00, 0x0E7F]], 'th', [[0x10A0, 0x10FF]], 'ka'];
const GUESS_ARABIC = [[0x0600, 0x06FF], [0x0750, 0x077F], [0xFB50, 0xFDFF], [0xFE70, 0xFEFF]];
const GUESS_CYRILLIC = [[0x0400, 0x04FF]];
const guessIn = (cp, rs) => rs.some(([a, b]) => cp >= a && cp <= b);

// The languages a message may be written in, or null when its words do not say: a script of one
// language decides alone; otherwise the common words vote. A first language with one whole word's
// weight and half as much again as the second is the guess (with its close neighbours); short of
// that, half a word's weight names the first language, and the second too when it scores alike.
function guessLanguage(text, t) {
  const s = text.normalize('NFC').toLowerCase();
  let arabic = false, cyrillic = false;
  for (const ch of s) {
    const cp = ch.codePointAt(0);
    if (cp < 0x0370) continue;
    for (let i = 0; i < GUESS_SCRIPTS.length; i += 2) if (guessIn(cp, GUESS_SCRIPTS[i])) return GUESS_SCRIPTS[i + 1] && [GUESS_SCRIPTS[i + 1]];
    if (guessIn(cp, GUESS_ARABIC)) arabic = true;
    else if (guessIn(cp, GUESS_CYRILLIC)) cyrillic = true;
  }
  const score = new Map();
  for (const w of s.match(/\p{L}+/gu) ?? []) for (const [lang, v] of t.guess.get(w) ?? []) score.set(lang, (score.get(lang) ?? 0) + v);
  let r = [...score].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1));
  const clear = (q) => q.length > 0 && (q.length < 2 || q[0][1] >= 1.5 * q[1][1]);
  if (arabic || cyrillic) {
    const ok = arabic ? ['ar', 'fa'] : ['ru', 'uk', 'bg', 'sr', 'mk'];
    r = r.filter(([l]) => ok.includes(l));
    return [clear(r) ? r[0][0] : ok[0]];
  }
  if (!r.length || r[0][1] < 0.5) return null;
  // a clear first language with one whole word's weight; otherwise half a word's weight is enough, and
  // two languages that score alike are both woken (waking silences nothing)
  if (!clear(r) || r[0][1] < 1) return r.slice(0, 2).filter((x) => x[1] >= r[0][1] / 1.5).map((x) => x[0]);
  // Galician and Catalan share most of their words with Spanish (and Portuguese): a Spanish message is
  // often read as Galician
  return GUESS_NEIGHBOURS[r[0][0]] ?? [r[0][0]];
}
const GUESS_NEIGHBOURS = { gl: ['gl', 'es', 'pt'], ca: ['ca', 'es'] };

// The languages a name's script says, or null: a name has too few words to vote, but its script alone
// names a language (Chinese, Korean, Hindi...) or a few (Arabic or Persian). Latin and Cyrillic say
// nothing, Japanese kana neither (Japanese has no words of its own here), Greek neither (its letters
// disguise Latin ones: a Latin name with an omicron is no Greek name).
function guessScript(text) {
  let arabic = false;
  for (const ch of text) {
    const cp = ch.codePointAt(0);
    if (cp < 0x0370) continue;
    for (let i = 0; i < GUESS_SCRIPTS.length; i += 2) if (guessIn(cp, GUESS_SCRIPTS[i])) return GUESS_SCRIPTS[i + 1] && GUESS_SCRIPTS[i + 1] !== 'el' ? [GUESS_SCRIPTS[i + 1]] : null;
    if (guessIn(cp, GUESS_ARABIC)) arabic = true;
  }
  return arabic ? ['ar', 'fa'] : null;
}

// Codes that name one language for our words: the dictionary files words under Serbo-Croatian (sh),
// Bokmal and Nynorsk (nb, nn) or an Arabic dialect (arz, ary...), a project declares hr, no or ar
const LANG_FAMILIES = [
  ['sh', 'hr', 'sr', 'bs', 'cnr'], ['no', 'nb', 'nn'], ['fa', 'pes', 'prs'], ['zh', 'cmn'], ['tl', 'fil'],
  ['he', 'iw'], ['ms', 'zsm'],
  ['ar', 'arb', 'arz', 'apc', 'ajp', 'ary', 'acm', 'afb', 'aeb', 'ayl', 'arq', 'acw', 'acx', 'acy', 'adf',
    'aec', 'apd', 'ars', 'abv', 'acq', 'auz', 'avl', 'ayh', 'ayn', 'ayp', 'pga', 'shu', 'ssh', 'abh', 'aao'],
];
const LANG_FAMILY = Object.fromEntries(LANG_FAMILIES.flatMap((f) => f.map((l) => [l, f])));
// a list of languages with the other codes of each one's family
function withFamilies(langs) {
  return [...new Set(langs.flatMap((l) => LANG_FAMILY[l] ?? [l]))];
}

const OPTION_KEYS = ['preset', 'mode', 'categories', 'ambiguous', 'evasive', 'locale', 'languages', 'packs',
  'polysemous', 'typos', 'wide', 'maxLength', 'allow', 'remove', 'add', 'reserved', 'protect', 'data', 'phraseDoubt', 'guessLocale'];

// The closest known name, for "did you mean": two edits at most, case ignored.
function closest(word, names) {
  const w = String(word).toLowerCase();
  let best = null, bestD = 3;
  for (const n of names) {
    const a = w, b = n.toLowerCase();
    const d = Array.from({ length: a.length + 1 }, (_, i) => [i, ...Array(b.length).fill(0)]);
    for (let j = 1; j <= b.length; j++) d[0][j] = j;
    for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++)
      d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
    if (d[a.length][b.length] < bestD) { bestD = d[a.length][b.length]; best = n; }
  }
  return best;
}
const didYouMean = (word, names) => { const c = closest(word, names); return c ? `, did you mean "${c}"?` : ''; };

function ownOptions(options) {
  if (options == null) return Object.create(null);
  if (typeof options !== 'object' || Array.isArray(options)) throw new SlurguardError('BAD_OPTIONS', 'the settings must be an object');
  const o = Object.create(null);
  for (const k of Object.keys(options)) {
    if (!OPTION_KEYS.includes(k)) throw new SlurguardError('UNKNOWN_OPTION', `unknown setting "${k}"${didYouMean(k, OPTION_KEYS)}`, k);
    o[k] = options[k];
  }
  return o;
}

const isStr = (x) => typeof x === 'string';
function strings(x, what) {
  if (x == null) return [];
  if (isStr(x)) return [x];
  if (Array.isArray(x) && x.every(isStr)) return [...x];
  throw new SlurguardError('BAD_VALUE', `${what} must be a string or a list of strings`, what);
}

function checkAction(a, what) {
  if (isStr(a) && own(RANK, a)) return a;
  if (a && typeof a === 'object' && !Array.isArray(a) && Object.keys(a).every((k) => k === 'action' || k === 'minSeverity') &&
      (a.action === undefined || (isStr(a.action) && own(RANK, a.action))) &&
      (a.minSeverity === undefined || [1, 2, 3, 4].includes(a.minSeverity))) return a;
  // by severity: { severity: { 2: 'mask', 3: 'refuse' } } (each severity takes the nearest one at or below it)
  if (a && typeof a === 'object' && !Array.isArray(a) && Object.keys(a).length === 1 && a.severity &&
      typeof a.severity === 'object' && !Array.isArray(a.severity) && Object.keys(a.severity).length &&
      Object.keys(a.severity).every((k) => ['1', '2', '3', '4'].includes(k) && isStr(a.severity[k]) && own(RANK, a.severity[k]))) return a;
  throw new SlurguardError('BAD_VALUE', `${what} must be "allow", "mask", "review", "refuse", { action, minSeverity } or { severity: { 2: "mask", 3: "refuse" } }`, what);
}

// What a category rule asks for an entry of this severity.
function ruleAt(rule, severity) {
  if (typeof rule !== 'object') return rule;
  if (rule.severity) {
    let action = 'allow';
    for (let s = 1; s <= severity; s++) if (own(rule.severity, String(s))) action = rule.severity[String(s)];
    return action;
  }
  if (severity < (rule.minSeverity ?? rule.min_severity ?? 1)) return 'allow';
  return rule.action ?? 'refuse';
}

function mergePolicy(raw, data) {
  const options = ownOptions(raw);
  const presetName = options.preset ?? 'standard';
  if (!isStr(presetName) || !own(data.presets, presetName))
    throw new SlurguardError('UNKNOWN_PRESET', `unknown preset "${String(presetName)}"${didYouMean(presetName, Object.keys(data.presets))}`, 'preset');
  const preset = data.presets[presetName];
  const mode = options.mode ?? 'name';
  if (mode !== 'name' && mode !== 'text') throw new SlurguardError('BAD_VALUE', 'mode must be "name" or "text"', 'mode');
  // no prototype: a category called "constructor" or "__proto__" is just a key
  const categories = Object.assign(Object.create(null), preset.categories);
  if (options.categories != null && (typeof options.categories !== 'object' || Array.isArray(options.categories)))
    throw new SlurguardError('BAD_VALUE', 'categories must be an object: { category: action }', 'categories');
  const known = new Set([...Object.keys(preset.categories), 'custom',
    ...[].concat(options.add ?? []).map((e) => e && isStr(e.category) ? e.category : 'custom')]);
  for (const k of Object.keys(options.categories ?? {})) {
    if (!known.has(k)) throw new SlurguardError('UNKNOWN_CATEGORY', `unknown category "${k}"${didYouMean(k, [...known])}`, 'categories.' + k);
    categories[k] = checkAction(options.categories[k], 'categories.' + k);
  }
  const ambiguous = Object.assign(Object.create(null), preset.ambiguous);
  if (options.ambiguous != null && (typeof options.ambiguous !== 'object' || Array.isArray(options.ambiguous)))
    throw new SlurguardError('BAD_VALUE', 'ambiguous must be an object: { low, high }', 'ambiguous');
  for (const k of Object.keys(options.ambiguous ?? {})) {
    if (k !== 'low' && k !== 'high') throw new SlurguardError('UNKNOWN_OPTION', `unknown setting "ambiguous.${k}"`, 'ambiguous.' + k);
    const v = options.ambiguous[k];
    if (!isStr(v) || !isAction3(v)) throw new SlurguardError('BAD_VALUE', 'an ambiguous rule must be "allow", "review" or "refuse"', 'ambiguous.' + k);
    ambiguous[k] = v;
  }
  const evasive = options.evasive ?? preset.evasive;
  // what a sentence rule in doubt (a question, a quote, game talk) gets at most
  const phraseDoubt = options.phraseDoubt ?? preset.phrase_doubt ?? 'review';
  if (!isStr(phraseDoubt) || !isAction3(phraseDoubt)) throw new SlurguardError('BAD_VALUE', 'phraseDoubt must be "allow", "review" or "refuse"', 'phraseDoubt');
  if (!isStr(evasive) || !isAction3(evasive)) throw new SlurguardError('BAD_VALUE', 'evasive must be "allow", "review" or "refuse"', 'evasive');
  for (const k of ['polysemous', 'typos', 'wide', 'guessLocale']) if (options[k] != null && typeof options[k] !== 'boolean') throw new SlurguardError('BAD_VALUE', `${k} must be true or false`, k);
  const maxLength = options.maxLength ?? MAX_INPUT;
  if (!Number.isInteger(maxLength) || maxLength < 1 || maxLength > MAX_INPUT)
    throw new SlurguardError('BAD_VALUE', `maxLength must be a whole number from 1 to ${MAX_INPUT}`, 'maxLength');
  const r = options.reserved;
  if (!(r == null || typeof r === 'boolean' || r === 'extended' || (Array.isArray(r) && r.every(isStr))))
    throw new SlurguardError('BAD_VALUE', 'reserved must be true, false, "extended" or a list of strings', 'reserved');
  if (options.add != null && !Array.isArray(options.add)) throw new SlurguardError('BAD_VALUE', 'add must be a list of entries', 'add');
  if (options.packs != null && !(Array.isArray(options.packs) && options.packs.every((p) => p && typeof p === 'object' && Array.isArray(p.entries))))
    throw new SlurguardError('BAD_VALUE', 'packs must be a list of language packs ({ lang, entries })', 'packs');
  return {
    preset: presetName,
    mode,
    categories,
    ambiguous,
    evasive,
    locale: withFamilies(strings(options.locale, 'locale').map((x) => x.toLowerCase().split(/[-_]/)[0])),
    // the languages whose contextual words are awake: the declared ones, or the one a message's words
    // point to (guessLocale)
    wake: withFamilies(strings(options.locale, 'locale').map((x) => x.toLowerCase().split(/[-_]/)[0])),
    allow: strings(options.allow, 'allow'),
    reservedOption: r === true || r === 'extended' ? r : null,
    reserved: r === true ? [...data.reserved] : r === 'extended' ? [...data.reserved_extended] : (Array.isArray(r) ? [...r] : []),
    protect: strings(options.protect, 'protect'),
    polysemous: options.polysemous === true,
    // a message whose project declares no language is read in the language its words point to
    guessLocale: options.guessLocale !== false,
    typos: options.typos === true,
    // wide reading (strict and kids): a letter off on purpose, shorter words backwards; held at most
    wide: options.wide != null ? options.wide === true : preset.wide === true,
    // what a sentence rule in doubt (a question, a quote, game talk) gets at most
    phraseDoubt,
    maxLength,
    // only these languages' entries (entries with no language always stay): ['en', 'fr']
    languages: options.languages != null ? strings(options.languages, 'languages').map((x) => x.toLowerCase()) : null,
    remove: strings(options.remove, 'remove'),
    add: [...(options.add ?? [])],
    packLangs: (options.packs ?? []).map((p) => String(p.lang ?? '')).filter(Boolean),
  };
}

// What the category of an entry asks for, before any doubt about the word lowers it.
function rawRule(c, policy) {
  const rule = own(policy.categories, c.entry.category) ? policy.categories[c.entry.category] : 'refuse';
  return ruleAt(rule, c.entry.severity ?? 4);
}
// A name cannot be shown half-hidden: what a message would hide is refused in a name when it
// hits hard (severity 3 and up), and held for a person otherwise (a surname like Connard).
function categoryRule(c, policy) {
  const a = rawRule(c, policy);
  if (a === 'mask' && policy.mode !== 'text') return (c.entry.severity ?? 4) >= 3 ? 'refuse' : 'review';
  return a;
}

// Is a contextual word's language awake: declared by the project, or guessed from the words of the
// message, unless the word is ordinary in that very language, or is also a name or a place and is
// written as one, with a capital (Robert asleep, ficken awake); where the language is declared, only
// when written as a name in the middle of a sentence (capital 2: Hei Fan)
// languages that write every noun with a capital (einen guten Fick): where such a language is declared,
// a capital says nothing of a name (on a guess the capital still keeps Stoffel asleep: measured)
const NOUN_CAPS = new Set(['de', 'lb', 'bar', 'gsw', 'nds', 'ksh', 'pfl', 'swg', 'vmf', 'sli']);
// the English endings an apostrophe opens (it's, I'd, I'm, we'll, I've, don't; not "re": wh're)
const APOS_TAILS = new Set(['s', 't', 'd', 'm', 'll', 've']);

function wordAwake(e, policy, capital) {
  const l = String(e.lang);
  const family = LANG_FAMILY[l] ?? [l];     // مرة, "woman" in Egyptian, is "once" in Arabic: asleep
  return (policy.locale.includes(l) && !(e.name_word && capital === 2 && !NOUN_CAPS.has(l))) ||
    (policy.wake.includes(l) && !(e.name_word && capital) && !(policy.byScript && (e.name_word || e.no_exact)) && !(e.ordinary_in ?? []).some((x) => family.includes(x)));
}

function actionFor(c, policy, exact = false, capital = false) {
  const e = c.entry;
  // a word that reads as a slur only when someone picks it as a name (therapist: "the rapist")
  if (e.names_only && policy.mode === 'text') return 'allow';
  let rule = categoryRule(c, policy);
  if (rule === 'allow') return 'allow';
  // a swear word known only from the dictionary is hidden only where its language is declared (an
  // Estonian swear word has no business hiding a word in an English comment)
  if (String(c.id).startsWith('wikt.') && rawRule(c, policy) === 'mask' && !wordAwake(e, policy, capital)) return 'allow';
  if (e.ordinary_in && e.ordinary_in.some((l) => policy.locale.includes(l))) return 'allow';
  // ambiguous outside its language, unless written exactly, accents included (pédé, pedał)
  if (e.requires_locale && !exact && !wordAwake(e, policy, capital)) {
    // no language declared at all: a severe slur ordinary in at most one other language is held
    // like an ambiguous word instead of dropped (tools/build_data.py, hold_without_locale)
    // (tools/holdable.mjs: hold_in_names, a word that is no real name nor place, held in names only)
    if (!(e.hold_without_locale || (e.hold_in_names && policy.mode !== 'text')) || policy.locale.length) return 'allow';
    const a = own(policy.ambiguous, 'high') ? policy.ambiguous.high : 'review';
    return RANK[a] < RANK[rule] ? a : rule;
  }
  // a word whose own language mostly uses it innocently (apple, banana): only on request
  if (e.polysemous && !policy.polysemous) return 'allow';
  // a doubt that lives only in other languages (Neger, an English word; flikker, "flicker") does not
  // apply where the project declares the word's own language (tools/build_data.py, foreign_doubt)
  if (e.ambiguous && !(e.foreign_doubt && policy.locale.includes(String(e.lang)))) {
    const a = own(policy.ambiguous, e.ambiguous) ? policy.ambiguous[e.ambiguous] : 'review';
    if (RANK[a] < RANK[rule]) rule = a;
    // a swear word that is also a frequent ordinary word (kanker: cancer; Opfer: victim) is hidden
    // only where its language is declared: elsewhere it is far more often the ordinary word
    // (in a name too: the surname Cumming is not refused because its category would be hidden in a message)
    if (e.ambiguous === 'high' && rawRule(c, policy) === 'mask' && !wordAwake(e, policy, capital)) {
      // ...but a name cannot be half-hidden, and a hard word that is no real name nor place (zorra,
      // troia are, in no list we read, a person's name) is held for a person in a name
      if (e.hold_in_names && policy.mode !== 'text' && !policy.locale.length && (e.severity ?? 4) >= 3) return 'review';
      return 'allow';
    }
  }
  return rule;
}

// ------------------------------------------------------------------ matching

// The distinct three-letter pieces of an entry's bare and folded forms (kept on the compiled
// entry: one pair per entry ever tried).
function gramsOf(bare, folded) {
  const of = (s) => { const g = new Set(); for (let k = 0; k + 3 <= s.length; k++) g.add(s.slice(k, k + 3)); return [...g]; };
  const gb = of(bare);
  return [gb, folded === bare ? gb : of(folded)];
}
const hasAll = (set, xs) => { for (const x of xs) if (!set.has(x)) return false; return true; };
// Where each reading starts in the readings joined by one separator.
function startsOf(strings) {
  const out = [];
  let o = 0;
  for (const s of strings) { out.push(o); o += s.length + 1; }
  return out;
}
// The last index whose value is at most x, in an ascending array (binary search).
function lastAtMost(a, x) {
  let lo = 0, hi = a.length;
  while (lo < hi) { const m = (lo + hi) >> 1; if (a[m] <= x) lo = m + 1; else hi = m; }
  return lo - 1;
}
// The long entries sought inside words, indexed by first letter, first two letters, and the letter
// at each of their first seven places; built once per list of entries.
const MASK_ANY_INDEX = new WeakMap();
function maskAnyIndex(list) {
  let mi = MASK_ANY_INDEX.get(list);
  if (mi) return mi;
  mi = { first: new Map(), two: new Map(), skip: new Map(), at: new Map() };
  const put = (m, k, c) => { let l = m.get(k); if (!l) m.set(k, (l = [])); l.push(c); };
  for (const c of list) {
    const b = c.bare;
    put(mi.first, b[0], c);
    put(mi.two, b.slice(0, 2), c);
    put(mi.skip, b[0] + '?' + b[2], c);
    for (let j = 0; j < Math.min(7, b.length); j++) put(mi.at, j + ':' + b[j], c);
  }
  MASK_ANY_INDEX.set(list, mi);
  return mi;
}

// Runs of three regional indicators or more that hold at least one flag: [start, end) in the text.
// Read as flags first; read again on their own as letters (a word spelled in flag letters, which
// some screens show as letters). Two flags or fewer are only flags: a name next to its country's
// flag ("Tran 🇮🇪") must not be glued to two letters.
function flagRuns(text, t) {
  const runs = [];
  let start = -1, n = 0, flag = false, i = 0;
  const close = (end) => { if (n >= 3 && flag && runs.length < 16) runs.push([start, end]); start = -1; n = 0; flag = false; };
  for (const ch of text) {
    const cp = ch.codePointAt(0);
    if (isRI(cp)) {
      if (start < 0) start = i;
      if (n % 2 === 1) {
        // the second of a pair: does the pair spell a country?
        const prev = text.codePointAt(i - 2);
        if (t.flags.has(riPair(prev, cp))) flag = true;
      }
      n++;
    } else if (start >= 0) close(i);
    i += ch.length;
  }
  if (start >= 0) close(i);
  return runs;
}

function find(text, compiled, policy, t, flagLetters = false) {
  // judge at most maxLength code points (4,096 by default; lower it for usernames): the rest is
  // cut before any work, so no input can cost more than that
  const max = policy.maxLength;
  text = String(text ?? '');
  const cut = text.length > 32 * max;
  if (cut) text = text.slice(0, 32 * max);
  const { items, styled, truncated: over, control } = stream(text, t, max, flagLetters);
  const truncated = over || cut;
  // the stream items lying inside [a, b) of the original text, found by binary search
  const itemsIn = (a, b) => {
    let lo = 0, hi = items.length;
    while (lo < hi) { const m = (lo + hi) >> 1; if (items[m].i < a) lo = m + 1; else hi = m; }
    const at = [];
    for (let k = lo; k < items.length && items[k].j <= b; k++) at.push(k);
    return at;
  };
  const tokens = tokenize(items);
  const reasons = new Set();
  if (styled) reasons.add('styled-letters');
  if (truncated) reasons.add('truncated');
  if (control) reasons.add('control-characters');
  const TURN = { u: 'n', n: 'u', p: 'd', d: 'p', b: 'q', q: 'b' };

  // the views of each word
  const views = tokens.map((tok) => {
    // a "word" longer than LONG_TOKEN letters is no real name: it gets a single reading
    // (no leetspeak alternatives, no upside-down or stretched variants), which bounds the work
    const long = tok.to - tok.from > LONG_TOKEN;
    const rs = readings(items, tok.from, tok.to, t, long ? 1 : MAX_VARIANTS);
    const tr = trimmed(items, tok);
    const all = tr ? [...rs, ...readings(items, tr.from, tr.to, t, long ? 1 : MAX_VARIANTS)] : rs.slice();
    // an address ("word@gmail.com", "word@me"): an @ followed by a letter is also read as a break
    for (let k = tok.from + 1; k < tok.to - 1; k++) {
      if (items[k].c !== '@' || !items[k + 1].L) continue;
      all.push(...readings(items, tok.from, k, t, long ? 1 : MAX_VARIANTS), ...readings(items, k + 1, tok.to, t, long ? 1 : MAX_VARIANTS));
      break;
    }
    const scripts = new Set();
    let leet = false, masked = false, flipped = false, rtl = false, above = false, st = false;
    for (let k = tok.from; k < tok.to; k++) {
      const x = items[k];
      if (x.rtl) rtl = true;
      if (x.above) above = true;
      if (x.st) st = true;
      if (x.script && x.script !== 'other') scripts.add(x.script);
      if (x.leet && k > tok.from && k < tok.to - 1) leet = true;
      if (x.mask) masked = true;
      if (x.flipped) flipped = true;
    }
    const how = [];
    if (tok.hiddenInside) { how.push('invisible-characters'); reasons.add('invisible-characters'); }
    if (scripts.size > 1) { how.push('mixed-scripts'); reasons.add('mixed-scripts'); }
    if (leet) { how.push('leetspeak'); reasons.add('leetspeak'); }
    if (masked) { how.push('masked-letters'); reasons.add('masked-letters'); }
    if (flipped) { how.push('upside-down'); reasons.add('upside-down'); }
    if (rtl) { how.push('right-to-left'); reasons.add('right-to-left'); }
    if (styled || st) how.push('styled-letters');
    if (st) reasons.add('styled-letters');
    // small letters drawn above the others: also read as letters ("pͥneapple")
    if (above) all.push(...readings(items, tok.from, tok.to, t, long ? 1 : MAX_VARIANTS, true));
    // the same character between every letter, a symbol that also stands for a letter (d|o|g,
    // d+o+g, d*o*g) or a filler letter (dxoxg): read the letters alone
    const len = tok.to - tok.from;
    if (len >= 5 && len % 2 === 1 && !long) {
      const sep = items[tok.from + 1].s;
      // a letter as filler only when repeated at least three times (Geheb, Zayad are names)
      let ok = !isL(sep) || len >= 7;
      for (let k = tok.from + 1; k < tok.to && ok; k += 2) if (items[k].s !== sep) ok = false;
      for (let k = tok.from; k < tok.to && ok; k += 2) if (items[k].s === sep) ok = false;
      if (ok) {
        const r = { s: '', at: [] };
        for (let k = tok.from; k < tok.to; k += 2) {
          const x = items[k];
          const c = x.az ? x.c : x.leet ? t.leet.get(x.c)[0] : null;
          if (c) { r.s += c; r.at.push(k); }
        }
        if (r.s.length >= 3) { all.push(r); how.push('letter-separators'); reasons.add('letter-separators'); }
      }
    }
    // fancy-text fonts: read with the letter each character stands for in those fonts. A word made
    // only of letters of a real writing system (Chinese, Japanese, Thai, Greek...) is only compared
    // as a whole, and held for a person at most (几 is also a Chinese word)
    let styledExact = null;
    if (st && !long) {
      // a character may stand for several letters across fonts (Ŧ is f, and t): read with the
      // first value of each, then with the last
      for (const end of [0, 1]) {
        const r = { s: '', at: [] };
        let latin = false, fancy = false, multi = false;
        for (let k = tok.from; k < tok.to; k++) {
          const x = items[k];
          if (x.above) continue;
          if (x.st) { const l = x.st[0]; if (l.length > 1) multi = true; r.s += end ? l[l.length - 1] : l[0]; r.at.push(k); if (!x.st[1]) fancy = true; }
          else if (x.az) { r.s += x.c; r.at.push(k); if (x.SL && x.script === 'latin') latin = true; }
          else if (x.leet) { r.s += t.leet.get(x.c)[0]; r.at.push(k); }
        }
        if (end && !multi) break;
        if (r.s.length >= 3) { if (latin || fancy) all.push(r); else styledExact ??= r; }
      }
    }
    // upside-down text is also read backwards, and its plain u, n, p, d, b, q are each other turned over
    const special = {};
    // a capital I standing for l ("go to heII"): the reading with every one of them an l, for phrases
    if (!long) {
      const p = rs[0];
      const il = (r) => r.at.length === p.at.length && r.s !== p.s && [...r.s].every((ch, k) =>
        ch === p.s[k] || (ch === 'l' && p.s[k] === 'i' && r.at[k] === p.at[k] && items[p.at[k]].alt));
      const f = rs.find((r) => il(r) && [...p.s].every((ch, k) => !(ch === 'i' && items[p.at[k]].alt?.includes('l')) || r.s[k] === 'l'));
      if (f) special.il = f;
    }
    if (flipped && !long) {
      for (const r of all.slice()) {
        const at = [...r.at].reverse();
        // a turned letter is read by what it is turned from (ɯ is m, even if it also looks like w)
        const s = [...r.s].reverse().map((ch, k) => { const x = items[at[k]]; return x.flipped ? (t.upside.get(x.s) ?? ch) : (TURN[ch] ?? ch); }).join('');
        all.push({ s, at });
        special.rev ??= { s, at };
      }
    }
    // shown backwards by a right-to-left override: read in the order it is displayed. Only what
    // follows the override is turned around ("pine" + override + "elppa" shows "pineapple")
    if (rtl && !long) {
      for (const r of all.slice()) {
        const cs = [...r.s], at = r.at.slice();
        for (let k = 0; k < cs.length;) {
          if (!items[at[k]].rtl) { k++; continue; }
          let e = k;
          while (e < cs.length && items[at[e]].rtl) e++;
          cs.splice(k, e - k, ...cs.slice(k, e).reverse());
          at.splice(k, e - k, ...at.slice(k, e).reverse());
          k = e;
        }
        const x = { s: cs.join(''), at };
        all.push(x);
        special.rev ??= x;
      }
    }
    // every letter doubled, "ddoogg": also read once each
    for (const r of long ? [] : all.slice()) {
      if (r.s.length < 6 || r.s.length % 2) continue;
      let pairs = true;
      for (let k = 0; k < r.s.length; k += 2) if (r.s[k] !== r.s[k + 1]) { pairs = false; break; }
      if (pairs) { const h = { s: '', at: [] }; for (let k = 0; k < r.s.length; k += 2) { h.s += r.s[k]; h.at.push(r.at[k]); } all.push(h); special.half ??= h; }
    }
    // letters stretched three times or more: "faaag" also reads "fag" and "faag"
    for (const r of long ? [] : all.slice()) {
      if (!/(.)\1\1/.test(r.s)) continue;
      for (const keep of [1, 2]) { const q = squeeze(r, keep); all.push(q); if (keep === 1) special.sq ??= q; }
    }
    // where capital letters follow small ones in the word as typed (LordDog): positions in the reading
    let caps = null;
    if (!long && rs[0].at.length >= 6) {
      const raw = String(text ?? '');
      for (let q = 1; q < rs[0].at.length; q++) {
        const a = raw[items[rs[0].at[q - 1]].i], b = raw[items[rs[0].at[q]].i];
        if (a >= 'a' && a <= 'z' && b >= 'A' && b <= 'Z') (caps ??= []).push(q);
      }
    }
    // two digits or more at an end of the word were read as a number (john1982): the word is also
    // read with them as letters (f49907, tr4nn135), compared only as a whole, held for a person
    const numeric = !long && rs[0].s !== '' && ((items[tok.from].d09 && items[tok.from + 1]?.d09) ||
      (items[tok.to - 1].d09 && items[tok.to - 2]?.d09)) && tok.to - tok.from <= 24
      ? readings(items, tok.from, tok.to, t, MAX_VARIANTS, false, true) : null;
    return { tok, all, primary: rs[0], how, special, styledExact, caps, numeric };
  });

  // runs of three or more single letters, spaced or dotted apart: "s l u r"
  const words = views.slice();
  for (let a = 0; a < views.length;) {
    let b = a;
    while (b < views.length && views[b].primary.s.length === 1) b++;
    if (b - a >= 3) {
      const r = { s: '', at: [] };
      for (let k = a; k < b; k++) { r.s += views[k].primary.s; r.at.push(...views[k].primary.at); }
      words.push({ all: [r], primary: r, how: ['letter-separators'], tok: { from: views[a].tok.from, to: views[b - 1].tok.to } });
      reasons.add('letter-separators');
    }
    a = b === a ? a + 1 : b;
  }

  // a separator standing for a letter ("p_neapple", "p•neapple", "p-neapple"): two pieces of a word
  // around one sign are also read with that sign as a masked letter
  for (let n = 0; n + 1 < views.length; n++) {
    const a = views[n], b = views[n + 1];
    if (b.tok.from - a.tok.to !== 1) continue;
    const x = items[a.tok.to];
    if (x.L || x.D || /\s/.test(x.c) || a.primary.s.length + b.primary.s.length + 1 > 40) continue;
    if (a.primary.s.length + b.primary.s.length < 4 || /[^a-z]/.test(a.primary.s + b.primary.s)) continue;
    // an apostrophe before an English ending is the ending, not a hidden letter ("Islam's" is not islamos)
    if ((x.c === "'" || x.c === '\u2019') && APOS_TAILS.has(b.primary.s)) continue;
    const r = { s: a.primary.s + '*' + b.primary.s, at: [...a.primary.at, a.tok.to, ...b.primary.at], sepMask: a.primary.s.length };
    words.push({ all: [r], primary: r, how: ['masked-letters'], tok: { from: a.tok.from, to: b.tok.to } });
  }
  // several masks for one letter ("p**neapple") are also read as one
  for (const w of views) {
    for (const r of w.all) {
      if (!r.s.includes('**')) continue;
      const q = { s: '', at: [] };
      for (let k = 0; k < r.s.length; k++) { if (r.s[k] === '*' && r.s[k - 1] === '*') continue; q.s += r.s[k]; q.at.push(r.at[k]); }
      words.push({ all: [q], primary: q, how: ['masked-letters'], tok: w.tok });
      break;
    }
  }

  // letters spelled out, three or more in a row: "november india golf", "dee why kay ee"
  for (let a = 0; a < views.length;) {
    let b = a;
    while (b < views.length && t.spelled.has(views[b].primary.s)) b++;
    if (b - a >= 3) {
      const r = { s: '', at: [] };
      for (let k = a; k < b; k++) { r.s += t.spelled.get(views[k].primary.s); r.at.push(views[k].primary.at[0]); }
      words.push({ all: [r], primary: r, how: ['spelled-letters'], tok: { from: views[a].tok.from, to: views[b - 1].tok.to } });
      reasons.add('spelled-letters');
    }
    a = b === a ? a + 1 : b;
  }

  // letters drawn with several symbols: |\| is n, /\ is a. Read across the whole text, since
  // the symbols cut it into pieces; kept only where at least one such letter was found
  if (t.sequences.size && items.some((x) => t.sequences.has(x.s))) {
    let k = 0;
    let cur = null, found = false;
    // each place keeps every value of its sign (| is i or l, 6 is g or b), read like readings():
    // up to MAX_VARIANTS combinations, then one more with the last value everywhere
    const close = () => {
      if (cur && found && cur.at.length >= 3) {
        // two symbols or more: a plain v or l reads u or i too, as in readings()
        if (cur.nsym >= 2) for (const n of cur.plain) cur.opts[n] = SYM_ALT[cur.opts[n][0]];
        let acc = [{ s: '', at: [] }];
        let forced = false;
        cur.opts.forEach((opts, n) => {
          const at = cur.at[n];
          if (opts.length === 1 || acc.length * opts.length > MAX_VARIANTS) {
            if (opts.length > 1) forced = true;
            if (opts[0]) for (const a of acc) { a.s += opts[0]; a.at.push(at); }
            return;
          }
          const next = [];
          for (const a of acc) for (const o of opts) next.push({ s: a.s + o, at: o ? [...a.at, at] : a.at.slice() });
          acc = next;
        });
        if (forced) {
          const last = { s: '', at: [] };
          cur.opts.forEach((opts, n) => { const o = opts[opts.length - 1]; if (o) { last.s += o; last.at.push(cur.at[n]); } });
          acc.push(last);
        }
        const all = acc.filter((a) => a.s.length >= 3);
        if (all.length) {
          words.push({ all, primary: all[0], how: ['symbols-for-letters'], tok: { from: cur.at[0], to: cur.at[cur.at.length - 1] + 1 } });
          reasons.add('symbols-for-letters');
        }
      }
      cur = null; found = false;
    };
    const add = (opts, at, sym) => {
      cur ??= { opts: [], at: [], nsym: 0, plain: [] };
      if (sym) cur.nsym++;
      else if (opts.length === 1 && SYM_ALT[opts[0]] && items[at].az && !items[at].alt) cur.plain.push(cur.opts.length);
      cur.opts.push(opts); cur.at.push(at);
    };
    while (k < items.length && k < MAX_INPUT) {
      let seq = null;
      for (const [q, letter] of t.sequences.get(items[k].s) ?? []) {
        let ok = k + q.length <= items.length;
        for (let m = 0; ok && m < q.length; m++) if (items[k + m].s !== q[m]) ok = false;
        if (ok) { seq = [q, letter]; break; }
      }
      if (seq) { add([seq[1]], k, true); found = true; k += seq[0].length; continue; }
      const x = items[k];
      if (x.az) add(x.alt?.length ? x.alt : [x.c], k);
      else if (x.leet) add(t.leet.get(x.c), k, true);
      else close();
      k++;
    }
    close();
  }

  // which word each stream item belongs to
  const owner = new Array(items.length).fill(-1);
  views.forEach((v, n) => { for (let k = v.tok.from; k < v.tok.to; k++) owner[k] = n; });

  const matches = [];
  const seen = new Set();
  const byKey = new Map();   // the match already reported at a place, to keep the strictest reading
  // what disguises cover each stream item, so that a match's "how" costs its own length only
  const howByItem = new Array(items.length);
  for (const w of words) for (let k = w.tok.from; k < w.tok.to; k++) (howByItem[k] ??= []).push(w.how);
  const howAt = (at) => {
    const out = [];
    for (const k of at) for (const h of howByItem[k] ?? []) out.push(...h);
    return out;
  };
  // an entry repeated a thousand times says nothing more than 32 times: past that, stop looking
  const seenPerEntry = new Map();
  const triedPerEntry = new Map();
  // 32 occurrences kept per entry; and at most 128 tried, kept or not, which bounds the work
  const full = (c) => (seenPerEntry.get(c.id) ?? 0) >= MAX_HITS_PER_ENTRY || (triedPerEntry.get(c.id) ?? 0) >= 4 * MAX_HITS_PER_ENTRY;
  // a strong word found inside a word (entry.inside) counts only written in plain letters there: "(until"
  // is no disguised cunt; alone, or at the edge of a word, the usual disguises still count
  const plainInside = (at) => {
    const src = String(text ?? ''), a = items[at[0]].i, b = items[at[at.length - 1]].j;
    const before = a > 0 ? String.fromCodePoint(src.codePointAt(a - (a > 1 && /[\udc00-\udfff]/.test(src[a - 1]) ? 2 : 1))) : '';
    const after = b < src.length ? String.fromCodePoint(src.codePointAt(b)) : '';
    const inWord = /\p{L}/u.test(before) || /\p{L}/u.test(after);
    return !inWord || /^\p{L}+$/u.test(src.slice(a, b));
  };
  const hit = (c, at, how, pass, cap) => {
    if (!at.length || full(c)) return;
    triedPerEntry.set(c.id, (triedPerEntry.get(c.id) ?? 0) + 1);
    // a reading taken backwards (upside down, right to left) lists its letters in reverse
    if (at.length > 1 && at[0] > at[at.length - 1]) at = [...at].sort((x, y) => x - y);
    const start0 = items[at[0]].i, end0 = items[at[at.length - 1]].j;
    const key = c.id + ':' + start0 + ':' + end0;
    const prev = byKey.get(key);
    if (!prev && seen.has(key)) return;
    let exact = false;
    // "written exactly" lifts the language restriction only for Latin words with their accents
    // (pédé, pedał): a word of another script is always written in it (عبد, the start of Abdallah)
    c.latinAccented ??= /[^\x00-\x7f]/.test(c.term) && [...c.term].every((ch) => !isL(ch) || scriptOf(ch) === 'latin');
    if (c.entry.requires_locale && !c.entry.no_exact && c.latinAccented) {
      c.exactForm ??= exactForm(c.term, t);
      // the accents typed after the last letter belong to it (combining marks make no item of their own)
      const raw = String(text ?? '');
      let end1 = end0;
      while (end1 < raw.length && isM(String.fromCodePoint(raw.codePointAt(end1)))) end1 += raw.codePointAt(end1) > 0xFFFF ? 2 : 1;
      exact = /[^\x00-\x7f]/.test(c.exactForm) && exactForm(raw.slice(start0, end1), t) === c.exactForm;
    }
    // an entry whose plain spelling is an ordinary word (attarde: lingers; bride) counts only when
    // its accents are typed: "attardé" is caught, "attarde" is the verb
    if (c.entry.accents_needed && /^[\x00-\x7f]*$/.test(String(text ?? '').slice(start0, end0))) return;
    // a word written with a capital, as a name is (guessLocale: a name word stays asleep then)
    // (the start of a hyphenated name counts: Sang-bong is written as a name)
    const before = String(text ?? '').slice(0, start0).match(/[\p{L}-]*$/u)[0].replace(/^-+/, '');
    const first = before || String(text ?? '').slice(start0, start0 + 2);
    const ch0 = first ? String.fromCodePoint(first.codePointAt(0)) : '';
    // written as a name in the middle of a sentence (Hei Fan, not "Fan!" opening it nor JÆVLA shouted):
    // then a name word stays asleep even where its language is declared
    const at0 = start0 - before.length, src = String(text ?? '');
    const ch1 = at0 + ch0.length < src.length ? String.fromCodePoint(src.codePointAt(at0 + ch0.length)) : '';
    const capital = ch0 !== '' && ch0.toLowerCase() !== ch0;
    // ...or opening it, for a mild word that is itself a first name (Richard, Karen: the dictionary writes
    // it with a capital, so a capital says nothing more at the start of a sentence; "Moron!" still counts)
    const titled = /^\p{Lu}\p{Ll}+$/u.test(String(c.term ?? "")) && !HATE_CODE.has(c.entry.category) && (c.entry.severity ?? 4) <= 2;
    const named = capital && ch1.toLowerCase() === ch1 && ch1.toUpperCase() !== ch1 &&
      (titled || !/(^|[.!?¿¡:…"“«])$/u.test(src.slice(0, at0).trimEnd()));
    let action = actionFor(c, policy, exact, named ? 2 : capital ? 1 : 0);
    // a rare collision (the first name Kike, a reclaimed nigga) written in disguise is no longer the
    // innocent word: nobody writes a first name as K1ke or n i g g a. A hate word held only for that
    // doubt follows its category when its letters are disguised (STRONG_DISGUISES)
    if (action === 'review' && c.entry.ambiguous === 'low' && !c.entry.requires_locale && HATE_CODE.has(c.entry.category) &&
      (c.entry.severity ?? 4) >= 3 && (how ?? howAt(at)).some((h) => STRONG_DISGUISES.has(h))) action = categoryRule(c, policy);
    if (cap && RANK[action] > RANK[cap]) action = cap;
    // already reported here: a stricter reading of the same place wins (a typo held, then the
    // lookalikes refused: refused)
    if (prev) {
      if (RANK[action] > RANK[prev.action]) {
        prev.action = action; prev.how = [...new Set(how ?? howAt(at))]; prev.pass = pass;
        prev.doubt = RANK[action] < RANK[categoryRule(c, policy)];
      }
      return;
    }
    if (action === 'allow') return;
    const start = start0, end = end0;
    seen.add(key);
    // counted once decided: an occurrence that turns out allowed must not use up the budget
    seenPerEntry.set(c.id, (seenPerEntry.get(c.id) ?? 0) + 1);
    const m = { id: c.id, category: c.entry.category, severity: c.entry.severity ?? 4, action,
      start, end, how: [...new Set(how ?? howAt(at))], pass, entry: c,
      // held because the word is in doubt (a collision, a guess), not because the project holds hate
      doubt: RANK[action] < RANK[categoryRule(c, policy)] };
    byKey.set(key, m);
    matches.push(m);
  };

  // An exception excuses a hit only when it is written out, letter for letter, around it:
  // "Niger" excuses the folded hit, "niiiggger" is not excused by anything.
  // The letters of the exception around the slur must be real letters: a digit or a symbol read as
  // a letter does not complete an exception ("slurs" excused, "slur5" not). Inside the slur too, an
  // exception needs plain Latin letters: one letter added to a disguised slur is not a real word
  // (snigger is excused, sn1gger and a Cyrillic і in it are not).
  const covers = (r, p, nx, first, last) => {
    if (r.at[p] <= first && r.at[p + nx - 1] >= last) {
      for (let k = p; k < p + nx; k++) {
        const it = items[r.at[k]];
        if (!(it.az && it.SL)) return false;
        if (r.at[k] >= first && r.at[k] <= last && it.script !== 'latin') return false;
      }
      return true;
    }
    return false;
  };
  const covered = (r, first, last, list) => {
    for (const x of list) {
      let p = r.s.indexOf(x);
      while (p !== -1) {
        if (covers(r, p, x.length, first, last)) return true;
        p = r.s.indexOf(x, p + 1);
      }
    }
    return false;
  };
  // where the exceptions of an entry lie in the readings of a word, found once per word and
  // entry: an entry found many times in one word asks the same question each time
  const excuseAt = new Map(), wordText = new Map();
  const excused = (c, first, last) => {
    const n = owner[first];
    const list = policy.allowBare.length ? [...c.excuses, ...policy.allowBare] : c.excuses;
    if (n < 0 || !list.length) return false;
    if (owner[last] !== n) return false;
    let byEntry = excuseAt.get(n);
    if (!byEntry) excuseAt.set(n, (byEntry = new Map()));
    let occ = byEntry.get(c);
    if (!occ) {
      // an exception must be written out, not squeezed out of a stretched word
      const rs = views[n].all.filter((r) => !r.sq);
      let joined = wordText.get(n);
      if (joined === undefined) wordText.set(n, (joined = rs.map((r) => r.s).join('|')));
      occ = [];
      for (const x of list) {
        if (!joined.includes(x)) continue;     // in no reading of the word
        for (const r of rs) {
          let p = r.s.indexOf(x);
          while (p !== -1) { occ.push([r, p, x.length]); p = r.s.indexOf(x, p + 1); }
        }
      }
      byEntry.set(c, occ);
    }
    for (const [r, p, nx] of occ) if (covers(r, p, nx, first, last)) return true;
    return false;
  };

  // an exception of a phrase entry is a longer phrase written out around it, whole words only
  // ("Uncle Tom's Cabin", the novel)
  const phraseExcused = (c, s, sm, p, sp, tl) => {
    if (tl.has(p)) return true;     // starting on the end of a word cut by an apostrophe (it's not rocket)
    // the phrase read across words cut elsewhere: "a shell" is not "as hell".
    // The text's seams inside the phrase must be none (glued) or
    // hold every space of the phrase (spaced letters, "f u c k you")
    const cuts = phraseCuts(c, t);
    if (cuts) {
      const inner = [...sm].filter((k) => p < k && k < p + c.bare.length);
      if (inner.length && !cuts.every((k) => sm.has(p + k))) return true;
      // a phrase written only with a hyphen (a-hole, hard-on), here written as words apart: ordinary words
      if (c.entry.hyphen_only && inner.length === cuts.length && cuts.every((k) => sp.has(p + k))) return true;
    }
    // the phrase written as one real word ("doubled", not "double D"): no seam inside it
    if (c.excuses.includes(c.bare) && ![...sm].some((k) => p < k && k < p + c.bare.length)) return true;
    for (const x of c.excuses) {
      if (x.length <= c.bare.length) continue;
      let q = s.indexOf(x);
      while (q !== -1 && q <= p) {
        if (q + x.length >= p + c.bare.length && sm.has(q) && sm.has(q + x.length)) return true;
        q = s.indexOf(x, q + 1);
      }
    }
    return false;
  };
  // glued view for names: every word stuck together, seams remembered
  let glued = '';
  const gluedAt = [], seams = new Set([0]);
  // a slash between two words means "or" (he/she, and/or): no phrase runs across it
  const orJoin = (a, b) => {
    const [x, y] = a.tok.from < b.tok.from ? [a, b] : [b, a];
    return y.tok.from - x.tok.to === 1 && items[x.tok.to].c === '/';
  };
  // ...and where a space, not a hyphen, stands between two words (a hyphen_only phrase: "a hole" is not a-hole)
  const spaceJoin = (a, b) => {
    const [x, y] = a.tok.from < b.tok.from ? [a, b] : [b, a];
    return items.slice(x.tok.to, y.tok.from).some((z) => z.c === ' ' || z.c === '\t' || z.c === '\n' || z.c === '\r');
  };
  // ...and where an apostrophe alone joins them: the end of "it's" is no word to start a phrase (snot rocket)
  const tailJoin = (a, b) => {
    const [x, y] = a.tok.from < b.tok.from ? [a, b] : [b, a];
    return y.tok.from - x.tok.to === 1 && (items[x.tok.to].c === "'" || items[x.tok.to].c === '\u2019');
  };
  const orSeams = new Set(), spaceSeams = new Set(), tailSeams = new Set();
  for (let n = 0; n < views.length; n++) {
    const v = views[n];
    if (n && orJoin(views[n - 1], v)) orSeams.add(glued.length);
    if (n && spaceJoin(views[n - 1], v)) spaceSeams.add(glued.length);
    if (n && tailJoin(views[n - 1], v)) tailSeams.add(glued.length);
    glued += v.primary.s; for (const k of v.primary.at) gluedAt.push(k); seams.add(glued.length);
  }
  const acrossOr = (ors, p, L) => [...ors].some((k) => p < k && k < p + L);
  // the same, word by word, through each disguise that rewrites every word: stretched letters,
  // doubled letters, and text shown backwards (whose words also come in reverse order)
  const gluedAlts = [];
  for (const fam of ['sq', 'half', 'rev', 'il']) {
    if (!views.some((v) => v.special[fam])) continue;
    const order = fam === 'rev' ? [...views].reverse() : views;
    const g = { s: '', at: [], seams: new Set([0]), ors: new Set(), spaces: new Set(), tails: new Set() };
    for (let n = 0; n < order.length; n++) {
      const v = order[n], r = v.special[fam] ?? v.primary;
      if (n && orJoin(order[n - 1], v)) g.ors.add(g.s.length);
      if (n && spaceJoin(order[n - 1], v)) g.spaces.add(g.s.length);
      if (n && tailJoin(order[n - 1], v)) g.tails.add(g.s.length);
      g.s += r.s; g.at.push(...r.at); g.seams.add(g.s.length);
    }
    gluedAlts.push(g);
  }
  const allReadings = [];
  for (const w of words) for (const r of w.all) allReadings.push(r);
  // words are glued for the search inside words only where no space separates them: xX_slur_Xx,
  // slur.1999; a full name with a space between its words is not one word (Mohammed Ismail)
  const segments = [];
  {
    let cur = null;
    views.forEach((v, n) => {
      const spaced = n > 0 && items.slice(views[n - 1].tok.to, v.tok.from).some((x) => x.c === ' ' || x.c === '\t' || x.c === '\n' || x.c === '\r');
      if (!cur || spaced) { cur = { s: '', at: [] }; segments.push(cur); }
      cur.s += v.primary.s; cur.at.push(...v.primary.at);
    });
  }
  const pool = policy.mode === 'name' ? [...segments.filter((g) => g.s), ...allReadings] : allReadings;
  // runs folded once per distinct reading: an adversarial text repeats the same readings
  const runFold = new Map();
  const foldOf = (x) => { let f = runFold.get(x); if (f === undefined) runFold.set(x, (f = foldRuns({ s: x, at: [] }).s)); return f; };
  const foldPool = new Map();     // folded readings, computed only where an entry is found folded
  let hayStarts = null, foldStarts = null;    // where each reading starts in hay and foldHay
  // a masked letter is read only in a realistic word: 40 letters at most, 3 masks at most
  // a question mark that ends a word ends a question ("how old are you?"), it hides no letter
  const masked = allReadings.filter((r) => r.s.length <= 40 && r.s.includes('*') && r.s.split('*').length <= 7 &&
    !(r.s.endsWith('*') && items[r.at[r.at.length - 1]].c === '?')).slice(0, 32);
  const exact = new Map(), exactFold = new Map();
  for (const w of words) for (const r of w.all) {
    // every occurrence, not only the first: a plain copy written before must not hide the exact one
    if (!exact.has(r.s)) exact.set(r.s, []);
    exact.get(r.s).push({ r, w });
    const f = foldOf(r.s);
    if (!exactFold.has(f)) exactFold.set(f, []);
    exactFold.get(f).push({ r, w });
  }

  // one haystack per view: an entry absent from it is skipped without further work
  const hay = pool.map((r) => r.s).join('|');
  const foldHay = pool.map((r) => foldOf(r.s)).join('|');

  const cand = new Set();
  const { byWord, tri } = compiled.index;
  // every three letters of the text, taken once from each distinct reading. Readings hold only
  // letters, digits and masks, never the "|" that joins them in hay, so no entry spans two of them
  const grams = new Set();
  {
    const done = new Set();
    const add = (h) => { if (done.has(h)) return; done.add(h); for (let k = 0; k + 3 <= h.length; k++) grams.add(h.slice(k, k + 3)); };
    for (const r of pool) { add(r.s); add(foldOf(r.s)); }
    add(glued);
    for (const g of gluedAlts) add(g.s);
  }
  for (const gram of grams) { const e = tri.get(gram); if (e) for (const c of e) cand.add(c); }
  for (const key of exact.keys()) { const e = byWord.get(key); if (e) for (const c of e) cand.add(c); }
  for (const key of exactFold.keys()) { const e = byWord.get('~' + key); if (e) for (const c of e) cand.add(c); }
  // a masked word is tried only against entries of its exact length and first letter, plus the
  // long entries that are sought inside words; each entry only against the masked words that
  // proposed it (32 masked words per text at most: decoys cannot push the real one out)
  const maskedFor = new Map(), maskStarts = new Map();
  // the long entries indexed by their first letter, by their first two, and by the letter at each
  // of their first seven places: a masked window starts with the entry's first letter, or with
  // masks at the very start of the word only (see below), so only those entries can match
  const mi = masked.length ? maskAnyIndex(compiled.index.maskAny) : null;
  for (const r of masked) {
    const s = r.s;
    const add = (c) => { cand.add(c); let l = maskedFor.get(c); if (!l) maskedFor.set(c, (l = [])); l.push(r); };
    // an entry of the masked word's length can only match it letter for letter where no mask
    // stands: the others are dropped here (a name like proud_gay proposed hundreds of them)
    for (const c of compiled.index.maskWord.get(s.length + ':' + s[0]) ?? []) {
      let ok = true;
      for (let k = 1; k < s.length; k++) if (s[k] !== '*' && s[k] !== c.bare[k]) { ok = false; break; }
      if (ok) add(c);
    }
    const picked = new Set();
    // a window holds a mask, so it starts at the last mask or before, and holds five letters at
    // least; it starts with the entry's first letter, then its second letter or a mask
    const keys = new Set();
    for (let p = s[0] === '*' ? 1 : 0, end = Math.min(s.lastIndexOf('*'), s.length - MIN_ANYWHERE); p <= end; p++) {
      // a letter then a mask: the entry's third letter is known too, unless masked as well
      if (s[p] !== '*') keys.add(s[p + 1] !== '*' ? s.slice(p, p + 2) : s[p + 2] !== '*' ? s[p] + '?' + s[p + 2] : s[p]);
    }
    for (const key of keys) for (const c of (key.length === 1 ? mi.first : key.length === 3 ? mi.skip : mi.two).get(key) ?? []) picked.add(c);
    if (s[0] === '*') {
      // at most six masks: the first letter lies among the first seven places
      let j = 0;
      while (j < s.length && s[j] === '*') j++;
      if (j < s.length) for (const c of mi.at.get(j + ':' + s[j]) ?? []) picked.add(c);
    }
    for (const c of picked) if (c.bare.length <= s.length) add(c);
  }

  // only the candidates, in the order of the list, so both engines report matches the same way
  for (const c of [...cand].sort((a, b) => a.order - b.order)) {
    const m = c.match;
    // an entry whose three-letter pieces are not all in the text (hay, glued and its variants)
    // cannot be in it: checked on the set of pieces before scanning the whole text
    const g3 = (c.grams ??= gramsOf(c.bare, c.folded));
    const bareMay = hasAll(grams, g3[0]);
    // a strong word of four letters is sought inside words too when the real words that hold it are its
    // exceptions (entry.inside, from tools/inside_words.py: cyberfuck, assfukka)
    if (m === 'anywhere' && c.bare.length >= (c.entry.inside ? 4 : MIN_ANYWHERE)) {
      const inBare = bareMay && hay.includes(c.bare);
      const inFold = !c.entry.nofold && c.folded.length >= MIN_ANYWHERE && hasAll(grams, g3[1]) && foldHay.includes(c.folded);
      // the occurrences are found in the joined text, then traced back to their reading, in the
      // order of the readings: the same hits as a search reading by reading, without trying each
      // of thousands of readings
      for (const [on, h, needle, pass] of [[inBare, hay, c.bare, 'bare'], [inFold, foldHay, c.folded, 'folded']]) {
        if (!on) continue;
        const st = pass === 'bare' ? (hayStarts ??= startsOf(pool.map((r) => r.s))) : (foldStarts ??= startsOf(pool.map((r) => foldOf(r.s))));
        let P = h.indexOf(needle);
        while (P !== -1 && !full(c)) {
          const i = lastAtMost(st, P);
          const p = P - st[i];
          let r = pool[i];
          if (pass === 'folded') { const f = foldPool.get(i); if (f) r = f; else foldPool.set(i, (r = foldRuns(r))); }
          const at = r.at.slice(p, p + needle.length);
          const first = r.ends ? r.ends[p] : at[0];
          if (!excused(c, first, at[at.length - 1]) && (!c.entry.inside || plainInside(at))) hit(c, at, null, pass);
          P = h.indexOf(needle, P + 1);
        }
      }
    } else if (m === 'phrase') {
      // a slogan glued into one word: "whitepower", "xX_whitepower_Xx", "whitepower1999"
      // (not when the phrase glued is a real word of its language: doubled is not "double D")
      if (!c.excuses.includes(c.bare)) for (const e of exact.get(c.bare) ?? []) hit(c, e.r.at, [...e.w.how, 'glued-words'], 'phrase');
      // a long slogan inside a word: "iamwhitepower". Short ones never (race war, race warmup).
      if (c.bare.length >= MIN_GLUED_PHRASE && bareMay && hay.includes(c.bare)) {
        // allReadings ends pool: search hay from the first of them
        hayStarts ??= startsOf(pool.map((r) => r.s));
        const n0 = pool.length - allReadings.length;
        let P = n0 < pool.length ? hay.indexOf(c.bare, hayStarts[n0]) : -1;
        while (P !== -1 && !full(c)) {
          const i = lastAtMost(hayStarts, P);
          const p = P - hayStarts[i];
          const r = pool[i];
          const at = r.at.slice(p, p + c.bare.length);
          if (!excused(c, at[0], at[at.length - 1])) hit(c, at, [...howAt(at), 'glued-words'], 'phrase');
          P = hay.indexOf(c.bare, P + 1);
        }
      }
    } else if (m === 'word' || m === 'anywhere') {
      if (!policy.allowSet.has(c.bare)) for (const e of exact.get(c.bare) ?? []) hit(c, e.r.at, e.w.how, 'word');
      if (!c.entry.nofold && c.folded.length >= MIN_ANYWHERE) {
        for (const { r, w } of exactFold.get(c.folded) ?? []) {
          if (r.sq || !covered(r, r.at[0], r.at[r.at.length - 1], [...c.excuses, ...policy.allowBare])) { hit(c, r.at, w.how, 'word'); break; }
        }
      }
    }
    // a letter hidden behind a mask: n*gger. Long entries only, at most one mask in four letters.
    // a short word with one letter masked (f*g) may be fig or fog: held for a person, never refused
    if (masked.length && (m === 'anywhere' || m === 'word') && c.bare.length >= 3 && c.bare.length < MIN_ANYWHERE) {
      for (const r of maskedFor.get(c) ?? []) {
        if (r.s.length !== c.bare.length || r.s[0] === '*') continue;
        let stars = 0, ok = true;
        for (let k = 0; k < r.s.length; k++) {
          if (r.s[k] === '*') stars++;
          else if (r.s[k] !== c.bare[k]) { ok = false; break; }
        }
        if (ok && stars === 1 && r.sepMask === undefined) hit(c, r.at, [...howAt(r.at), 'masked-letters'], 'masked', 'review');
      }
    }
    if (masked.length && (m === 'anywhere' || m === 'word') && c.bare.length >= MIN_ANYWHERE) {
      const L = c.bare.length, most = Math.max(1, Math.floor(L / 4));
      for (const r of maskedFor.get(c) ?? []) {
        // only the windows that can match: a window holds a mask (so it starts at the last mask or
        // before) and starts with the entry's first letter, or with a mask at the very start of
        // the word (checked below)
        let starts;
        if (m === 'word') starts = r.s.length === L ? [0] : [];
        else {
          let fp = maskStarts.get(r);
          if (!fp) {
            maskStarts.set(r, (fp = new Map()));
            for (let k = 0, e = r.s.lastIndexOf('*'); k <= e; k++) {
              if (r.s[k] === '*') continue;
              let l = fp.get(r.s[k]);
              if (!l) fp.set(r.s[k], (l = []));
              l.push(k);
            }
          }
          starts = r.s[0] === '*' ? [0] : [];
          for (const p of fp.get(c.bare[0]) ?? []) if (p <= r.s.length - L) starts.push(p);
        }
        for (const p of starts) {
          // the first letter masked ("*igger"): only for entries of six letters or more, held
          const first = r.s[p] === '*';
          if (first && (p !== 0 || L < 6)) continue;
          // up to one mask in four letters; more only when every masked letter is a vowel (f*gg*t)
          let stars = 0, vowelsOnly = true, ok = true;
          for (let k = 0; k < L; k++) {
            const ch = r.s[p + k];
            if (ch === '*') { stars++; if (!VOWELS.test(c.bare[k])) vowelsOnly = false; if (stars > most && !vowelsOnly) { ok = false; break; } }
            else if (ch !== c.bare[k]) { ok = false; break; }
          }
          if (ok && stars > most && (!vowelsOnly || L - stars < 3)) ok = false;
          // a separator read as a mask ("t_rtle"): the two pieces must make the whole entry, the sign
          // standing for one of its vowels (bi_et_fier, arabe_et_fier are ordinary usernames)
          if (ok && r.sepMask !== undefined && (p !== 0 || L !== r.s.length || !VOWELS.test(c.bare[r.sepMask]))) ok = false;
          if (ok && stars) hit(c, r.at.slice(p, p + L), [...howAt(r.at.slice(p, p + L)), 'masked-letters'], 'masked', first ? 'review' : undefined);
        }
      }
    }
    if (m === 'phrase' && c.bare && bareMay && glued.includes(c.bare)) {
      let p = glued.indexOf(c.bare);
      while (p !== -1 && !full(c)) {
        if (seams.has(p) && seams.has(p + c.bare.length) && !acrossOr(orSeams, p, c.bare.length) && !phraseExcused(c, glued, seams, p, spaceSeams, tailSeams)) hit(c, gluedAt.slice(p, p + c.bare.length), null, 'phrase');
        p = glued.indexOf(c.bare, p + 1);
      }
    }
    if (m === 'phrase' && c.bare && bareMay) {
      for (const g of gluedAlts) {
        let p = g.s.indexOf(c.bare);
        while (p !== -1 && !full(c)) {
          if (g.seams.has(p) && g.seams.has(p + c.bare.length) && !acrossOr(g.ors, p, c.bare.length) && !phraseExcused(c, g.s, g.seams, p, g.spaces, g.tails)) hit(c, g.at.slice(p, p + c.bare.length), null, 'phrase');
          p = g.s.indexOf(c.bare, p + 1);
        }
      }
    }
  }

  // Readings tried only as a whole word against a whole entry, never inside a word: they are
  // rarer disguises, and a looser reading must not make innocent names collide.
  //  - written backwards ("god" for dog);
  //  - a whole word in one other alphabet: rough lookalikes (п for n), phonetic transliteration,
  //    the Russian keyboard layout;
  //  - two pieces of one word split by a space ("d og"), or glued behind a word people put in
  //    front ("iamdog"), held for a person when the entry is short;
  //  - the vowels removed ("dg"), held for a person, never refused.
  // Each variant keeps only its string; where it lies and how it was disguised are worked out
  // only when it matches something (most never do, and building them for every word cost time).
  const variants = [];
  const swaps = [];   // kept apart, so that the many swaps of a long message never crowd out the rest
  const fold = (x) => x.replace(/(.)\1+/g, '$1');
  for (const v of views) {
    if (variants.length >= 256) break;
    const r = v.primary;
    if (v.tok.to - v.tok.from > LONG_TOKEN) continue;
    // backwards: long words only, exactly, held for a person (a real surname read backwards can
    // spell a slur: Haggin, Gaff; measured on 238,358 real names). The wide reading (strict, kids)
    // reads them from five letters: 18 more real names held of 233,614. Six letters (reggin, toggaf)
    // are read against the hand-written hate words and the words a project adds only, with no
    // ordinary sense anywhere: sorgen ("worries") is negros backwards
    const revMin = policy.wide ? 5 : 6;
    if (r.s.length >= revMin) variants.push({ s: [...r.s].reverse().join(''), r, v, tag: 'reversed', rev: true, min: revMin, exactOnly: true, cap: 'review', sure: !policy.wide && r.s.length < 7 });
    // pig latin (urtletay, ananabay): the last one to three consonants before "ay" go back to the
    // front. Read only as the reversed six-letter words are, against the sure hate words and the
    // words a project adds, held for a person
    if (r.s.length >= 6 && r.s.endsWith('ay')) {
      const b = r.s.slice(0, -2);
      for (let k = 1; k <= 3 && b.length - k >= 3; k++) {
        if (/[aeiouy]/.test(b.slice(-k))) break;
        variants.push({ s: b.slice(-k) + b.slice(0, -k), r, v, tag: 'pig-latin', pig: k, min: 4, exactOnly: true, cap: 'review', sure: true });
      }
    }
    // two neighbouring letters swapped (ngiger), on a word of six letters or more in a message and
    // seven in a name (where real names live): read only as the reversed six-letter words are, held
    // for a person
    if (r.s.length >= (policy.mode === 'text' ? 6 : 7) && r.s.length <= 24 && /^[a-z]+$/.test(r.s)) {
      for (let i = 0; i + 1 < r.s.length; i++) {
        if (r.s[i] === r.s[i + 1]) continue;
        if (swaps.length < 256) swaps.push({ s: r.s.slice(0, i) + r.s[i + 1] + r.s[i] + r.s.slice(i + 2), r, v, tag: 'letters-swapped', swap: i, min: 6, exactOnly: true, cap: 'review', sure: true });
      }
    }
    // a whole-word entry glued to a usual word, in front or behind (iamdog, dogboy, xXdogXx)
    // (a number at the end of a username is left out first: dykeboy1999)
    const mD = /[0-9]{2,}$/.exec(r.s);
    for (const nG of mD ? [r.s.length, mD.index] : [r.s.length]) {
      if (nG < 4) continue;
      const sG = r.s.slice(0, nG);
      const heads = [0, ...t.glue.filter((g) => nG - g.length >= 3 && sG.startsWith(g)).map((g) => g.length)];
      for (const h of heads) {
        const tails = [0, ...t.glueEnd.filter((g) => nG - h - g.length >= 3 && sG.endsWith(g)).map((g) => g.length)];
        for (const e of tails) {
          if (!h && !e) continue;
          variants.push({ s: sG.slice(h, nG - e), r, v, tag: 'glued-words', cut: h, end: nG - e, min: 3, exactOnly: true, capShort: true });
        }
      }
    }
    // capitals inside a word mark where glued words meet (LordDog, ProudDog)
    if (r.s.length >= 6 && v.caps && v.caps.length) {
      let from = 0;
      for (const cut of [...v.caps, r.s.length]) {
        if (cut - from >= 3 && !(from === 0 && cut === r.s.length)) variants.push({ s: r.s.slice(from, cut), r, v, tag: 'glued-words', cut: from, end: cut, min: 3, exactOnly: true, capShort: true });
        from = cut;
      }
    }
    if (r.s.length >= 4 && !VOWELS.test(r.s) && /[a-z]{4}/.test(r.s)) variants.push({ s: r.s, r, v, tag: 'vowels-removed', skeleton: true, cap: 'review' });
    // a typo on purpose, on a whole word of six letters or more: held for a person
    // off in relaxed and standard, on in strict and kids (the wide reading) or with typos: true;
    // it holds about 350 more real names of 233,614 for a person (Parker, Tanner)
    // a number at the end (Turdle698) is left out of the comparison, as a username adds one
    if (policy.typos || policy.wide) {
      const core = r.s.replace(/[0-9]{2,}$/, '');
      if (core.length >= TYPO_MIN - 1 && core.length <= 24 && /^[a-z]+$/.test(core))
        variants.push(core === r.s ? { s: r.s, r, v, tag: 'one-letter-off', typo: true, cap: 'review' }
          : { s: core, r, v, tag: 'one-letter-off', typo: true, cap: 'review', cut: 0, end: core.length });
    }
    // digits at an end read as letters too (f49907, 7un73): whole word, hate words only (a
    // contextual one still wakes only where it would undisguised, a word of the bulk vocabulary
    // only where its language is declared), held
    if (v.numeric) for (const n of v.numeric) if (/^[a-z]{4,}$/.test(n.s)) variants.push({ s: n.s, r: n, v, tag: v.how.includes('leetspeak') ? null : 'leetspeak', min: 4, exactOnly: true, cap: 'review', hateOnly: true });
    // a word of a real writing system read through fancy-text fonts: whole word, held at most
    if (v.styledExact) variants.push({ s: v.styledExact.s, r: v.styledExact, v, tag: 'styled-letters', min: 3, cap: 'review' });
    // letters that run together on screen: rn for m, cl for d, vv for w, ri for n
    // (ri for n was tried: it refused the surname Bachri)
    if (r.s.length >= 3 && /rn|cl|vv/.test(r.s)) {
      const w = { s: '', at: [] };
      for (let k = 0; k < r.s.length; k++) {
        const two = r.s.slice(k, k + 2);
        const one = two === 'rn' ? 'm' : two === 'cl' ? 'd' : two === 'vv' ? 'w' : null;
        if (one) { w.s += one; w.at.push(r.at[k]); k++; } else { w.s += r.s[k]; w.at.push(r.at[k]); }
      }
      variants.push({ s: w.s, r: w, v, tag: 'letters-run-together', min: 4, exactOnly: true, cap: 'review', typed: r.s });
    }
    // a word whose letters come from one other alphabet (Latin letters may be mixed in for the
    // rough lookalikes; transliteration and keyboard layout need the whole word in that alphabet)
    let script = null, one = true, latin = false;
    for (let k = v.tok.from; k < v.tok.to; k++) {
      const x = items[k];
      if (!x.SL) continue;
      if (x.script === 'latin') { latin = true; continue; }
      if (script && x.script !== script) { one = false; break; }
      script = x.script;
    }
    if (one && script) {
      for (const [kind, how] of [['rough', 'mixed-scripts'], ['translit', 'transliterated'], ['keyboard', 'keyboard-layout']]) {
        if (latin && kind !== 'rough') continue;
        const table = t.whole[kind];
        const w = { s: '', at: [] };
        let ok = true;
        for (let k = v.tok.from; k < v.tok.to && ok; k++) {
          const x = items[k];
          if (!x.SL || x.script === 'latin') { if (x.az) { w.s += x.c; w.at.push(k); } continue; }
          const out = kind === 'rough' ? (x.az ? x.c : table[x.s]) : table[x.s];
          if (out === undefined || !/^[a-z]*$/.test(out)) { ok = false; break; }
          for (const ch of out) { w.s += ch; w.at.push(k); }
        }
        // transliteration and keyboard layout read real words of that language too (фагот is a
        // bassoon, при means near): held for a person, keyboard on five letters or more; rough
        // lookalikes refused only when Latin letters are mixed in
        if (ok && w.s.length >= (kind === 'keyboard' ? 5 : 3) && w.s !== r.s) variants.push({ s: w.s, r: w, v, tag: how, min: kind === 'keyboard' ? 5 : 3, cap: kind === 'rough' && latin ? undefined : 'review' });
      }
    }
  }
  // the end of a word after its apostrophe ("Hawaii's", "it's", "we'll") is no piece of the next one:
  // "it's past time" must not read Spast (measured on Civil Comments, 17 December 2026)
  const afterApostrophe = (vw) => {
    const at = items[vw.tok.from].i;
    return vw.tok.to - vw.tok.from <= 2 && at >= 2 && /['\u2019\u02bc\u2018`\u00b4]/.test(text[at - 1]) &&
      /\p{L}$/u.test(text.slice(Math.max(0, at - 3), at - 1));
  };
  for (let n = 0; n + 1 < views.length && variants.length < 256; n++) {
    if (afterApostrophe(views[n])) continue;
    // two pieces of a word, with a lone digit between them ("tur 6 tle") or not
    const gap = n + 2 < views.length && views[n + 1].tok.to - views[n + 1].tok.from === 1 && items[views[n + 1].tok.from].D;
    if (gap) {
      const a2 = views[n].primary, b2 = views[n + 2].primary;
      const len2 = a2.s.length + b2.s.length;
      if (a2.s && b2.s && len2 >= 3 && len2 <= 24) variants.push({ s: a2.s + b2.s, pair: [a2, b2], tag: 'split-word', min: 3, capShort: true });
    }
    const a = views[n].primary, b = views[n + 1].primary;
    const len = a.s.length + b.s.length;
    if (!a.s || !b.s || len < 3 || len > 24) continue;
    variants.push({ s: a.s + b.s, pair: [a, b], tag: 'split-word', min: 3, capShort: true });
  }
  const index = compiled.index;
  for (const v of [...variants.slice(0, 256), ...swaps]) {
    let found = null;
    const add = (list) => { if (list) for (const c of list) (found ??= new Set()).add(c); };
    if (v.skeleton) add(index.skeleton.get(v.s));
    else if (v.typo) {
      const cands = new Set();
      for (const c of index.typo.get(v.s) ?? []) cands.add(c);
      for (const d of deletions(v.s)) for (const c of index.typo.get(d) ?? []) cands.add(c);
      for (const c of cands) if (oneOff(v.s, c.bare)) (found ??= new Set()).add(c);
    }
    else {
      add(index.byWord.get(v.s));
      if (!v.exactOnly && v.s.length >= MIN_ANYWHERE) {
        const f = fold(v.s);
        if (f.length >= MIN_ANYWHERE) { const l = index.byWord.get('~' + f); if (l) for (const c of l) if (!c.entry.nofold) (found ??= new Set()).add(c); }
      }
    }
    if (!found) continue;
    for (const c of [...found].sort((x, y) => x.order - y.order)) {
      if ((c.match !== 'anywhere' && c.match !== 'word') || policy.allowSet.has(c.bare) || c.bare.length < (v.min ?? 3)) continue;
      // a letter off is read only against words that are certain: a typo of a word that is already a
      // collision, or a slur only in another language, is two doubts on top of each other (Niger);
      // nor against the bulk Wiktionary vocabulary, whose inflections are one letter from real
      // names (the Czech negryni, one letter from Negroni)
      // ...and two words are glued back together only for those words too: "ça va" is two words of
      // French, not the contextual cava; nor for a street spelling, itself a disguise ("5 hits" is not shitts)
      if ((v.typo || v.tag === 'split-word') && (c.entry.requires_locale || c.entry.ambiguous || c.entry.polysemous || /^(wikt|veille|native|spell)\./.test(String(c.id)))) continue;
      // ...nor cut out of glued words when it is a bulk-vocabulary word with an ordinary sense in its
      // own language, once that language is declared: with English declared, the Wiktionary noun
      // "transgender" is not hate inside transgendergirl or transgender4life
      if (v.tag === 'glued-words' && /^(wikt|veille|native)\./.test(String(c.id)) && /ordinary sense/.test(c.entry.collides_with ?? '') && policy.locale.includes(String(c.entry.lang))) continue;
      // ...and a word of the bulk vocabulary only where its language is declared (ji69 read jigg)
      if (v.hateOnly && (!(HATE_CODE.has(c.entry.category) || c.entry.category === 'custom') ||
        (/^(wikt|veille|native)\./.test(String(c.id)) && !policy.locale.includes(String(c.entry.lang))))) continue;
      if (v.sure && (c.entry.requires_locale || c.entry.ambiguous || c.entry.polysemous || c.entry.ordinary_in ||
        /^(wikt|veille|native)\./.test(String(c.id)) || !(HATE_CODE.has(c.entry.category) || c.entry.category === 'custom'))) continue;
      if (c.excuses.includes(v.s) || policy.allowBare.includes(v.s)) continue;
      // a word excused as a whole is not cut to find the entry again (therapist is not "the" + rapist)
      if (v.r && (c.excuses.includes(v.r.s) || policy.allowBare.includes(v.r.s))) continue;
      // a real word read as its letters running together is no disguise (click is not dick)
      if (v.typed && c.excuses.includes(v.typed)) continue;
      let cap = v.cap ?? (v.capShort && c.bare.length < MIN_ANYWHERE && !gluedSure(v, c) ? 'review' : undefined);
      if (v.pair && policy.mode === 'text') {
        // in a message, two ordinary words glued are not a slur cut in two ("in dogs",
        // "white skin"): not tried; anything else is held for a person, never refused
        if (v.s === c.bare && (c.entry.split_ordinary ?? []).includes(v.pair[0].s.length)) continue;
        cap = 'review';
      }
      const at = v.pair ? [...v.pair[0].at, ...v.pair[1].at] : v.rev ? [...v.r.at].reverse() : v.pig ? [...v.r.at.slice(-2 - v.pig, -2), ...v.r.at.slice(0, -2 - v.pig)] : v.swap != null ? [...v.r.at.slice(0, v.swap), v.r.at[v.swap + 1], v.r.at[v.swap], ...v.r.at.slice(v.swap + 2)] : (v.cut || v.end) ? v.r.at.slice(v.cut ?? 0, v.end ?? v.r.at.length) : v.r.at;
      const how = v.pair ? [v.tag] : v.tag ? [...v.v.how, v.tag] : [...v.v.how];
      hit(c, at, how, 'variant', cap);
    }
  }

  // entries written in another alphabet, matched on the text's own letters
  const scriptEntries = compiled.script;
  if (scriptEntries.length && items.some((x) => x.SL && !x.az)) {
    // positions are counted in UTF-16 units here, like indexOf: a letter outside the basic
    // plane takes two, and each of its units points back to the same stream item
    const unit = [];
    let s = '';
    // a Latin lookalike slipped into a word written mostly in Cyrillic ("а" swapped for "a") is
    // read as its Cyrillic twin
    const cyr = new Map();
    items.forEach((x, k) => { if (x.SL && owner[k] >= 0) { const o = cyr.get(owner[k]) ?? [0, 0]; o[x.script === 'cyrillic' ? 0 : 1]++; cyr.set(owner[k], o); } });
    let twins = false;
    items.forEach((x, k) => {
      if (!x.SL) return;
      let ch = x.s;
      if (x.script === 'latin' && t.twin[ch]) { const o = cyr.get(owner[k]); if (o && o[0] >= o[1]) { ch = t.twin[ch]; twins = true; } }
      s += ch;
      for (let q = 0; q < ch.length; q++) unit.push(k);
    });
    // a short entry must be a whole word, as in latin: the surname Маджидов stays free
    const starts = new Set(), ends = new Set();
    let u = 0;
    for (const tok of tokens) {
      while (u < unit.length && unit[u] < tok.from) u++;
      if (u >= unit.length || unit[u] >= tok.to) continue;
      let last = u;
      while (last + 1 < unit.length && unit[last + 1] < tok.to) last++;
      starts.add(u); ends.add(last + 1);
      const word = s.slice(u, last + 1);
      if (AR_ONLY.test(word)) {
        const pre = AR_PROCLITICS.find((x) => word.startsWith(x) && word.length - x.length >= 3);
        if (pre) starts.add(u + pre.length);
      } else if (HE_ONLY.test(word)) {
        const pre = word.match(HE_PREFIX)?.[0] ?? '';
        for (let q = 1; q <= pre.length; q++) {
          const rest = word.length - q;
          if (rest >= 4 || (rest === 3 && HE_THE.test(pre.slice(0, q)))) starts.add(u + q);
        }
      } else if (KO_ONLY.test(word)) {
        const suf = KO_PARTICLES.find((x) => word.endsWith(x) && word.length - x.length >= 4);   // two syllables at least
        // a verb ending in -지 takes the same particles (보지도 "without even seeing", 자지도): left alone
        if (suf && !word.slice(0, word.length - suf.length).endsWith(KO_JI)) ends.add(last + 1 - suf.length);
      }
      u = last + 1;
    }
    const letters = (c) => [...c.script].length;
    const sIdx = compiled.scriptIndex;
    const sc = new Set();
    for (const ch of s) { const e = sIdx.get(ch); if (e) for (const c of e) sc.add(c); }
    for (const c of [...sc].sort((a, b) => a.order - b.order)) {
      let p = s.indexOf(c.script);
      while (p !== -1 && !full(c)) {
        const whole = starts.has(p) && ends.has(p + c.script.length);
        const kept = (letters(c) >= MIN_ANYWHERE && !c.entry.whole_word) || whole;
        if (!kept && !(c.noSpace && letters(c) >= 2)) { p = s.indexOf(c.script, p + 1); continue; }
        const span = [...new Set(unit.slice(p, p + c.script.length))];
        const how = twins && span.some((k) => items[k].script === 'latin') ? ['mixed-scripts'] : [];
        // a spelling of another language of the same script (Persian ی and ک for Arabic ي and ك,
        // katakana for hiragana) also reads ordinary words of that language: held, not refused
        const cap = span.some((k) => items[k].sf) ? 'review' : undefined;
        if (kept) hit(c, span, how, 'script', cap);
        // Chinese, Japanese and Thai are written without spaces: a word of two characters or more
        // is also sought inside the text, held for a person (two characters often belong to a longer word)
        else if (c.noSpace && letters(c) >= 2) hit(c, span, how, 'script', 'review');
        p = s.indexOf(c.script, p + 1);
      }
    }
  }

  // numeric codes, matched like slogans: 1488, 14 88 and 14/88 count the same, 14880 does not
  const codes = compiled.codes;
  if (codes.length && items.some((x) => x.d09)) {
    let digits = '';
    const at = [], seamsD = new Set([0]);
    const glued = [];   // runs of four digits or more glued to a word: john1488, 1488john
    for (const tok of tokens) {
      let all = true;
      for (let k = tok.from; k < tok.to; k++) if (!items[k].d09) { all = false; break; }
      if (all) { for (let k = tok.from; k < tok.to; k++) { digits += items[k].c; at.push(k); } }
      else {
        digits += '\u0000'; at.push(tok.from);
        let a = tok.from;
        while (a < tok.to && items[a].d09) a++;
        if (a - tok.from >= 4) glued.push([tok.from, a]);
        let b = tok.to;
        while (b > tok.from && items[b - 1].d09) b--;
        if (tok.to - b >= 4 && b > a) glued.push([b, tok.to]);
      }
      seamsD.add(digits.length);
    }
    for (const c of codes) {
      let p = digits.indexOf(c.digits);
      while (p !== -1 && !full(c)) {
        if (seamsD.has(p) && seamsD.has(p + c.digits.length)) hit(c, at.slice(p, p + c.digits.length), [], 'code');
        p = digits.indexOf(c.digits, p + 1);
      }
      // glued to a word, a code of four digits or more is held for a person (years and numbers look alike)
      if (c.digits.length >= 4) {
        for (const [a, b] of glued) {
          let run = '';
          for (let k = a; k < b; k++) run += items[k].c;
          if (run === c.digits) hit(c, Array.from({ length: b - a }, (_, q) => a + q), ['glued-words'], 'code', 'review');
        }
      }
    }
  }

  // symbols, matched on the text as written: 卐, ϟϟ, ᛋᛋ ; and the echo around a name, (((name)))
  if (compiled.symbols.length) {
    const raw = String(text ?? '');

    for (const c of compiled.symbols) {
      if (c.match === 'echo') {
        // three brackets of any kind (fullwidth, ornamental, superscript), spaces allowed between them
        for (const m of raw.matchAll(ECHO)) hit(c, itemsIn(m.index, m.index + m[0].length), [], 'symbol');
        continue;
      }
      let p = raw.indexOf(c.term);
      while (p !== -1 && !full(c)) { hit(c, itemsIn(p, p + c.term.length), [], 'symbol'); p = raw.indexOf(c.term, p + 1); }
    }
  }

  // names a stranger must not take: reserved words, and protected names written with lookalikes
  const byCategory = (category, id) => ({ id, entry: { id, category, severity: 4 }, match: 'name' });
  if (policy.reservedBare.size) {
    for (const v of views) for (const r of v.all) {
      if (policy.reservedBare.has(r.s)) { hit(byCategory('reserved', 'reserved.' + r.s), r.at, v.how, 'reserved'); break; }
    }
  }
  if (policy.protectBare.size) {
    const trimmedGlued = glued.replace(/^[^a-z]+|[^a-z]+$/g, '');
    const candidates = new Set([glued, trimmedGlued]);
    if (views.length === 1) for (const r of views[0].all) candidates.add(r.s);   // every reading: paypaI is also paypal
    for (const g of candidates) {
      const original = policy.protectBare.get(g);
      if (original === undefined) continue;
      const plain = folded(String(text)).normalize('NFC').replace(/[\s._-]+/g, '');
      const lookalike = plain !== original.toLowerCase().replace(/[\s._-]+/g, '');
      hit(byCategory(lookalike ? 'impersonation' : 'reserved', (lookalike ? 'impersonation.' : 'reserved.') + g),
        gluedAt, lookalike ? [...reasons] : [], lookalike ? 'impersonation' : 'reserved');
    }
  }
  // personal data in a name: an e-mail address, a link, a phone number
  if ((policy.categories['personal-data'] ?? 'allow') !== 'allow') {
    const raw = String(text ?? '').slice(0, MAX_INPUT * 2);
    const found = [];
    // e-mails and links never contain spaces: they are sought in chunks of at most 320 characters,
    // which bounds the work whatever the input (a 4,096-letter word made these patterns quadratic)
    for (const chunk of raw.matchAll(/\S{1,320}/g)) {
      for (const [kind, re] of PERSONAL) {
        if (kind === 'phone' || (kind === 'email' && !chunk[0].includes('@')) || (kind === 'link' && !chunk[0].includes('.'))) continue;
        for (const m of chunk[0].matchAll(re)) found.push([kind, chunk.index + m.index, chunk.index + m.index + m[0].length]);
      }
    }
    for (const m of raw.matchAll(PERSONAL[2][1])) found.push(['phone', m.index, m.index + m[0].length]);
    for (const [kind, a, b] of found) {
      const at = itemsIn(a, b);
      if (at.length) hit(byCategory('personal-data', 'personal.' + kind), at, [], 'personal-data');
    }
  }

  // a word spelled in flag letters: each long run of regional indicators read again as letters, alone
  if (!flagLetters) {
    for (const [a, b] of flagRuns(text, t)) {
      const sub = find(text.slice(a, b), compiled, policy, t, true);
      for (const m of sub.matches) {
        const key = m.id + ':' + (m.start + a) + ':' + (m.end + a);
        if (seen.has(key)) continue;
        seen.add(key);
        matches.push({ ...m, start: m.start + a, end: m.end + a });
      }
      for (const r of sub.reasons) reasons.add(r);
    }
  }
  if (policy.mode === 'text' && !flagLetters) excusedIn(text, matches);
  if (policy.mode === 'text' && t.phrases.length && !flagLetters) phrasePass(text, items, tokens, policy, t, matches);
  return { matches, reasons: [...reasons] };
}

// A word inside a longer ordinary phrase, written out in plain letters, is excused in a message
// ("faggots and peas", a British dish): never in a name, never disguised (f4ggots is no word of the
// phrase), and only when the whole phrase lies around it (excused_in, tools/build_data.py)
function excusedIn(text, matches) {
  if (!matches.some((m) => m.entry?.entry?.excused_in)) return;
  const words = [];
  let w = '', from = 0, i = 0;
  for (const ch of text + ' ') {
    if (isL(ch) || isM(ch)) { if (!w) from = i; w += ch; } else if (w) { words.push([w.normalize('NFC').toLowerCase(), from, i]); w = ''; }
    i += ch.length;
  }
  for (let k = matches.length - 1; k >= 0; k--) {
    const m = matches[k], xs = m.entry?.entry?.excused_in;
    if (!xs) continue;
    const inside = xs.some((x) => {
      const ws = x.split(' ');
      for (let a = 0; a + ws.length <= words.length; a++)
        if (words[a][1] <= m.start && words[a + ws.length - 1][2] >= m.end && ws.every((y, j) => words[a + j][0] === y)) return true;
      return false;
    });
    if (inside) matches.splice(k, 1);
  }
}

// The sentence rules (phrases.mjs) over the words of the text, each word read like the matcher
// reads it (leetspeak undone, lookalikes folded). Their matches join the others.
// Arabic as the rules write it: no vowel marks or stretching, one alef, ى as ي, ة as ه,
// a letter typed three times or more counted once ("وسسسخ" is "وسخ")
const AR_LETTER = /[\u0600-\u06ff]/;
function arabicFold(w) {
  if (!AR_LETTER.test(w)) return w;
  return w.replace(/[\u064b-\u065f\u0670\u0640]/g, '').replace(/[\u0623\u0625\u0622\u0671]/g, '\u0627')
    .replace(/\u0649/g, '\u064a').replace(/\u0629/g, '\u0647').replace(/\u0624/g, '\u0648').replace(/\u0626/g, '\u064a')
    .replace(/\u06a9/g, '\u0643').replace(/\u06cc/g, '\u064a').replace(/(.)\1{2,}/gu, '$1');
}

// Arabizi, Arabic written in latin letters and digits, has no settled spelling: "I'll kill you" is
// n9tlk, nqatlek, ngatlek, e2tlak. Its reading here is its consonants: vowels, w, y and the ain (3)
// left out, kh x, sh and ch c, the qaf in all its letters (q 9 g gh 8 2) q, 7 h, 5 x, 6 t, letters
// doubled once. Marked with # so that no word of another language reads the same. The Arabic rules
// write their Arabizi words this way (tools that build them use the same steps).
function arabiziSkeleton(w) {
  const b = w.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  if (!/^[a-z0-9']+$/.test(b) || !/[a-z]/.test(b)) return null;
  const s = b.replace(/'/g, '').replace(/kh/g, 'x').replace(/sh|ch/g, 'c').replace(/gh/g, 'q').replace(/dj/g, 'j')
    .replace(/ph/g, 'f').replace(/[aeiouyw3]/g, '').replace(/[9g82]/g, 'q')
    .replace(/7/g, 'h').replace(/5/g, 'x').replace(/6/g, 't').replace(/[0-9]/g, '').replace(/(.)\1+/g, '$1');
  return s.length >= 2 ? '#' + s : null;
}

function phrasePass(text, items, tokens, policy, t, matches) {
  // the rules of the project's languages, or of every language when none is declared
  const langs = policy.locale.length ? t.phrases.filter((L) => policy.locale.includes(L.lang)) : t.phrases;
  // latin words are also read as Arabizi when the Arabic rules are read
  const arabizi = langs.some((L) => L.lang === 'ar');
  const words = [];
  let prevEnd = 0;
  for (const tok of tokens) {
    if (words.length >= MAX_PHRASE_WORDS) break;
    // a question or exclamation mark glued to the end of a word ("you?") is punctuation here, not
    // a masked letter: it is left to the separator, where it marks the question
    let to = tok.to;
    while (to - tok.from > 1 && '?!.'.includes(text.slice(items[to - 1].i, items[to - 1].j))) to--;
    const start = items[tok.from].i, end = items[to - 1].j;
    const all = [...new Set(readings(items, tok.from, to, t, 4).map((r) => r.s).filter(Boolean))];
    // the word as written is a reading too: the readings fold other scripts into latin lookalikes
    // (an Arabic word can read as "o"), and the rules of those languages are written in their script
    const raw = text.slice(start, end).normalize('NFC').toLowerCase();
    if (!all.includes(raw)) all.push(raw);
    const af = arabicFold(raw);
    if (af !== raw && !all.includes(af)) all.push(af);
    if (arabizi) { const az = arabiziSkeleton(raw); if (az) all.push(az); }
    const rs = all.filter((x) => !x.includes('*')), masked = all.filter((x) => x.includes('*'));
    let leet = false;
    // a letter of another script is a disguise only among latin letters ("kіll" with a Cyrillic і),
    // not in a word written in that script
    let latinL = false, otherL = false;
    for (let k = tok.from; k < to; k++) {
      if (items[k].leet) leet = true;
      if (items[k].SL && items[k].script !== 'latin') otherL = true;
      else if (items[k].az) latinL = true;
    }
    if (latinL && otherL) leet = true;
    words.push({ rs, masked, start, end, sep: text.slice(prevEnd, start), leet: leet || masked.length > 0 });
    prevEnd = end;
  }
  layout(words, text.slice(prevEnd));
  // a swear word said as an exclamation, to no one ("putain, je suis nul"): judged as profanity,
  // whatever its entry says (a word list cannot know it was not aimed at a woman)
  const excl = exclamations(langs, words);
  if (excl.size) {
    let prof = own(policy.categories, 'profanity') ? policy.categories.profanity : 'allow';
    for (let k = matches.length - 1; k >= 0; k--) {
      const m = matches[k];
      if (m.pass === 'sentence') continue;
      const w = [...excl].find((n) => words[n].start <= m.start && m.end <= words[n].end);
      if (w === undefined) continue;
      let rule = prof;
      rule = ruleAt(rule, m.severity ?? 4);
      if (rule === 'allow') { matches.splice(k, 1); continue; }
      if (RANK[rule] < RANK[m.action]) m.action = rule;
      m.category = 'profanity';
    }
  }
  for (const p of phraseMatches(langs, words, text)) {
    let rule = own(policy.categories, p.rule.category) ? policy.categories[p.rule.category] : 'allow';
    rule = ruleAt(rule, p.rule.severity);
    if (rule === 'allow') continue;
    let action = rule;
    if (p.doubt && RANK[action] > RANK[policy.phraseDoubt]) action = policy.phraseDoubt;
    if (action === 'allow') continue;
    const start = words[p.from].start, end = words[p.to - 1].end;
    // rules of the same family on overlapping words: one report, the widest at the strictest action.
    // A match inside another at least as strict is dropped; a match a new one covers, not stricter, is replaced.
    const cat = p.rule.category;
    if (matches.some((m) => m.pass === 'sentence' && m.category === cat && m.start <= start && m.end >= end && RANK[m.action] >= RANK[action])) continue;
    for (let k = matches.length - 1; k >= 0; k--) {
      const m = matches[k];
      if (m.pass === 'sentence' && m.category === cat && m.start >= start && m.end <= end && RANK[m.action] <= RANK[action]) matches.splice(k, 1);
    }
    let leet = false;
    for (let k = p.from; k < p.to; k++) if (words[k].leet) leet = true;
    matches.push({ id: p.rule.id, category: p.rule.category, severity: p.rule.severity, action,
      start: words[p.from].start, end: words[p.to - 1].end, how: leet ? ['leetspeak'] : [], pass: 'sentence',
      entry: { term: p.rule.id, entry: { category: p.rule.category } }, doubt: p.doubt && action !== rule });
  }
}

const OPEN = '(\uFF08\u2768\u276A\u2985\u2E28\uFE59\u207D\u208D', CLOSE = ')\uFF09\u2769\u276B\u2986\u2E29\uFE5A\u207E\u208E';
const ECHO = new RegExp(`(?:[${OPEN}] ?){3}[^${OPEN}${CLOSE}]{1,64}?(?: ?[${CLOSE}]){3}`, 'gu');

const PERSONAL = [
  // bounded to the real limits (64 before the @, 63 per domain label): linear whatever the input.
  // The same patterns, written the same way, as the Python engine: a letter or digit is \p{L}\p{N}.
  ['email', /(?<![\p{L}\p{N}_])[\p{L}\p{N}][\p{L}\p{N}_.%+-]{0,63}@[\p{L}\p{N}][\p{L}\p{N}-]{0,62}(?:\.[\p{L}\p{N}-]{1,63}){0,8}\.\p{L}{2,24}/gu],
  ['link', /(?<![\p{L}\p{N}_])(?:https?:\/\/|www\.)\S{1,300}|(?<![\p{L}\p{N}_-])[\p{L}\p{N}-]{1,63}\.(?:com|net|org|io|gg|co|me|tv|xyz|app|dev|fr|de|uk|ru|info|biz|link|ly)(?![\p{L}\p{N}_])/giu],
  ['phone', /(?:\+?\d[\s.()-]?){7,15}\d/g],
];

// ------------------------------------------------------------------ the guard

// ------------------------------------------------------------------ reasons, fingerprints, fields

const HATE_CODE = new Set(['racism', 'antisemitism', 'religious', 'homophobia', 'transphobia', 'ableism', 'misogyny',
  'extremism', 'incitement', 'hate']);
// sentence rules: one code per family (phrases.mjs)
const PHRASE_CODE = { threat: 'THREAT', 'sexual-threat': 'SEXUAL_THREAT', 'self-harm': 'SELF_HARM_INCITEMENT',
  intimidation: 'INTIMIDATION', dehumanization: 'DEHUMANIZATION', 'identity-attack': 'IDENTITY_ATTACK', harassment: 'INSULT', grooming: 'GROOMING' };
const DISGUISES = new Set(['leetspeak', 'mixed-scripts', 'invisible-characters', 'styled-letters', 'letter-separators',
  'masked-letters', 'upside-down', 'spelled-letters', 'right-to-left', 'symbols-for-letters', 'reversed', 'pig-latin', 'letters-swapped', 'transliterated',
  'keyboard-layout', 'vowels-removed', 'letters-run-together', 'split-word', 'one-letter-off']);

// Disguises of the letters themselves, which no innocent word or name is ever written with (a masked
// letter, a word backwards or one letter off may still be an ordinary word: they stay held)
const STRONG_DISGUISES = new Set(['leetspeak', 'mixed-scripts', 'invisible-characters', 'styled-letters', 'letter-separators',
  'upside-down', 'symbols-for-letters']);

// One code per verdict, for logs, metrics and the message shown to the user: why, never which word.
function reasonCode(verdict, matches, reasons) {
  if (verdict === 'allow') return null;
  const m = matches.find((x) => x.action === verdict);
  if (m) {
    const disguised = m.how.some((h) => DISGUISES.has(h)) ? '_DISGUISED' : '';
    if (m.category === 'reserved') return 'RESERVED';
    if (m.category === 'impersonation') return 'IMPERSONATION';
    if (m.category === 'personal-data') return 'PERSONAL_DATA';
    if (PHRASE_CODE[m.category]) return PHRASE_CODE[m.category] + (verdict === 'review' && m.doubt ? '' : disguised);
    // a hate word held only because it may be innocent (Van Dyke, a typo read wide): its own code, so
    // that a dashboard counting HATE does not count surnames
    if (HATE_CODE.has(m.category)) return verdict === 'review' && m.doubt ? 'POSSIBLE_HATE' : 'HATE' + disguised;
    if (m.category === 'custom') return 'CUSTOM' + disguised;
    return 'OFFENSIVE' + disguised;
  }
  if (reasons.includes('control-characters')) return 'CONTROL_CHARACTERS';
  if (reasons.includes('truncated')) return 'TOO_LONG';
  return 'DISGUISE_ATTEMPT';
}

// The text with every character of these spans but spaces replaced by a star (one star per
// character, counted in code points, so that JavaScript and Python give the same string).
const MASK_KEEP = ' \t\n\r\f\v\u00a0\u3000';
function maskSpans(text, spans) {
  const hide = new Uint8Array(text.length);
  for (const m of spans) for (let i = Math.max(0, m.start); i < Math.min(text.length, m.end); i++) hide[i] = 1;
  let out = '';
  for (let i = 0; i < text.length;) {
    const cp = text.codePointAt(i), n = cp > 0xffff ? 2 : 1;
    const ch = text.slice(i, i + n);
    out += hide[i] && !MASK_KEEP.includes(ch) ? '*' : ch;
    i += n;
  }
  return out;
}

// FNV-1a, 64 bits, as 16 hexadecimal digits: the same in JavaScript and Python, no dependency.
function fnv64(s) {
  let h = 0xcbf29ce484222325n;
  for (const b of new TextEncoder().encode(s)) { h ^= BigInt(b); h = (h * 0x100000001b3n) & 0xffffffffffffffffn; }
  return h.toString(16).padStart(16, '0');
}

// Fields whose value is a name (checked in name mode); every other field is text.
// (compared without case, "_" or "-": first_name, firstName, First-Name are one field)
const NAME_FIELDS = new Set(['username', 'user', 'login', 'handle', 'name', 'displayname', 'nickname', 'nick', 'gamertag',
  'tag', 'screenname', 'title', 'firstname', 'lastname', 'givenname', 'familyname', 'fullname', 'surname', 'middlename']);
const isNameField = (k) => NAME_FIELDS.has(String(k).toLowerCase().replace(/[_-]/g, ''));

// Compiled entries and their indexes, so that a name is only tried against the entries it could
// possibly contain.
function compileLayer(entries, t, startOrder) {
  const list = entries.map((e, k) => {
    const c = compileEntry(e, t);
    c.excuses = c.exceptions.filter(Boolean);
    c.order = startOrder + k;
    return c;
  });
  const searchable = list.filter((c) => c.match === 'anywhere' || c.match === 'word' || c.match === 'phrase');
  const idx = { byWord: new Map(), tri: new Map(), maskWord: new Map(), maskAny: [], skeleton: new Map(), typo: new Map() };
  const put = (m, k, c) => { if (!m.has(k)) m.set(k, []); const l = m.get(k); if (l[l.length - 1] !== c) l.push(c); };
  const hate = new Set(t.data.categories?.hate ?? []);
  for (const c of searchable) {
    put(idx.byWord, c.bare, c);
    if (c.folded.length >= MIN_ANYWHERE) put(idx.byWord, '~' + c.folded, c);
    if (c.match !== 'word') for (const k of new Set([c.bare, c.folded])) if (k.length >= 3) put(idx.tri, k.slice(0, 3), c);
    if (c.match !== 'phrase' && c.bare.length >= 3) {
      if (c.match === 'anywhere' && c.bare.length >= MIN_ANYWHERE) idx.maskAny.push(c);
      else put(idx.maskWord, c.bare.length + ':' + c.bare[0], c);
    }
    // (a project's own words, category custom, are read as closely as the worst slurs)
    if (c.match === 'phrase' || !(hate.has(c.entry.category) || c.entry.category === 'custom') || (c.entry.severity ?? 4) < 4) continue;
    // consonant skeletons of hate entries of four letters or more, for words written without vowels
    if (c.bare.length >= 4) {
      const sk = c.bare.replace(/[aeiouy]/g, '');
      if (sk.length >= 4 && sk !== c.bare) put(idx.skeleton, sk, c);
    }
    // one letter off (a typo made on purpose): the one-letter deletions of hate slurs of six letters or more
    if (c.bare.length >= TYPO_MIN) {
      for (const d of deletions(c.bare)) put(idx.typo, d, c);
      put(idx.typo, c.bare, c);
    }
  }
  const script = list.filter((c) => c.match === 'script' && c.script);
  const scriptIndex = new Map();
  for (const c of script) {
    c.noSpace = [...c.script].every((ch) => U.nospace && inRanges(cpOf(ch), U.nospace));
    const first = [...c.script][0];
    if (!scriptIndex.has(first)) scriptIndex.set(first, []);
    scriptIndex.get(first).push(c);
  }
  return { list, index: idx, script, scriptIndex,
    codes: list.filter((c) => c.match === 'code' && c.digits), symbols: list.filter((c) => c.match === 'symbol' || c.match === 'echo') };
}

// The shared base with a guard's own entries laid over it, and its removals taken out.
function layered(base, extra, removed) {
  const live = (c) => !removed.has(String(c.id)) && !removed.has(String(c.term));
  const plain = !removed.size;
  const both = (b, e) => ({
    get(k) {
      const x = b.get(k), y = e.get(k);
      if (plain && !y) return x;
      if (!x && !y) return undefined;
      const out = [];
      if (x) for (const c of x) if (live(c)) out.push(c);
      if (y) for (const c of y) if (live(c)) out.push(c);
      return out;
    },
  });
  const join = (a, b) => (plain && !b.length ? a : [...a, ...b].filter(live));
  const index = {};
  for (const k of ['byWord', 'tri', 'maskWord', 'skeleton', 'typo']) index[k] = both(base.index[k], extra.index[k]);
  index.maskAny = join(base.index.maskAny, extra.index.maskAny);
  return {
    get list() { return join(base.list, extra.list); },
    index,
    script: join(base.script, extra.script),
    scriptIndex: both(base.scriptIndex, extra.scriptIndex),
    codes: join(base.codes, extra.codes),
    symbols: join(base.symbols, extra.symbols),
  };
}

function createGuardWith(BASE, options = {}) {
  const t = own(options, 'data') && options.data ? compileData(options.data) : BASE;
  let policy = mergePolicy(options, t.data);
  let compiled = null;
  let codeSet = null;   // every entry as bare letters, for safe codes; rebuilt with the list

  // The entries are compiled once per set of languages and packs and shared by every guard that
  // uses them (a platform may hold one guard per community); what a guard adds, removes or allows
  // is laid over that shared base, so changing it costs milliseconds, not a recompilation.
  const rebuild = () => {
    const packs = own(options, 'packs') ? options.packs ?? [] : [];
    const key = (policy.languages ? policy.languages.join(',') : '*') + '|' + packs.map((p) => String(p.lang) + ':' + p.entries.length).join(',');
    t.layers ??= new Map();
    let base = t.layers.get(key);
    if (!base || base.packs.length !== packs.length || base.packs.some((p, k) => p !== packs[k])) {
      const entries = [...t.data.entries, ...packs.flatMap((p) => (p && p.entries) || [])]
        .filter((e) => !policy.languages || !e.lang || e.category === 'extremism' ||   // nazi slogans travel across languages
          policy.languages.includes(String(e.lang).toLowerCase()));
      base = compileLayer(entries, t, 0);
      base.packs = packs;
      if (t.layers.size > 16) t.layers.clear();
      t.layers.set(key, base);
    }
    const extra = compileLayer(policy.add.map(validate), t, base.list.length);
    const removed = new Set(policy.remove.map(String));
    policy.allowBare = policy.allow.map((x) => bareTerm(x, t)).filter(Boolean);
    policy.allowSet = new Set(policy.allowBare);
    codeSet = null;   // the safe-code word set follows the list
    policy.reservedBare = new Set(policy.reserved.map((x) => bareTerm(x, t)).filter(Boolean));
    policy.protectBare = new Map(policy.protect.map((x) => [bareTerm(x, t), String(x)]).filter(([b]) => b));
    compiled = layered(base, extra, removed);
  };

  const validate = (e, k) => {
    if (!e || typeof e !== 'object' || typeof e.term !== 'string' || !e.term.trim() || e.term.length > 200)
      throw new SlurguardError('BAD_ENTRY', 'an added entry needs a "term" (a string of 1 to 200 characters)', 'add');
    if (e.category !== undefined && typeof e.category !== 'string') throw new SlurguardError('BAD_ENTRY', '"category" must be a string', 'add');
    // a category of your own is allowed (brand, then categories: { brand: 'review' }), but one a
    // letter or two away from a built-in one is a typo that would be kept silently
    if (isStr(e.category) && e.category !== 'custom') {
      const builtIn = Object.keys(t.data.presets.standard.categories);
      if (!builtIn.includes(e.category) && closest(e.category, builtIn))
        throw new SlurguardError('BAD_ENTRY', `unknown category "${e.category}"${didYouMean(e.category, builtIn)} (a category of your own needs a name of its own)`, 'add');
    }
    if (e.severity !== undefined && ![1, 2, 3, 4].includes(e.severity)) throw new SlurguardError('BAD_ENTRY', '"severity" must be 1, 2, 3 or 4', 'add');
    if (e.match !== undefined && !MATCH_KINDS.has(e.match)) throw new SlurguardError('BAD_ENTRY', 'unknown "match"', 'add');
    if (e.exceptions !== undefined && !(Array.isArray(e.exceptions) && e.exceptions.every((x) => typeof x === 'string')))
      throw new SlurguardError('BAD_ENTRY', '"exceptions" must be a list of strings', 'add');
    const out = { category: 'custom', severity: 4, ...e };
    out.id = String(e.id ?? `custom.${String(k ?? 0)}`);   // never the term itself
    return out;
  };

  rebuild();

  // every entry of every kind and language, as bare letters, for codes: a random code may
  // collide with anything, and regenerating costs nothing, so nothing is spared here
  const codeWords = () => {
    if (!codeSet) {
      codeSet = new Set(t.data.code_blocklist ?? []);
      for (const c of compiled.list) {
        for (const k of [c.bare, c.folded]) if (k && k.length >= 3) codeSet.add(k);
        // the same word without its vowels (FCK, NGGR): the default alphabet has none
        if (c.bare.length >= 4) {
          const sk = c.bare.replace(/[aeiouy]/g, '');
          if (sk.length >= 3 && sk !== c.bare) { codeSet.add(sk); codeSet.add(sk.replace(/(.)\1+/g, '$1')); }
        }
      }
    }
    return codeSet;
  };

  const run = (text, opts = {}) => {
    // a missing or non-string value is an error, never a silent allow (a JSON body without the field)
    if (typeof text !== 'string') throw new SlurguardError('BAD_VALUE', `the text must be a string, not ${text === null ? 'null' : typeof text}`, 'text');
    let p = opts.mode ? { ...policy, mode: opts.mode } : policy;
    if (p.mode === 'text' && p.guessLocale && !p.locale.length) {
      const langs = guessLanguage(text, t);
      // the guess only wakes the words of those languages: it silences nothing (ordinary_in, the sentence
      // rules of other languages and the holds of a project without a language stay as they are)
      if (langs) p = { ...p, wake: withFamilies(langs) };
    } else if (p.mode === 'name' && p.guessLocale && !p.locale.length) {
      // a name's script wakes the words of its language, never a word that is also a name or a place
      // (عبيد, a slur and the first name Obaid; عبد, which begins many names): in a name it is that name first
      const langs = guessScript(text);
      if (langs) p = { ...p, wake: withFamilies(langs), byScript: true };
    }
    const { matches, reasons } = find(text, compiled, p, t);
    let verdict = 'allow';
    for (const m of matches) if (RANK[m.action] > RANK[verdict]) verdict = m.action;
    // a text longer than the budget was judged on its beginning only: never let it through unseen
    if (reasons.includes('truncated') && RANK.review > RANK[verdict]) verdict = 'review';
    // a control character (backspace and the like) has no place in a name or a message: some
    // screens erase the letter before it, so what is shown is not what was checked
    if (reasons.includes('control-characters') && RANK.review > RANK[verdict]) verdict = 'review';
    const evasive = reasons.includes('invisible-characters') || reasons.includes('mixed-scripts');
    if (evasive && RANK[p.evasive] > RANK[verdict]) verdict = p.evasive;
    return { verdict, matches, evasive, reasons, text };
  };

  // The result as it is returned; a masked verdict carries the text to show, every masked word
  // replaced by stars (one per character, spaces kept), so a client never cuts it out itself.
  const result = (r, withTerm) => {
    const o = { verdict: r.verdict, code: reasonCode(r.verdict, r.matches, r.reasons), matches: r.matches.map((m) => pub(m, withTerm)), evasive: r.evasive, reasons: r.reasons };
    if (r.verdict === 'mask') o.masked = maskSpans(r.text, r.matches.filter((m) => m.action === 'mask'));
    return o;
  };

  const pub = (m, withTerm) => {
    const o = { id: m.id, category: m.category, severity: m.severity, action: m.action,
      start: m.start, end: m.end, how: m.how, pass: m.pass };
    if (withTerm) o.term = m.entry.term ?? m.id;   // reserved, impersonation, personal data have no term
    return o;
  };

  return {
    /** The version of the built-in data (12 hexadecimal digits): log it next to verdicts, so that a
     *  change of verdicts after an update can be traced to the list that gave them. */
    dataVersion: t.data.data_version ?? null,
    /** The verdict for a name or a short text: allow, review or refuse, and why. Never echoes the word. */
    check(text, opts) {
      return result(run(text, opts), false);
    },
    /** Same as check, with the listed term of every match, for logs only you read. */
    explain(text, opts) {
      return result(run(text, opts), true);
    },
    /** What to tell the person who typed it, in their language (en, fr, es, de, pt, it): never the
     *  word itself. Null when the verdict is allow. */
    message(result, lang = 'en', mode = 'name') {
      if (!result || result.verdict === 'allow') return null;
      const table = t.data.messages ?? {};
      const m = table[String(lang).toLowerCase().split(/[-_]/)[0]] ?? table.en ?? {};
      return m[(mode === 'text' ? 'text.' : 'name.') + result.verdict] ?? null;
    },
    /** A stable key for what a text spells once its disguise is undone: "p1n3apple" and "pіneapple"
     *  give the same one. Count distinct attempts per account to see someone probing the filter. */
    fingerprint(text) {
      const st = stream(String(text ?? '').slice(0, 32 * MAX_INPUT), t, MAX_INPUT).items;
      const r = readings(st, 0, st.length, t, 1)[0];
      return 'sg1-' + fnv64(r.s.replace(/\*/g, '').replace(/(.)\1+/g, '$1'));
    },
    /** A whole profile at once: each field in its own mode (names in name mode, the rest as text),
     *  and the name fields read together, which catches a slur split between two of them (held at
     *  most). `modes` overrides the mode of a field. */
    checkFields(record, opts = {}) {
      if (!record || typeof record !== 'object' || Array.isArray(record)) throw new SlurguardError('BAD_VALUE', 'checkFields takes an object of fields', 'record');
      const modes = opts.modes ?? {};
      const fields = {};
      let verdict = 'allow';
      const names = [];
      // a Map is read like an object (Python reads any mapping); Object.keys would see none of it
      const pairs = record instanceof Map ? [...record].map(([k, v]) => [String(k), v]) : Object.keys(record).map((k) => [k, record[k]]);
      for (const [k, v] of pairs) {
        if (v === null || v === undefined) continue;
        // a field sent as a list or an object (["slur"] from a JSON body) is an error, never skipped
        if (typeof v !== 'string') throw new SlurguardError('BAD_VALUE', 'a field must be a string (or null)', k);
        const mode = own(modes, k) ? modes[k] : isNameField(k) ? 'name' : 'text';
        if (mode !== 'name' && mode !== 'text') throw new SlurguardError('BAD_VALUE', 'a field mode must be "name" or "text"', 'modes.' + k);
        const r = this.check(v, { mode });
        fields[k] = r;
        if (RANK[r.verdict] > RANK[verdict]) verdict = r.verdict;
        if (mode === 'name' && v.trim()) names.push(v);
      }
      let cross = null;
      if (names.length > 1) {
        const r = this.check(names.join(''), { mode: 'name' });
        if (r.verdict !== 'allow' && RANK[r.verdict] > RANK[verdict]) {
          cross = { ...r, verdict: 'review', code: r.code };
          verdict = 'review';
        }
      }
      return { verdict, fields, cross };
    },
    /** Learn from moderators' decisions without ever applying anything: what to allow (names the
     *  filter stopped and people let through at least `min` times), what to add (texts it let
     *  through and people stopped), and the entries people overturn most. Review, then apply. */
    learn(decisions, opts = {}) {
      const min = opts.min ?? 2;
      const allow = new Map(), add = new Map(), entries = new Map();
      for (const d of decisions ?? []) {
        if (!d || typeof d.text !== 'string' || !own(RANK, d.decision)) continue;
        const r = run(d.text, d.mode ? { mode: d.mode } : {});
        const key = this.fingerprint(d.text);
        if (r.verdict !== 'allow' && d.decision === 'allow') {
          const a = allow.get(key) ?? { word: d.text, count: 0 }; a.count++; allow.set(key, a);
        }
        if (r.verdict === 'allow' && d.decision !== 'allow') {
          const a = add.get(key) ?? { term: d.text, count: 0 }; a.count++; add.set(key, a);
        }
        for (const id of new Set(r.matches.map((m) => m.id))) {
          const e = entries.get(id) ?? { id, seen: 0, overturned: 0 }; e.seen++;
          if (d.decision === 'allow') e.overturned++;
          entries.set(id, e);
        }
      }
      return {
        allow: [...allow.values()].filter((a) => a.count >= min),
        add: [...add.values()].filter((a) => a.count >= min),
        entries: [...entries.values()].filter((e) => e.seen >= min && e.overturned * 2 >= e.seen),
      };
    },
    isAllowed(text, opts) { return run(text, opts).verdict === 'allow'; },
    /** The text with every refused or held span replaced, character for character. */
    censor(text, opts = {}) {
      const mask = opts.mask ?? '*';
      if (typeof text !== 'string') throw new SlurguardError('BAD_VALUE', `the text must be a string, not ${text === null ? 'null' : typeof text}`, 'text');
      const s = text;
      // a bound on the whole text: one huge message cannot hold a server for seconds
      if (s.length > 2 * MAX_CENSOR || (s.length > MAX_CENSOR && [...s].length > MAX_CENSOR))
        throw new SlurguardError('TOO_LONG', `censor() takes at most ${MAX_CENSOR} characters; cut the text first`, 'text');
      const ro = { mode: opts.mode ?? 'text' };
      let spans;
      if ([...s.slice(0, policy.maxLength * 2 + 1)].length > policy.maxLength) {
        // a text longer than maxLength is censored piece by piece, cut at spaces; then each cut is
        // judged again on a window around it, so a word cut in two by a piece boundary is masked too
        const cps = [...s];
        const off = [0];
        for (const ch of cps) off.push(off[off.length - 1] + ch.length);
        const half = Math.min(CENSOR_WINDOW, Math.floor(policy.maxLength / 2));
        spans = [];
        const cuts = [];
        let p = 0;
        for (const piece of chunks(s, policy.maxLength)) {
          for (const m of run(piece, ro).matches) if (m.pass !== 'sentence' || m.action === 'mask') spans.push([off[p] + m.start, off[p] + m.end]);
          p += [...piece].length;
          if (p < cps.length) cuts.push(p);
        }
        if (half > 0) {
          for (const cut of cuts) {
            const a = Math.max(0, cut - half), b = Math.min(cps.length, cut + half);
            for (const m of run(s.slice(off[a], off[b]), ro).matches) {
              if (m.pass === 'sentence') continue;
              const from = off[a] + m.start, to = off[a] + m.end;
              if (from < off[cut] && to > off[cut]) spans.push([from, to]);
            }
          }
        }
      // a sentence rule hides its words only where the policy says mask (an insult made of ordinary
      // words, "you are worthless"); a threat or a doubt is for a person to read, not to blank out
      } else spans = run(s, ro).matches.filter((m) => m.pass !== 'sentence' || m.action === 'mask').map((m) => [m.start, m.end]);
      spans.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
      let out = '', at = 0;
      for (const [a, b] of spans) {
        if (b <= at) continue;
        const from = Math.max(a, at);
        out += s.slice(at, from) + [...s.slice(from, b)].map(() => mask).join('');
        at = b;
      }
      return out + s.slice(at);
    },
    /** Every entry in force, filtered. Terms are only included when asked for. */
    list(filter = {}) {
      return compiled.list.map((c) => c.entry).filter((e) =>
        (!filter.category || e.category === filter.category) &&
        (!filter.lang || e.lang === filter.lang) &&
        (!filter.severity || (e.severity ?? 4) >= filter.severity) &&
        (!filter.ambiguous || !!e.ambiguous === (filter.ambiguous !== 'none'))
      ).map((e) => publicEntry(e, filter.withTerms));
    },
    /** The entries a word would trigger, disguised or not, whatever the current settings. */
    find(word, opts = {}) {
      const all = { ...policy, categories: {}, ambiguous: { low: 'refuse', high: 'refuse' }, locale: [], wake: [], allowBare: [] };
      const ids = new Set(find(word, compiled, all, t).matches.map((m) => m.id));
      return compiled.list.filter((c) => ids.has(c.id)).map((c) => publicEntry(c.entry, opts.withTerms));
    },
    /** Take an entry out, by id or by term. Returns how many were removed. */
    remove(idOrTerm) {
      const before = compiled.list.length;
      policy.remove.push(String(idOrTerm));
      rebuild();
      return before - compiled.list.length;
    },
    /** Add an entry: { term, category, severity, match, ambiguous, exceptions }. */
    add(entry) {
      // checked before it is kept: a refused entry leaves the guard as it was
      const e = validate(entry, policy.add.length);
      policy.add.push(e);
      try { rebuild(); } catch (err) { policy.add.pop(); rebuild(); throw err; }
      return this;
    },
    /** Let a word through everywhere (a town, a surname, a brand). */
    allow(word) { policy.allow.push(String(word)); rebuild(); return this; },
    /** Run a list of real names through the current settings: what would be refused or held. */
    audit(names, opts) {
      const out = [];
      for (const n of names) {
        const r = run(n, opts);
        if (r.verdict !== 'allow') out.push({ text: n, verdict: r.verdict, ids: [...new Set(r.matches.map((m) => m.id))] });
      }
      return out;
    },
    /** The settings, as JSON you can save and pass back to createGuard. */
    export() {
      // the language packs given to slurguard/lite are named, not copied: pass them again with
      // the saved settings (createGuard({ ...saved, packs: [fr] }))
      const { allowBare, allowSet, reservedBare, protectBare, reservedOption, packLangs, wake, ...rest } = policy;
      const out = JSON.parse(JSON.stringify(rest));
      if (reservedOption) out.reserved = reservedOption;
      if (!out.add.length) delete out.add;
      if (out.languages === null) delete out.languages;
      return out;
    },
    /** The languages of the packs this guard was given (slurguard/lite), to pass them again. */
    get packs() { return [...policy.packLangs]; },
    get settings() { return this.export(); },
    /** Is a machine-made code (an order number, an invite or promo code) free of any offensive
     *  word, in any language, as a substring of 3 letters or more, digits read as letters too? */
    isSafeCode(code) { return codeIsSafe(String(code ?? ''), codeWords(), t); },
    /** A random code from `alphabet` that isSafeCode accepts. Uses crypto.getRandomValues. */
    safeCode(length = 8, alphabet = SAFE_ALPHABET) {
      if (!Number.isInteger(length) || length < 1 || length > 64) throw new SlurguardError('BAD_VALUE', 'a code is 1 to 64 characters long', 'length');
      if (typeof alphabet !== 'string' || [...new Set(alphabet)].length < 2) throw new SlurguardError('BAD_VALUE', 'the alphabet needs at least 2 different characters', 'alphabet');
      const words = codeWords();
      for (let tries = 0; tries < 1000; tries++) {
        const bytes = new Uint32Array(length);
        globalThis.crypto.getRandomValues(bytes);
        let s = '';
        for (const b of bytes) s += alphabet[b % alphabet.length];
        if (codeIsSafe(s, words, t)) return s;
      }
      throw new SlurguardError('NO_SAFE_CODE', 'no safe code found in 1000 tries; use a longer code or a larger alphabet');
    },
  };
}

// Letters and digits that cannot be confused with each other (no 0/O, 1/I/L, no vowels
// except none: without vowels most words cannot form at all).
const SAFE_ALPHABET = 'BCDFGHJKMNPQRSTVWXZ23456789';

function codeIsSafe(code, words, t) {
  const st = stream(code, t).items;
  for (const r of readings(st, 0, st.length, t)) {
    const s = r.s;
    for (let a = 0; a < s.length; a++) {
      for (let b = a + 3; b <= Math.min(s.length, a + 24); b++) if (words.has(s.slice(a, b))) return false;
    }
  }
  return true;
}

// The fields of an entry that never leave the library unless the caller asks for terms:
// the term, its precomputed forms and its exceptions (real words that contain it) all spell it.
function publicEntry(e, withTerms) {
  const { _k, ...rest } = e;
  if (withTerms) return rest;
  const { term, exceptions, ...safe } = rest;
  return safe;
}

// Pieces of at most `max` code points, cut at a space when one is close enough.
function* chunks(s, max) {
  const cps = [...s];
  for (let a = 0; a < cps.length;) {
    let b = Math.min(cps.length, a + max);
    if (b < cps.length) { let k = b; while (k > a + max / 2 && !/\s/.test(cps[k - 1])) k--; if (k > a + max / 2) b = k; }
    yield cps.slice(a, b).join('');
    a = b;
  }
}

/** Build the public API around one data set (all.json for `slurguard`, core.json for `slurguard/lite`). */
export function makeApi(DATA) {
  const BASE = compileData(DATA);
  const createGuard = (options = {}) => createGuardWith(BASE, options);
  const PRESETS = Object.keys(DATA.presets);
  let defaultGuard = null;
  const guard = () => (defaultGuard ??= createGuard());
  /** The forms JavaScript computes for an entry, to check the precomputed _k (tests/forms.mjs). */
  const formsOf = (e) => {
    const term = String(e.term ?? '');
    const bare = bareTerm(term, BASE);
    return [bare, foldRuns({ s: bare, at: [] }).s, scriptForm(stream(term, BASE).items),
      (e.exceptions ?? []).map((x) => bareTerm(x, BASE))];
  };
  return {
    createGuard, PRESETS, formsOf,
    check: (text, opts) => guard().check(text, opts),
    isAllowed: (text, opts) => guard().isAllowed(text, opts),
  };
}
