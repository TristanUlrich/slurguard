// slurguard engine. Entry points: index.mjs (all languages), lite.mjs (core only).
// slurguard: keeps slurs out of usernames and short public text, sees through
// disguised letters, and never refuses a real name because of the letters inside it.
// MIT licence. Zero dependencies. The Python port (python/slurguard) gives the same
// verdict on every case of the shared test table and of the public bench.


const RANK = { allow: 0, review: 1, refuse: 2 };
const MAX_INPUT = 4096;         // code points; past this only the beginning is judged
const MIN_ANYWHERE = 5;         // below this, a run of letters hides in too many words
const MAX_VARIANTS = 8;         // leetspeak readings tried per word
const MIN_GLUED_PHRASE = 9;     // a slogan this long is sought inside words too

const RE_LETTER = /\p{L}/u;
const RE_DIGIT = /\p{N}/u;
const RE_MARK = /\p{M}/u;
const RE_FORMAT = /\p{Cf}/u;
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
    masks: new Set([...data.masks]),
    invisibleExtra: new Set(data.invisible_extra),
    memo: new Map(),
  };
}


function isInvisible(cp, ch, t) {
  return RE_FORMAT.test(ch) || t.invisibleExtra.has(cp) ||
    (cp >= 0xFE00 && cp <= 0xFE0F) || (cp >= 0xE0100 && cp <= 0xE01EF);
}

