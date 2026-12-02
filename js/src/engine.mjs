// slurguard engine. Entry points: index.mjs (all languages), lite.mjs (core only).
// slurguard: keeps slurs out of usernames and short public text, sees through
// disguised letters, and never refuses a real name because of the letters inside it.
// MIT licence. Zero dependencies. The Python port (python/slurguard) gives the same
// verdict on every case of the shared test table and of the public bench.


const RANK = Object.freeze(Object.assign(Object.create(null), { allow: 0, review: 1, refuse: 2 }));
const own = (o, k) => o != null && Object.prototype.hasOwnProperty.call(o, k);
const MATCH_KINDS = new Set(['anywhere', 'word', 'phrase', 'script', 'code', 'symbol', 'echo']);
const MAX_INPUT = 4096;         // code points; past this only the beginning is judged
const MIN_ANYWHERE = 5;         // below this, a run of letters hides in too many words
const MAX_VARIANTS = 8;         // leetspeak readings tried per word
const MIN_GLUED_PHRASE = 9;
const MAX_HITS_PER_ENTRY = 32;
const LONG_TOKEN = 64;         // letters; past this a word gets one reading only   // occurrences of one entry worth reporting     // a slogan this long is sought inside words too

const RE_LETTER = /\p{L}/u;
const RE_DIGIT = /\p{N}/u;
const RE_MARK = /\p{M}/u;
const RE_FORMAT = /\p{Cf}/u;
const RE_LETTER_OR_DIGIT = /[\p{L}\p{N}]/u;
const VOWELS = /[aeiouy]/;
const SCRIPTS = [
  ['latin', /\p{Script=Latin}/u], ['cyrillic', /\p{Script=Cyrillic}/u], ['greek', /\p{Script=Greek}/u],
  ['armenian', /\p{Script=Armenian}/u], ['cherokee', /\p{Script=Cherokee}/u],
];

// ------------------------------------------------------------------ compiling

function compileData(data) {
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
    pict: data.pictographic ?? [],
    invisibleExtra: new Set(data.invisible_extra),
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
  return RE_FORMAT.test(ch) || t.invisibleExtra.has(cp) ||
    (cp >= 0xFE00 && cp <= 0xFE0F) || (cp >= 0xE0100 && cp <= 0xE01EF);
}

// A spelling as written, accents kept, with only the disguise undone: compatibility forms
// (fullwidth, mathematical letters), lookalikes from another script, invisible characters and
// separators. "pédé" written in fullwidth or as "p.é.d.é" is still written exactly; "pede" is not.
function exactForm(s, t) {
  let out = '';
  for (const d of s.normalize('NFKC').toLowerCase().normalize('NFD')) {
    const cp = d.codePointAt(0);
    if (RE_MARK.test(d)) { out += d; continue; }
    if (isInvisible(cp, d, t) || !(RE_LETTER.test(d) || RE_DIGIT.test(d))) continue;
    out += RE_LETTER.test(d) && scriptOf(d) !== 'latin' ? (t.conf.get(d) ?? d) : d;
  }
  return out.normalize('NFC');
}

// What one character becomes, computed once per code point and remembered.
function charInfo(cp, ch, t) {
  let info = t.memo.get(cp);
  if (info) return info;
  if (isInvisible(cp, ch, t)) info = { invisible: true, out: [] };
  // an emoji between letters is skipped like a separator that is not there ("pine🔥apple"),
  // without counting as a hidden character: emoji in names are ordinary
  else if (isPict(cp, t) && !t.conf.has(ch) && !RE_LETTER_OR_DIGIT.test(ch.normalize('NFKC'))) info = { invisible: true, emoji: true, out: [] };
  else {
    let compat = ch.normalize('NFKC');
    if (compat.length === 3 && compat[0] === '(' && compat[2] === ')' && RE_LETTER.test(compat[1])) compat = compat[1];   // ⒜ is a letter in parentheses
    const out = [];
    for (const d of compat.toLowerCase().normalize('NFD')) {
      // a small letter drawn above the previous one (U+0363 to U+036F) is read as that letter
      const above = t.combining.get(d);
      if (!above && (RE_MARK.test(d) || isInvisible(d.codePointAt(0), d, t))) continue;   // nothing invisible survives normalisation
      const mapped = above ?? t.conf.get(d) ?? t.fold.get(d) ?? d;
      for (const c of mapped) {
        out.push({
          c, s: d, flipped: t.flipped.has(d),
          az: c >= 'a' && c <= 'z', L: RE_LETTER.test(c), D: RE_DIGIT.test(c), d09: c >= '0' && c <= '9',
          SL: RE_LETTER.test(d), sym: t.leet.has(c) || t.masks.has(c), mask: t.masks.has(c), leet: t.leet.has(c),
          script: RE_LETTER.test(d) ? scriptOf(d) : null,
          alt: ch === 'I' ? ['i', 'l'] : null,       // a capital I is drawn like a small l
        });
      }
    }
    info = { invisible: false, styled: compat !== ch && RE_LETTER.test(ch), out };
  }
  if (t.memo.size < 50000) t.memo.set(cp, info);
  return info;
}

// One item per character the matcher sees, each remembering where it came from in
// the original text, so that a verdict can point at the exact span.
function stream(text, t, max = MAX_INPUT) {
  const out = [];
  let i = 0, n = 0, hidden = false, styled = false, rtl = false;
  for (const ch of text) {
    // capped on characters read AND on letters produced: one character (U+FDFA) can expand to 18
    if (n++ >= max || out.length >= max) break;
    const end = i + ch.length;
    const cp = ch.codePointAt(0);
    // a right-to-left override shows the letters after it backwards: stored "god", displayed "dog"
    if (cp === 0x202E) rtl = true;
    else if (cp === 0x202C || cp === 0x202D || cp === 0x202A || cp === 0x2069 || ch === '\n') rtl = false;
    const info = charInfo(cp, ch, t);
    if (info.invisible) { if (!info.emoji) hidden = true; i = end; continue; }
    if (info.styled) styled = true;
    for (const o of info.out) {
      out.push({ c: o.c, s: o.s, flipped: o.flipped, az: o.az, L: o.L, D: o.D, d09: o.d09, SL: o.SL, sym: o.sym,
        mask: o.mask, leet: o.leet, script: o.script, alt: o.alt, i, j: end, afterHidden: hidden, rtl });
      hidden = false;
    }
    i = end;
  }
  return { items: out, styled };
}

const isLetter = (c) => RE_LETTER.test(c);