// What one character becomes, computed once per code point and remembered.
function charInfo(cp, ch, t) {
  let info = t.memo.get(cp);
  if (info) return info;
  if (isInvisible(cp, ch, t)) info = { invisible: true, out: [] };
  else {
    const compat = ch.normalize('NFKC');
    const out = [];
    for (const d of compat.toLowerCase().normalize('NFD')) {
      if (RE_MARK.test(d) || isInvisible(d.codePointAt(0), d, t)) continue;   // nothing invisible survives normalisation
      const mapped = t.conf.get(d) ?? t.fold.get(d) ?? d;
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
function stream(text, t) {
  const out = [];
  let i = 0, n = 0, hidden = false, styled = false;
  for (const ch of text) {
    if (n++ >= MAX_INPUT) break;
    const end = i + ch.length;
    const info = charInfo(ch.codePointAt(0), ch, t);
    if (info.invisible) { hidden = true; i = end; continue; }
    if (info.styled) styled = true;
    for (const o of info.out) {
      out.push({ c: o.c, s: o.s, flipped: o.flipped, az: o.az, L: o.L, D: o.D, d09: o.d09, SL: o.SL, sym: o.sym,
        mask: o.mask, leet: o.leet, script: o.script, alt: o.alt, i, j: end, afterHidden: hidden });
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
      joins = !!nx && (nx.L || nx.D || nx.sym);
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
function readings(items, from, to, t) {
  let acc = [{ s: '', at: [] }];
  for (let k = from; k < to; k++) {
    const x = items[k];
    let opts;
    if (x.az && !x.alt) { for (const a of acc) { a.s += x.c; a.at.push(k); } continue; }
    if (x.alt) opts = x.alt;
    else if (x.mask) opts = ['*'];
    else if (x.leet) opts = t.leet.get(x.c);
    else continue;                                   // other scripts, other digits: not latin letters
    if (opts.length === 1 || acc.length * opts.length > MAX_VARIANTS) {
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

function mergePolicy(options, data) {
  const presetName = options.preset ?? 'standard';
  const preset = data.presets[presetName];
  if (!preset) throw new Error(`slurguard: unknown preset "${presetName}"`);
  const categories = { ...preset.categories };
  for (const [k, v] of Object.entries(options.categories ?? {})) categories[k] = v;
  return {
    preset: presetName,
    mode: options.mode ?? 'name',
    categories,
    ambiguous: { ...preset.ambiguous, ...(options.ambiguous ?? {}) },
    evasive: options.evasive ?? preset.evasive,
    locale: [].concat(options.locale ?? []).map((x) => String(x).toLowerCase().split(/[-_]/)[0]),
    allow: [...(options.allow ?? [])],
    reserved: options.reserved === true ? [...data.reserved]
      : options.reserved === 'extended' ? [...data.reserved_extended] : [...(options.reserved || [])],
    protect: [...(options.protect ?? [])],
    // only these languages' entries (entries with no language always stay): ['en', 'fr']
    polysemous: options.polysemous === true,
    languages: options.languages ? [].concat(options.languages).map((x) => String(x).toLowerCase()) : null,
    remove: [...(options.remove ?? [])],
    add: [...(options.add ?? [])],
  };
}

function actionFor(c, policy, exact = false) {
  const e = c.entry;
  let rule = policy.categories[e.category] ?? 'refuse';
  let minSeverity = 1;
  if (typeof rule === 'object') { minSeverity = rule.minSeverity ?? rule.min_severity ?? 1; rule = rule.action ?? 'refuse'; }
  if (!(rule in RANK)) throw new Error(`slurguard: unknown action "${rule}"`);
  if (rule === 'allow') return 'allow';
  if ((e.severity ?? 4) < minSeverity) return 'allow';
  if (e.ordinary_in && e.ordinary_in.some((l) => policy.locale.includes(l))) return 'allow';
  // ambiguous outside its language, unless written exactly, accents included (pédé, pedał)
  if (e.requires_locale && !exact && !policy.locale.includes(String(e.lang))) return 'allow';
  // a word whose own language mostly uses it innocently (apple, banana): only on request
  if (e.polysemous && !policy.polysemous) return 'allow';
  if (e.ambiguous) {
    const a = policy.ambiguous[e.ambiguous] ?? 'review';
    if (RANK[a] < RANK[rule]) rule = a;
  }
  return rule;
}

// ------------------------------------------------------------------ matching

function find(text, compiled, policy, t) {
  const { items, styled } = stream(String(text ?? ''), t);
  const tokens = tokenize(items);
  const reasons = new Set();
  if (styled) reasons.add('styled-letters');
  const TURN = { u: 'n', n: 'u', p: 'd', d: 'p', b: 'q', q: 'b' };

  // the views of each word
  const views = tokens.map((tok) => {
    const rs = readings(items, tok.from, tok.to, t);
    const tr = trimmed(items, tok);
    const all = tr ? [...rs, ...readings(items, tr.from, tr.to, t)] : rs.slice();
    const scripts = new Set();
    let leet = false, masked = false, flipped = false;
    for (let k = tok.from; k < tok.to; k++) {
      const x = items[k];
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
    if (styled) how.push('styled-letters');
    // upside-down text is also read backwards, and its plain u, n, p, d, b, q are each other turned over
    if (flipped) {
      for (const r of all.slice()) {
        const at = [...r.at].reverse();
        const s = [...r.s].reverse().map((ch, k) => (items[at[k]].flipped ? ch : (TURN[ch] ?? ch))).join('');
        all.push({ s, at });
      }
    }
    // letters stretched three times or more: "faaag" also reads "fag" and "faag"
    for (const r of all.slice()) {
      if (!/(.)\1\1/.test(r.s)) continue;
      for (const keep of [1, 2]) all.push(squeeze(r, keep));
    }
    return { tok, all, primary: rs[0], how };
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

  // which word each stream item belongs to
  const owner = new Array(items.length).fill(-1);
  views.forEach((v, n) => { for (let k = v.tok.from; k < v.tok.to; k++) owner[k] = n; });

  const matches = [];
  const seen = new Set();
  const howAt = (at) => {
    const out = [];
    for (const w of words) if (at.some((k) => k >= w.tok.from && k < w.tok.to)) out.push(...w.how);
    return out;
  };
  const hit = (c, at, how, pass, cap) => {
    if (!at.length) return;
    const start0 = items[at[0]].i, end0 = items[at[at.length - 1]].j;
    const exact = !!c.entry.requires_locale && !c.entry.no_exact && /[^\x00-\x7f]/.test(c.term) &&
      String(text ?? '').slice(start0, end0).normalize('NFC').toLowerCase() === c.term.normalize('NFC').toLowerCase();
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
    if (n < 0 || !c.excuses.length) return false;
    const w = views[n];
    if (owner[last] !== n) return false;
    for (const r of w.all) if (!r.sq && covered(r, first, last, c.excuses)) return true;   // an exception must be written, not squeezed out
    return false;
  };

  // glued view for names: every word stuck together, seams remembered
  let glued = '';
  const gluedAt = [], seams = new Set([0]);
  for (const v of views) { glued += v.primary.s; for (const k of v.primary.at) gluedAt.push(k); seams.add(glued.length); }
  const allReadings = [];
  for (const w of words) for (const r of w.all) allReadings.push(r);
  const pool = policy.mode === 'name' ? [{ s: glued, at: gluedAt }, ...allReadings] : allReadings;
  const foldPool = pool.map(foldRuns);
  const masked = allReadings.filter((r) => r.s.includes('*'));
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
  const { byWord, tri, maskable } = compiled.index;
  for (const h of [hay, foldHay, glued]) for (let k = 0; k + 3 <= h.length; k++) { const e = tri.get(h.slice(k, k + 3)); if (e) for (const c of e) cand.add(c); }
  for (const key of exact.keys()) { const e = byWord.get(key); if (e) for (const c of e) cand.add(c); }
  for (const key of exactFold.keys()) { const e = byWord.get('~' + key); if (e) for (const c of e) cand.add(c); }
  if (masked.length) for (const c of maskable) cand.add(c);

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
          while (p !== -1) {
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
          while (p !== -1) {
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
          if (r.sq || !covered(r, r.at[0], r.at[r.at.length - 1], c.excuses)) { hit(c, r.at, w.how, 'word'); break; }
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
          let stars = 0, ok = true;
          for (let k = 0; k < L; k++) {
            const ch = r.s[p + k];
            if (ch === '*') { if (++stars > most) { ok = false; break; } }
            else if (ch !== c.bare[k]) { ok = false; break; }
          }
          if (ok && stars) hit(c, r.at.slice(p, p + L), [...howAt(r.at.slice(p, p + L)), 'masked-letters'], 'masked');
        }
      }
    }
    if (m === 'phrase' && c.bare && glued.includes(c.bare)) {
      let p = glued.indexOf(c.bare);
      while (p !== -1) {
        if (seams.has(p) && seams.has(p + c.bare.length)) hit(c, gluedAt.slice(p, p + c.bare.length), null, 'phrase');
        p = glued.indexOf(c.bare, p + 1);
      }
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
    for (const tok of tokens) {
      const first = unit.findIndex((k) => k >= tok.from && k < tok.to);
      if (first === -1) continue;
      let last = first;
      while (last + 1 < unit.length && unit[last + 1] < tok.to) last++;
      starts.add(first); ends.add(last + 1);
    }
    const letters = (c) => [...c.script].length;
    const sIdx = compiled.scriptIndex;
    const sc = new Set();
    for (const ch of s) { const e = sIdx.get(ch); if (e) for (const c of e) sc.add(c); }
    for (const c of [...sc].sort((a, b) => a.order - b.order)) {
      let p = s.indexOf(c.script);
      while (p !== -1) {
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
      while (p !== -1) {
        if (seamsD.has(p) && seamsD.has(p + c.digits.length)) hit(c, at.slice(p, p + c.digits.length), [], 'code');
        p = digits.indexOf(c.digits, p + 1);
      }
    }
  }

  // symbols, matched on the text as written: 卐, ϟϟ, ᛋᛋ ; and the echo around a name, (((name)))
  if (compiled.symbols.length) {
    const raw = String(text ?? '');
    const itemsIn = (a, b) => { const at = []; items.forEach((x, k) => { if (x.i >= a && x.j <= b) at.push(k); }); return at; };
    for (const c of compiled.symbols) {
      if (c.match === 'echo') {
        for (const m of raw.matchAll(/\({3}[^()]{1,64}\){3}/g)) hit(c, itemsIn(m.index, m.index + m[0].length), [], 'symbol');
        continue;
      }
      let p = raw.indexOf(c.term);
      while (p !== -1) { hit(c, itemsIn(p, p + c.term.length), [], 'symbol'); p = raw.indexOf(c.term, p + 1); }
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
    for (const [kind, re] of PERSONAL) for (const m of raw.matchAll(re)) found.push([kind, m.index, m.index + m[0].length]);
    for (const [kind, a, b] of found) {
      const at = [];
      items.forEach((x, k) => { if (x.i >= a && x.j <= b) at.push(k); });
      if (at.length) hit(byCategory('personal-data', 'personal.' + kind), at, [], 'personal-data');
    }
  }

  return { matches, reasons: [...reasons] };
}

const PERSONAL = [
  ['email', /[\p{L}\p{N}._%+-]+@[\p{L}\p{N}-]+(?:\.[\p{L}\p{N}-]+)*\.[\p{L}]{2,}/gu],
  ['link', /\b(?:https?:\/\/|www\.)\S+|\b[\p{L}\p{N}-]+\.(?:com|net|org|io|gg|co|me|tv|xyz|app|dev|fr|de|uk|ru|info|biz|link|ly)\b/giu],
  ['phone', /(?:\+?\d[\s.()-]?){7,15}\d/g],
];

// ------------------------------------------------------------------ the guard

function createGuardWith(BASE, options = {}) {
  const t = options.data ? compileData(options.data) : BASE;
  let policy = mergePolicy(options, t.data);
  let compiled = [];

  const rebuild = () => {
    const removed = new Set(policy.remove.map(String));
    // language packs (slurguard/packs/<lang>.json) passed by the caller join the base entries
    const packed = (options.packs ?? []).flatMap((p) => (p && p.entries) || []);
    const entries = [...t.data.entries, ...packed, ...policy.add.map(validate)]
      .filter((e) => !removed.has(String(e.id)) && !removed.has(String(e.term)))
      .filter((e) => !policy.languages || !e.lang || e.category === 'extremism' ||   // nazi slogans travel across languages
        policy.languages.includes(String(e.lang).toLowerCase()));
    policy.allowBare = policy.allow.map((x) => bareTerm(x, t)).filter(Boolean);
    policy.reservedBare = new Set(policy.reserved.map((x) => bareTerm(x, t)).filter(Boolean));
    policy.protectBare = new Map(policy.protect.map((x) => [bareTerm(x, t), String(x)]).filter(([b]) => b));
    compiled = entries.map((e) => {
      const c = compileEntry(e, t);
      c.excuses = [...c.exceptions, ...policy.allowBare].filter(Boolean);
      c.allowSelf = policy.allowBare.includes(c.bare);
      return c;
    });
    compiled.forEach((c, k) => { c.order = k; });
    compiled.searchable = compiled.filter((c) => ['anywhere', 'word', 'phrase'].includes(c.match));
    // an index, so that a name is only tried against the entries it could possibly contain
    const idx = { byWord: new Map(), tri: new Map(), maskable: new Set() };
    const put = (m, k, c) => { if (!m.has(k)) m.set(k, new Set()); m.get(k).add(c); };
    for (const c of compiled.searchable) {
      put(idx.byWord, c.bare, c);
      if (c.folded.length >= MIN_ANYWHERE) put(idx.byWord, '~' + c.folded, c);
      if (c.match !== 'word') for (const k of [c.bare, c.folded]) if (k.length >= 3) put(idx.tri, k.slice(0, 3), c);
      if (c.match !== 'phrase' && c.bare.length >= 3) idx.maskable.add(c);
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
    if (!e || typeof e.term !== 'string' || !e.term.trim()) throw new Error('slurguard: an added entry needs a "term"');
    const out = { category: 'custom', severity: 4, ...e };
    out.id = String(e.id ?? `custom.${String(k ?? 0)}.${e.term}`);
    return out;
  };

  rebuild();

  // every entry of every kind and language, as bare letters, for codes: a random code may
  // collide with anything, and regenerating costs nothing, so nothing is spared here
  let codeSet = null;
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
      ).map((e) => (filter.withTerms ? { ...e } : (({ term, ...rest }) => rest)(e)));
    },
    /** The entries a word would trigger, disguised or not, whatever the current settings. */
    find(word) {
      const all = { ...policy, categories: {}, ambiguous: { low: 'refuse', high: 'refuse' }, locale: [], allowBare: [] };
      const ids = new Set(find(word, compiled, all, t).matches.map((m) => m.id));
      return compiled.filter((c) => ids.has(c.id)).map((c) => ({ ...c.entry }));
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
      policy.add.push({ ...entry, id: entry.id ?? `custom.${policy.add.length}.${entry.term}` });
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