function tokenize(items) {
  const tokens = [];
  let cur = null;
  for (let k = 0; k < items.length; k++) {
    const x = items[k];
    let joins = x.L || x.D;
    if (!joins && x.sym) {
      const nx = items[k + 1];
      // a symbol joins the word it is part of: before a letter, or after one ("turtl€")
      joins = (!!nx && (nx.L || nx.D || nx.sym)) || (!!cur && (x.leet || x.mask));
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
function readings(items, from, to, t, maxVariants = MAX_VARIANTS) {
  let acc = [{ s: '', at: [] }];
  for (let k = from; k < to; k++) {
    const x = items[k];
    let opts;
    if (x.az && !x.alt) { for (const a of acc) { a.s += x.c; a.at.push(k); } continue; }
    if (x.alt) opts = x.alt;
    else if (x.mask) opts = ['*'];
    else if (x.leet) opts = t.leet.get(x.c);
    else continue;                                   // other scripts, other digits: not latin letters
    if (opts.length === 1 || acc.length * opts.length > maxVariants) {
      for (const a of acc) { a.s += opts[0]; a.at.push(k); }
      continue;
    }
    const next = [];
    for (const a of acc) for (const o of opts) next.push({ s: a.s + o, at: [...a.at, k] });
    acc = next;
  }
  return acc;
}

function trimmed(items, tok) {
  let a = tok.from, b = tok.to;
  const edge = (x) => !x.L || x.mask;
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

function scriptOf(ch) {
  for (const [name, re] of SCRIPTS) if (re.test(ch)) return name;
  return 'other';
}

function bareTerm(term, t) {
  const st = stream(term, t).items;
  const r = readings(st, 0, st.length, t)[0];
  return r.s.replace(/\*/g, '');
}

function scriptForm(items) {
  return items.filter((x) => x.SL).map((x) => x.s).join('');
}

function compileEntry(e, t) {
  const term = String(e.term ?? '');
  const match = e.match ?? (/\s/.test(term) ? 'phrase' : 'anywhere');
  // _k: forms precomputed by tools/build_data.py (bare, folded, script, exceptions),
  // so that 30 000 entries start in milliseconds; entries added at run time are computed here
  const k = e._k ?? null;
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

function checkAction(a, what) {
  if (typeof a === 'string' && own(RANK, a)) return a;
  if (a && typeof a === 'object' && !Array.isArray(a) && (a.action === undefined || own(RANK, a.action)) &&
      (a.minSeverity === undefined || Number.isInteger(a.minSeverity))) return a;
  throw new Error(`slurguard: ${what} must be "allow", "review", "refuse" or { action, minSeverity }`);
}

function mergePolicy(options, data) {
  const presetName = options.preset ?? 'standard';
  if (typeof presetName !== 'string' || !own(data.presets, presetName)) throw new Error('slurguard: unknown preset');
  const preset = data.presets[presetName];
  // no prototype: a category called "constructor" or "__proto__" is just a key
  const categories = Object.assign(Object.create(null), preset.categories);
  for (const [k, v] of Object.entries(options.categories ?? {})) categories[k] = checkAction(v, 'a category rule');
  const ambiguous = Object.assign(Object.create(null), preset.ambiguous);
  for (const [k, v] of Object.entries(options.ambiguous ?? {})) {
    if (typeof v !== 'string' || !own(RANK, v)) throw new Error('slurguard: an ambiguous rule must be "allow", "review" or "refuse"');
    ambiguous[k] = v;
  }
  const evasive = options.evasive ?? preset.evasive;
  if (typeof evasive !== 'string' || !own(RANK, evasive)) throw new Error('slurguard: evasive must be "allow", "review" or "refuse"');
  const list = (x) => (x == null ? [] : [].concat(x).map(String));
  return {
    preset: presetName,
    mode: options.mode ?? 'name',
    categories,
    ambiguous,
    evasive,
    locale: [].concat(options.locale ?? []).map((x) => String(x).toLowerCase().split(/[-_]/)[0]),
    allow: list(options.allow),
    reserved: options.reserved === true ? [...data.reserved]
      : options.reserved === 'extended' ? [...data.reserved_extended] : list(options.reserved || []),
    protect: list(options.protect),
    // only these languages' entries (entries with no language always stay): ['en', 'fr']
    polysemous: options.polysemous === true,
    maxLength: Math.max(1, Math.min(MAX_INPUT, Math.floor(Number(options.maxLength) || MAX_INPUT))),
    languages: options.languages ? [].concat(options.languages).map((x) => String(x).toLowerCase()) : null,
    remove: list(options.remove),
    add: [...(options.add ?? [])],
  };
}

function actionFor(c, policy, exact = false) {
  const e = c.entry;
  let rule = own(policy.categories, e.category) ? policy.categories[e.category] : 'refuse';
  let minSeverity = 1;
  if (typeof rule === 'object') { minSeverity = rule.minSeverity ?? rule.min_severity ?? 1; rule = rule.action ?? 'refuse'; }
  if (rule === 'allow') return 'allow';
  if ((e.severity ?? 4) < minSeverity) return 'allow';
  if (e.ordinary_in && e.ordinary_in.some((l) => policy.locale.includes(l))) return 'allow';
  // ambiguous outside its language, unless written exactly, accents included (pédé, pedał)
  if (e.requires_locale && !exact && !policy.locale.includes(String(e.lang))) return 'allow';
  // a word whose own language mostly uses it innocently (apple, banana): only on request
  if (e.polysemous && !policy.polysemous) return 'allow';
  if (e.ambiguous) {
    const a = own(policy.ambiguous, e.ambiguous) ? policy.ambiguous[e.ambiguous] : 'review';
    if (RANK[a] < RANK[rule]) rule = a;
  }
  return rule;
}

// ------------------------------------------------------------------ matching

function find(text, compiled, policy, t) {
  // judge at most maxLength code points (4,096 by default; lower it for usernames): the rest is
  // cut before any work, so no input can cost more than that
  const max = policy.maxLength;
  text = String(text ?? '');
  if (text.length > max) text = [...text.slice(0, max * 2)].slice(0, max).join('');
  const { items, styled } = stream(text, t, max);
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
  const TURN = { u: 'n', n: 'u', p: 'd', d: 'p', b: 'q', q: 'b' };

  // the views of each word
  const views = tokens.map((tok) => {
    // a "word" longer than LONG_TOKEN letters is no real name: it gets a single reading
    // (no leetspeak alternatives, no upside-down or stretched variants), which bounds the work
    const long = tok.to - tok.from > LONG_TOKEN;
    const rs = readings(items, tok.from, tok.to, t, long ? 1 : MAX_VARIANTS);
    const tr = trimmed(items, tok);
    const all = tr ? [...rs, ...readings(items, tr.from, tr.to, t, long ? 1 : MAX_VARIANTS)] : rs.slice();
    const scripts = new Set();
    let leet = false, masked = false, flipped = false, rtl = false;
    for (let k = tok.from; k < tok.to; k++) {
      const x = items[k];
      if (x.rtl) rtl = true;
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
    if (styled) how.push('styled-letters');
    // upside-down text is also read backwards, and its plain u, n, p, d, b, q are each other turned over
    const special = {};
    if (flipped && !long) {
      for (const r of all.slice()) {
        const at = [...r.at].reverse();
        // a turned letter is read by what it is turned from (ɯ is m, even if it also looks like w)
        const s = [...r.s].reverse().map((ch, k) => { const x = items[at[k]]; return x.flipped ? (t.upside.get(x.s) ?? ch) : (TURN[ch] ?? ch); }).join('');
        all.push({ s, at });
        special.rev ??= { s, at };
      }
    }
    // shown backwards by a right-to-left override: read in the order it is displayed
    if (rtl && !long) for (const r of all.slice()) { const x = { s: [...r.s].reverse().join(''), at: [...r.at].reverse() }; all.push(x); special.rev ??= x; }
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
    return { tok, all, primary: rs[0], how, special };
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
    const close = () => {
      if (cur && found && cur.s.length >= 3) {
        words.push({ all: [cur], primary: cur, how: ['symbols-for-letters'], tok: { from: cur.at[0], to: cur.at[cur.at.length - 1] + 1 } });
        reasons.add('symbols-for-letters');
      }
      cur = null; found = false;
    };
    while (k < items.length && k < MAX_INPUT) {
      let seq = null;
      for (const [q, letter] of t.sequences.get(items[k].s) ?? []) {
        let ok = k + q.length <= items.length;
        for (let m = 0; ok && m < q.length; m++) if (items[k + m].s !== q[m]) ok = false;
        if (ok) { seq = [q, letter]; break; }
      }
      if (seq) { (cur ??= { s: '', at: [] }).s += seq[1]; cur.at.push(k); found = true; k += seq[0].length; continue; }
      const x = items[k];
      if (x.az) { (cur ??= { s: '', at: [] }).s += x.c; cur.at.push(k); }
      else if (x.leet) { (cur ??= { s: '', at: [] }).s += t.leet.get(x.c)[0]; cur.at.push(k); }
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
  const full = (c) => (seenPerEntry.get(c.id) ?? 0) >= MAX_HITS_PER_ENTRY;
  const hit = (c, at, how, pass, cap) => {
    if (!at.length || full(c)) return;
    // a reading taken backwards (upside down, right to left) lists its letters in reverse
    if (at.length > 1 && at[0] > at[at.length - 1]) at = [...at].sort((x, y) => x - y);
    seenPerEntry.set(c.id, (seenPerEntry.get(c.id) ?? 0) + 1);
    const start0 = items[at[0]].i, end0 = items[at[at.length - 1]].j;
    let exact = false;
    if (c.entry.requires_locale && !c.entry.no_exact && /[^\x00-\x7f]/.test(c.term)) {
      c.exactForm ??= exactForm(c.term, t);
      // the accents typed after the last letter belong to it (combining marks make no item of their own)
      const raw = String(text ?? '');
      let end1 = end0;
      while (end1 < raw.length && RE_MARK.test(String.fromCodePoint(raw.codePointAt(end1)))) end1 += raw.codePointAt(end1) > 0xFFFF ? 2 : 1;
      exact = /[^\x00-\x7f]/.test(c.exactForm) && exactForm(raw.slice(start0, end1), t) === c.exactForm;
    }
    let action = actionFor(c, policy, exact);
    if (cap && RANK[action] > RANK[cap]) action = cap;
    if (action === 'allow') return;
    const start = items[at[0]].i, end = items[at[at.length - 1]].j;
    const key = c.id + ':' + start + ':' + end;
    if (seen.has(key)) return;
    seen.add(key);
    matches.push({ id: c.id, category: c.entry.category, severity: c.entry.severity ?? 4, action,
      start, end, how: [...new Set(how ?? howAt(at))], pass, entry: c });
  };

  // An exception excuses a hit only when it is written out, letter for letter, around it:
  // "Niger" excuses the folded hit, "niiiggger" is not excused by anything.
  const covered = (r, first, last, list) => {
    for (const x of list) {
      let p = r.s.indexOf(x);
      while (p !== -1) {
        if (r.at[p] <= first && r.at[p + x.length - 1] >= last) return true;
        p = r.s.indexOf(x, p + 1);
      }
    }
    return false;
  };
  const excused = (c, first, last) => {
    const n = owner[first];
    const list = policy.allowBare.length ? [...c.excuses, ...policy.allowBare] : c.excuses;
    if (n < 0 || !list.length) return false;
    const w = views[n];
    if (owner[last] !== n) return false;
    for (const r of w.all) if (!r.sq && covered(r, first, last, list)) return true;   // an exception must be written, not squeezed out
    return false;
  };

  // glued view for names: every word stuck together, seams remembered
  let glued = '';
  const gluedAt = [], seams = new Set([0]);
  for (const v of views) { glued += v.primary.s; for (const k of v.primary.at) gluedAt.push(k); seams.add(glued.length); }
  // the same, word by word, through each disguise that rewrites every word: stretched letters,
  // doubled letters, and text shown backwards (whose words also come in reverse order)
  const gluedAlts = [];
  for (const fam of ['sq', 'half', 'rev']) {
    if (!views.some((v) => v.special[fam])) continue;
    const order = fam === 'rev' ? [...views].reverse() : views;
    const g = { s: '', at: [], seams: new Set([0]) };
    for (const v of order) { const r = v.special[fam] ?? v.primary; g.s += r.s; g.at.push(...r.at); g.seams.add(g.s.length); }
    gluedAlts.push(g);
  }
  const allReadings = [];
  for (const w of words) for (const r of w.all) allReadings.push(r);
  const pool = policy.mode === 'name' ? [{ s: glued, at: gluedAt }, ...allReadings] : allReadings;
  const foldPool = pool.map(foldRuns);
  // a masked letter is read only in a realistic word: 40 letters at most, 3 masks at most
  const masked = allReadings.filter((r) => r.s.length <= 40 && r.s.includes('*') && r.s.split('*').length <= 7).slice(0, 8);
  const exact = new Map(), exactFold = new Map();
  for (const w of words) for (const r of w.all) {
    if (!exact.has(r.s)) exact.set(r.s, { r, w });
    const f = foldRuns(r).s;
    if (!exactFold.has(f)) exactFold.set(f, []);
    exactFold.get(f).push({ r, w });
  }

  // one haystack per view: an entry absent from it is skipped without further work
  const hay = pool.map((r) => r.s).join('|');
  const foldHay = foldPool.map((r) => r.s).join('|');

  const cand = new Set();
  const { byWord, tri } = compiled.index;
  for (const h of [hay, foldHay, glued, ...gluedAlts.map((g) => g.s)]) for (let k = 0; k + 3 <= h.length; k++) { const e = tri.get(h.slice(k, k + 3)); if (e) for (const c of e) cand.add(c); }
  for (const key of exact.keys()) { const e = byWord.get(key); if (e) for (const c of e) cand.add(c); }
  for (const key of exactFold.keys()) { const e = byWord.get('~' + key); if (e) for (const c of e) cand.add(c); }
  if (masked.length) {
    // a masked word is tried only against entries of its exact length and first letter, plus the
    // few long entries that are sought inside words; at most 8 masked readings per text
    for (const r of masked) {
      for (const c of compiled.index.maskWord.get(r.s.length + ':' + r.s[0]) ?? []) cand.add(c);
      for (const c of compiled.index.maskAny) if (c.bare.length <= r.s.length) cand.add(c);
    }
  }

  // only the candidates, in the order of the list, so both engines report matches the same way
  for (const c of [...cand].sort((a, b) => a.order - b.order)) {
    const m = c.match;
    if (m === 'anywhere' && c.bare.length >= MIN_ANYWHERE) {
      const inBare = hay.includes(c.bare);
      const inFold = !c.entry.nofold && c.folded.length >= MIN_ANYWHERE && foldHay.includes(c.folded);
      if (!inBare && !inFold && !masked.length) continue;
      for (const [list, needle, pass] of [[inBare ? pool : [], c.bare, 'bare'], [inFold ? foldPool : [], c.folded, 'folded']]) {
        for (const r of list) {
          let p = r.s.indexOf(needle);
          while (p !== -1 && !full(c)) {
            const at = r.at.slice(p, p + needle.length);
            const first = r.ends ? r.ends[p] : at[0];
            if (!excused(c, first, at[at.length - 1])) hit(c, at, null, pass);
            p = r.s.indexOf(needle, p + 1);
          }
        }
      }
    } else if (m === 'phrase') {
      // a slogan glued into one word: "whitepower", "xX_whitepower_Xx", "whitepower1999"
      const e = exact.get(c.bare);
      if (e) hit(c, e.r.at, [...e.w.how, 'glued-words'], 'phrase');
      // a long slogan inside a word: "iamwhitepower". Short ones never (race war, race warmup).
      if (c.bare.length >= MIN_GLUED_PHRASE && hay.includes(c.bare)) {
        for (const r of allReadings) {
          let p = r.s.indexOf(c.bare);
          while (p !== -1 && !full(c)) {
            const at = r.at.slice(p, p + c.bare.length);
            if (!excused(c, at[0], at[at.length - 1])) hit(c, at, [...howAt(at), 'glued-words'], 'phrase');
            p = r.s.indexOf(c.bare, p + 1);
          }
        }
      }
    } else if (m === 'word' || m === 'anywhere') {
      const e = exact.get(c.bare);
      if (e && !c.allowSelf) hit(c, e.r.at, e.w.how, 'word');
      if (!c.entry.nofold && c.folded.length >= MIN_ANYWHERE) {
        for (const { r, w } of exactFold.get(c.folded) ?? []) {
          if (r.sq || !covered(r, r.at[0], r.at[r.at.length - 1], [...c.excuses, ...policy.allowBare])) { hit(c, r.at, w.how, 'word'); break; }
        }
      }
    }
    // a letter hidden behind a mask: n*gger. Long entries only, at most one mask in four letters.
    // a short word with one letter masked (f*g) may be fig or fog: held for a person, never refused
    if (masked.length && (m === 'anywhere' || m === 'word') && c.bare.length >= 3 && c.bare.length < MIN_ANYWHERE) {
      for (const r of masked) {
        if (r.s.length !== c.bare.length || r.s[0] === '*') continue;
        let stars = 0, ok = true;
        for (let k = 0; k < r.s.length; k++) {
          if (r.s[k] === '*') stars++;
          else if (r.s[k] !== c.bare[k]) { ok = false; break; }
        }
        if (ok && stars === 1) hit(c, r.at, [...howAt(r.at), 'masked-letters'], 'masked', 'review');
      }
    }
    if (masked.length && (m === 'anywhere' || m === 'word') && c.bare.length >= MIN_ANYWHERE) {
      const L = c.bare.length, most = Math.max(1, Math.floor(L / 4));
      for (const r of masked) {
        const last = m === 'word' ? (r.s.length === L ? 0 : -1) : r.s.length - L;
        for (let p = 0; p <= last; p++) {
          if (r.s[p] === '*') continue;
          // up to one mask in four letters; more only when every masked letter is a vowel (f*gg*t)
          let stars = 0, vowelsOnly = true, ok = true;
          for (let k = 0; k < L; k++) {
            const ch = r.s[p + k];
            if (ch === '*') { stars++; if (!VOWELS.test(c.bare[k])) vowelsOnly = false; if (stars > most && !vowelsOnly) { ok = false; break; } }
            else if (ch !== c.bare[k]) { ok = false; break; }
          }
          if (ok && stars > most && (!vowelsOnly || L - stars < 3)) ok = false;
          if (ok && stars) hit(c, r.at.slice(p, p + L), [...howAt(r.at.slice(p, p + L)), 'masked-letters'], 'masked');
        }
      }
    }
    if (m === 'phrase' && c.bare && glued.includes(c.bare)) {
      let p = glued.indexOf(c.bare);
      while (p !== -1 && !full(c)) {
        if (seams.has(p) && seams.has(p + c.bare.length)) hit(c, gluedAt.slice(p, p + c.bare.length), null, 'phrase');
        p = glued.indexOf(c.bare, p + 1);
      }
    }
    if (m === 'phrase' && c.bare) {
      for (const g of gluedAlts) {
        let p = g.s.indexOf(c.bare);
        while (p !== -1 && !full(c)) {
          if (g.seams.has(p) && g.seams.has(p + c.bare.length)) hit(c, g.at.slice(p, p + c.bare.length), null, 'phrase');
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
  const fold = (x) => x.replace(/(.)\1+/g, '$1');
  for (const v of views) {
    if (variants.length >= 64) break;
    const r = v.primary;
    if (v.tok.to - v.tok.from > LONG_TOKEN) continue;
    // backwards: long words only, exactly, held for a person (a real surname read backwards can
    // spell a slur: Haggin, Gaff; measured on 238,358 real names)
    if (r.s.length >= 7) variants.push({ s: [...r.s].reverse().join(''), r, v, tag: 'reversed', rev: true, min: 7, exactOnly: true, cap: 'review' });
    if (r.s.length >= 5) {
      for (const g of t.glue) {
        if (r.s.length - g.length >= 3 && r.s.startsWith(g)) variants.push({ s: r.s.slice(g.length), r, v, tag: 'glued-words', cut: g.length, min: 3, exactOnly: true, capShort: true });
      }
    }
    if (r.s.length >= 3 && !VOWELS.test(r.s) && /[a-z]{3}/.test(r.s)) variants.push({ s: r.s, r, v, tag: 'vowels-removed', skeleton: true, cap: 'review' });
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
        if (ok && w.s.length >= 3 && w.s !== r.s) variants.push({ s: w.s, r: w, v, tag: how, min: 3 });
      }
    }
  }
  for (let n = 0; n + 1 < views.length && variants.length < 64; n++) {
    const a = views[n].primary, b = views[n + 1].primary;
    const len = a.s.length + b.s.length;
    if (!a.s || !b.s || len < 3 || len > 24) continue;
    variants.push({ s: a.s + b.s, pair: [a, b], tag: 'split-word', min: 3, capShort: true });
  }
  const index = compiled.index;
  for (const v of variants.slice(0, 64)) {
    let found = null;
    const add = (list) => { if (list) for (const c of list) (found ??= new Set()).add(c); };
    if (v.skeleton) add(index.skeleton.get(v.s));
    else {
      add(index.byWord.get(v.s));
      if (!v.exactOnly && v.s.length >= MIN_ANYWHERE) {
        const f = fold(v.s);
        if (f.length >= MIN_ANYWHERE) { const l = index.byWord.get('~' + f); if (l) for (const c of l) if (!c.entry.nofold) (found ??= new Set()).add(c); }
      }
    }
    if (!found) continue;
    for (const c of [...found].sort((x, y) => x.order - y.order)) {
      if ((c.match !== 'anywhere' && c.match !== 'word') || c.allowSelf || c.bare.length < (v.min ?? 3)) continue;
      if (c.excuses.includes(v.s) || policy.allowBare.includes(v.s)) continue;
      const cap = v.cap ?? (v.capShort && c.bare.length < MIN_ANYWHERE ? 'review' : undefined);
      const at = v.pair ? [...v.pair[0].at, ...v.pair[1].at] : v.rev ? [...v.r.at].reverse() : v.cut ? v.r.at.slice(v.cut) : v.r.at;
      const how = v.pair ? [v.tag] : [...v.v.how, v.tag];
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
    items.forEach((x, k) => { if (x.SL) { s += x.s; for (let q = 0; q < x.s.length; q++) unit.push(k); } });
    // a short entry must be a whole word, as in latin: the surname Маджидов stays free
    const starts = new Set(), ends = new Set();
    let u = 0;
    for (const tok of tokens) {
      while (u < unit.length && unit[u] < tok.from) u++;
      if (u >= unit.length || unit[u] >= tok.to) continue;
      let last = u;
      while (last + 1 < unit.length && unit[last + 1] < tok.to) last++;
      starts.add(u); ends.add(last + 1);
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
        if ((letters(c) >= MIN_ANYWHERE && !c.entry.whole_word) || whole) hit(c, [...new Set(unit.slice(p, p + c.script.length))], [], 'script');
        p = s.indexOf(c.script, p + 1);
      }
    }
  }

  // numeric codes, matched like slogans: 1488, 14 88 and 14/88 count the same, 14880 does not
  const codes = compiled.codes;
  if (codes.length && items.some((x) => x.d09)) {
    let digits = '';
    const at = [], seamsD = new Set([0]);
    for (const tok of tokens) {
      let all = true;
      for (let k = tok.from; k < tok.to; k++) if (!items[k].d09) { all = false; break; }
      if (all) { for (let k = tok.from; k < tok.to; k++) { digits += items[k].c; at.push(k); } }
      else { digits += '\u0000'; at.push(tok.from); }
      seamsD.add(digits.length);
    }
    for (const c of codes) {
      let p = digits.indexOf(c.digits);
      while (p !== -1 && !full(c)) {
        if (seamsD.has(p) && seamsD.has(p + c.digits.length)) hit(c, at.slice(p, p + c.digits.length), [], 'code');
        p = digits.indexOf(c.digits, p + 1);
      }
    }
  }

  // symbols, matched on the text as written: 卐, ϟϟ, ᛋᛋ ; and the echo around a name, (((name)))
  if (compiled.symbols.length) {
    const raw = String(text ?? '');

    for (const c of compiled.symbols) {
      if (c.match === 'echo') {
        for (const m of raw.matchAll(/\({3}[^()]{1,64}\){3}/g)) hit(c, itemsIn(m.index, m.index + m[0].length), [], 'symbol');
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
      const plain = String(text).normalize('NFKC').toLowerCase().replace(/[\s._-]+/g, '');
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

  return { matches, reasons: [...reasons] };
}

const PERSONAL = [
  // bounded to the real limits (64 before the @, 63 per domain label): linear whatever the input.
  // The same patterns, written the same way, as the Python engine: a letter or digit is \p{L}\p{N}.
  ['email', /(?<![\p{L}\p{N}_])[\p{L}\p{N}][\p{L}\p{N}_.%+-]{0,63}@[\p{L}\p{N}][\p{L}\p{N}-]{0,62}(?:\.[\p{L}\p{N}-]{1,63}){0,8}\.\p{L}{2,24}/gu],
  ['link', /(?<![\p{L}\p{N}_])(?:https?:\/\/|www\.)\S{1,300}|(?<![\p{L}\p{N}_-])[\p{L}\p{N}-]{1,63}\.(?:com|net|org|io|gg|co|me|tv|xyz|app|dev|fr|de|uk|ru|info|biz|link|ly)(?![\p{L}\p{N}_])/giu],
  ['phone', /(?:\+?\d[\s.()-]?){7,15}\d/g],
];

// ------------------------------------------------------------------ the guard

function createGuardWith(BASE, options = {}) {
  const t = options.data ? compileData(options.data) : BASE;
  let policy = mergePolicy(options, t.data);
  let compiled = [];
  let codeSet = null;   // every entry as bare letters, for safe codes; rebuilt with the list

  const rebuild = () => {
    const removed = new Set(policy.remove.map(String));
    // language packs (slurguard/packs/<lang>.json) passed by the caller join the base entries
    const packed = (options.packs ?? []).flatMap((p) => (p && p.entries) || []);
    const entries = [...t.data.entries, ...packed, ...policy.add.map(validate)]
      .filter((e) => !removed.has(String(e.id)) && !removed.has(String(e.term)))
      .filter((e) => !policy.languages || !e.lang || e.category === 'extremism' ||   // nazi slogans travel across languages
        policy.languages.includes(String(e.lang).toLowerCase()));
    policy.allowBare = policy.allow.map((x) => bareTerm(x, t)).filter(Boolean);
    const allowSet = new Set(policy.allowBare);
    codeSet = null;   // the safe-code word set follows the list
    policy.reservedBare = new Set(policy.reserved.map((x) => bareTerm(x, t)).filter(Boolean));
    policy.protectBare = new Map(policy.protect.map((x) => [bareTerm(x, t), String(x)]).filter(([b]) => b));
    compiled = entries.map((e) => {
      const c = compileEntry(e, t);
      c.excuses = c.exceptions.filter(Boolean);
      c.allowSelf = allowSet.has(c.bare);
      return c;
    });
    compiled.forEach((c, k) => { c.order = k; });
    compiled.searchable = compiled.filter((c) => ['anywhere', 'word', 'phrase'].includes(c.match));
    // an index, so that a name is only tried against the entries it could possibly contain
    const idx = { byWord: new Map(), tri: new Map(), maskWord: new Map(), maskAny: [] };
    const put = (m, k, c) => { if (!m.has(k)) m.set(k, new Set()); m.get(k).add(c); };
    for (const c of compiled.searchable) {
      put(idx.byWord, c.bare, c);
      if (c.folded.length >= MIN_ANYWHERE) put(idx.byWord, '~' + c.folded, c);
      if (c.match !== 'word') for (const k of [c.bare, c.folded]) if (k.length >= 3) put(idx.tri, k.slice(0, 3), c);
      if (c.match !== 'phrase' && c.bare.length >= 3) {
        if (c.match === 'anywhere' && c.bare.length >= MIN_ANYWHERE) idx.maskAny.push(c);
        else put(idx.maskWord, c.bare.length + ':' + c.bare[0], c);
      }
    }
    // consonant skeletons of hate entries of four letters or more, for words written without vowels
    idx.skeleton = new Map();
    const hate = new Set(t.data.categories?.hate ?? []);
    for (const c of compiled.searchable) {
      if (c.match === 'phrase' || c.bare.length < 4 || !hate.has(c.entry.category) || (c.entry.severity ?? 4) < 4) continue;
      const sk = c.bare.replace(/[aeiouy]/g, '');
      if (sk.length >= 3 && sk !== c.bare) put(idx.skeleton, sk, c);
    }
    compiled.index = idx;
    compiled.script = compiled.filter((c) => c.match === 'script' && c.script);
    compiled.scriptIndex = new Map();
    for (const c of compiled.script) {
      const first = [...c.script][0];
      if (!compiled.scriptIndex.has(first)) compiled.scriptIndex.set(first, []);
      compiled.scriptIndex.get(first).push(c);
    }
    compiled.codes = compiled.filter((c) => c.match === 'code' && c.digits);
    compiled.symbols = compiled.filter((c) => c.match === 'symbol' || c.match === 'echo');
  };

  const validate = (e, k) => {
    if (!e || typeof e !== 'object' || typeof e.term !== 'string' || !e.term.trim() || e.term.length > 200)
      throw new Error('slurguard: an added entry needs a "term" (a string of 1 to 200 characters)');
    if (e.category !== undefined && typeof e.category !== 'string') throw new Error('slurguard: "category" must be a string');
    if (e.severity !== undefined && ![1, 2, 3, 4].includes(e.severity)) throw new Error('slurguard: "severity" must be 1, 2, 3 or 4');
    if (e.match !== undefined && !MATCH_KINDS.has(e.match)) throw new Error('slurguard: unknown "match"');
    if (e.exceptions !== undefined && !(Array.isArray(e.exceptions) && e.exceptions.every((x) => typeof x === 'string')))
      throw new Error('slurguard: "exceptions" must be a list of strings');
    const out = { category: 'custom', severity: 4, ...e };
    out.id = String(e.id ?? `custom.${String(k ?? 0)}`);   // never the term itself
    return out;
  };

  rebuild();

  // every entry of every kind and language, as bare letters, for codes: a random code may
  // collide with anything, and regenerating costs nothing, so nothing is spared here
  const codeWords = () => {
    if (!codeSet) {
      codeSet = new Set();
      for (const c of compiled) for (const k of [c.bare, c.folded]) if (k && k.length >= 3) codeSet.add(k);
    }
    return codeSet;
  };

  const run = (text, opts = {}) => {
    const p = opts.mode ? { ...policy, mode: opts.mode } : policy;
    const { matches, reasons } = find(text, compiled, p, t);
    let verdict = 'allow';
    for (const m of matches) if (RANK[m.action] > RANK[verdict]) verdict = m.action;
    const evasive = reasons.includes('invisible-characters') || reasons.includes('mixed-scripts');
    if (evasive && RANK[p.evasive] > RANK[verdict]) verdict = p.evasive;
    return { verdict, matches, evasive, reasons };
  };

  const pub = (m, withTerm) => {
    const o = { id: m.id, category: m.category, severity: m.severity, action: m.action,
      start: m.start, end: m.end, how: m.how, pass: m.pass };
    if (withTerm) o.term = m.entry.term ?? m.id;   // reserved, impersonation, personal data have no term
    return o;
  };

  return {
    /** The verdict for a name or a short text: allow, review or refuse, and why. Never echoes the word. */
    check(text, opts) {
      const r = run(text, opts);
      return { verdict: r.verdict, matches: r.matches.map((m) => pub(m, false)), evasive: r.evasive, reasons: r.reasons };
    },
    /** Same as check, with the listed term of every match, for logs only you read. */
    explain(text, opts) {
      const r = run(text, opts);
      return { verdict: r.verdict, matches: r.matches.map((m) => pub(m, true)), evasive: r.evasive, reasons: r.reasons };
    },
    isAllowed(text, opts) { return run(text, opts).verdict === 'allow'; },
    /** The text with every refused or held span replaced, character for character. */
    censor(text, opts = {}) {
      const mask = opts.mask ?? '*';
      const s = String(text ?? '');
      // a text longer than maxLength is censored piece by piece, cut at spaces: nothing escapes
      if ([...s.slice(0, policy.maxLength * 2 + 1)].length > policy.maxLength) {
        let out = '';
        for (const piece of chunks(s, policy.maxLength)) out += this.censor(piece, opts);
        return out;
      }
      const spans = run(s, { mode: opts.mode ?? 'text' }).matches.map((m) => [m.start, m.end]).sort((a, b) => a[0] - b[0]);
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
      return compiled.map((c) => c.entry).filter((e) =>
        (!filter.category || e.category === filter.category) &&
        (!filter.lang || e.lang === filter.lang) &&
        (!filter.severity || (e.severity ?? 4) >= filter.severity) &&
        (!filter.ambiguous || !!e.ambiguous === (filter.ambiguous !== 'none'))
      ).map((e) => publicEntry(e, filter.withTerms));
    },
    /** The entries a word would trigger, disguised or not, whatever the current settings. */
    find(word, opts = {}) {
      const all = { ...policy, categories: {}, ambiguous: { low: 'refuse', high: 'refuse' }, locale: [], allowBare: [] };
      const ids = new Set(find(word, compiled, all, t).matches.map((m) => m.id));
      return compiled.filter((c) => ids.has(c.id)).map((c) => publicEntry(c.entry, opts.withTerms));
    },
    /** Take an entry out, by id or by term. Returns how many were removed. */
    remove(idOrTerm) {
      const before = compiled.length;
      policy.remove.push(String(idOrTerm));
      rebuild();
      return before - compiled.length;
    },
    /** Add an entry: { term, category, severity, match, ambiguous, exceptions }. */
    add(entry) {
      policy.add.push({ ...entry, id: entry.id ?? `custom.${policy.add.length}` });
      rebuild();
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
      const { allowBare, reservedBare, protectBare, ...rest } = policy;
      return JSON.parse(JSON.stringify(rest));
    },
    get settings() { return this.export(); },
    /** Is a machine-made code (an order number, an invite or promo code) free of any offensive
     *  word, in any language, as a substring of 3 letters or more, digits read as letters too? */
    isSafeCode(code) { return codeIsSafe(String(code ?? ''), codeWords(), t); },
    /** A random code from `alphabet` that isSafeCode accepts. Uses crypto.getRandomValues. */
    safeCode(length = 8, alphabet = SAFE_ALPHABET) {
      if (!Number.isInteger(length) || length < 1 || length > 64) throw new Error('slurguard: a code is 1 to 64 characters long');
      if (typeof alphabet !== 'string' || [...new Set(alphabet)].length < 2) throw new Error('slurguard: the alphabet needs at least 2 different characters');
      const words = codeWords();
      for (let tries = 0; tries < 1000; tries++) {
        const bytes = new Uint32Array(length);
        globalThis.crypto.getRandomValues(bytes);
        let s = '';
        for (const b of bytes) s += alphabet[b % alphabet.length];
        if (codeIsSafe(s, words, t)) return s;
      }
      throw new Error('slurguard: no safe code found in 1000 tries; use a longer code or a larger alphabet');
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
