// Sentence rules: threats and the like, read word by word after the disguises are undone.
// Text mode only. The rules are data (data/sources/phrases.json, built into core.json as
// "phrases"); this file is the small interpreter that reads them. python/slurguard/_phrases.py is
// the same interpreter, line for line: both must return the same matches for every text.
//
// A rule is a sequence of elements, matched over the words of one clause:
//   NAME       one word of the class NAME          word      that literal word
//   NAME?      zero or one                         NAME*3    zero to three (fewest first)
//   a|B|c      one word that is any of them (literal words and classes), with ? and *N as above
//   ~3         zero to three words of any kind, never a negation; ~3-DET: never a word of DET either
//   @NAME      one of the alternatives of the pattern NAME (each a sequence); @NAME? optional
//   ^          the start of the clause, after interjections only (class INTERJ)
//   %doubt     the match is held for a person at most (a third person, a "could")
// A match is dropped when a negation stands just before it in its clause, and held at most when
// it is a question, inside quotation marks, reported ("police said"), or next to game or joke words.

export const MAX_PHRASE_WORDS = 1024;
const MAX_PHRASE_MATCHES = 32;
// steps of the matcher: at most STEPS_PER_TRY per rule and starting word, STEPS_PER_TEXT in all per
// language (a text built to make it search stops being read, it does not slow the server)
const STEPS_PER_TRY = 2000, STEPS_PER_TEXT = 12000;
const NEG_WINDOW = 6;
// the en dash and the long dash, written by code point (they also cut a clause)
const DASHES = String.fromCharCode(0x2013, 0x2014);
const LAUGH = /[\u{1F602}\u{1F923}\u{1F606}\u{1F61C}\u{1F61D}\u{1F61B}\u{1F609}\u{1F643}\u{1F480}\u{1F62D}\u{1F604}\u{1F601}\u{1F60F}]/u;

function parseElement(s) {
  if (s === '^') return { k: 'anchor' };
  if (s === '%doubt') return { k: 'doubt' };
  if (s[0] === '~') { const [n, not] = s.slice(1).split('-'); return { k: 'gap', max: Number(n), not: not ?? null }; }
  let min = 1, max = 1, name = s;
  if (name.endsWith('?')) { min = 0; name = name.slice(0, -1); }
  else { const star = name.indexOf('*'); if (star > 0) { min = 0; max = Number(name.slice(star + 1)); name = name.slice(0, star); } }
  if (name[0] === '@') return { k: 'pat', name: name.slice(1), opt: min === 0 };
  if (name.includes('|')) return { k: 'alt', names: name.split('|').map((n) => ({ cls: /^[A-Z]/.test(n), n })), min, max };
  return { k: /^[A-Z]/.test(name) ? 'class' : 'lit', name, min, max };
}

// What the first word of a sequence can be: { classes, lits, any }.
function firstOf(seq, patterns, depth) {
  const f = { classes: new Set(), lits: new Set(), any: false };
  if (depth > 8) { f.any = true; return f; }
  for (let i = 0; i < seq.length; i++) {
    const el = seq[i];
    if (el.k === 'anchor' || el.k === 'doubt') continue;
    if (el.k === 'gap') { f.any = true; return f; }
    if (el.k === 'pat') {
      const rest = seq.slice(i + 1);
      for (const alt of patterns.get(el.name) ?? []) {
        const g = firstOf(alt.concat(rest), patterns, depth + 1);
        for (const c of g.classes) f.classes.add(c);
        for (const l of g.lits) f.lits.add(l);
        if (g.any) f.any = true;
      }
      if (!el.opt) return f;
      continue;
    }
    if (el.k === 'alt') for (const a of el.names) (a.cls ? f.classes : f.lits).add(a.n);
    else (el.k === 'class' ? f.classes : f.lits).add(el.name);
    if (el.min > 0) return f;
  }
  f.any = true;   // everything optional: a match could start anywhere
  return f;
}

export function compilePhrases(raw) {
  const langs = [];
  for (const lang of Object.keys(raw ?? {}).sort()) {
    const src = raw[lang];
    if (!src || typeof src !== 'object' || !src.rules) continue;
    const classes = new Map();
    for (const [k, words] of Object.entries(src.classes ?? {})) classes.set(k, new Set(words));
    // word -> the classes it belongs to, so that each word of a text is looked up once
    const index = new Map();
    for (const [k, set] of classes) for (const w of set) { if (!index.has(w)) index.set(w, []); index.get(w).push(k); }
    const patterns = new Map();
    for (const [k, alts] of Object.entries(src.patterns ?? {})) patterns.set(k, alts.map((a) => a.map(parseElement)));
    const rules = src.rules.map((r) => ({ id: r.id, category: r.category, severity: r.severity ?? 4,
      seq: r.seq.map(parseElement), notNext: r.notNext ?? null }));
    // the words a rule can start with: it is tried only from those (any: it can start anywhere)
    for (const r of rules) r.first = firstOf(r.seq, patterns, 0);
    langs.push({ lang, classes, index, patterns, rules });
  }
  return langs;
}

// A masked reading (f*cking) fits a word of the class with the same length and the same visible
// letters; at least half its letters must be visible.
const fitsMask = (m, word) => {
  if (m.length !== word.length) return false;
  let seen = 0;
  for (let k = 0; k < m.length; k++) { if (m[k] === '*') continue; if (m[k] !== word[k]) return false; seen++; }
  return 2 * seen >= m.length;
};
// The classes of a word for one language, computed once (classesOf) before the rules run.
function classesOf(L, w) {
  const c = new Set();
  for (const r of w.rs) for (const k of L.index.get(r) ?? []) c.add(k);
  for (const m of w.masked) for (const [k, set] of L.classes) { if (c.has(k)) continue; for (const x of set) if (fitsMask(m, x)) { c.add(k); break; } }
  return c;
}
const has = (L, cls, w) => w.cls.has(cls);
const is = (w, lit) => w.rs.includes(lit);

// The words of a text and where its clauses and sentences are. words: [{ rs: [readings], start,
// end, sep }], sep being the original text between the previous word and this one.
export function layout(words, tail) {
  let clause = 0, sentence = 0, quote = false;
  const sentQ = [];
  for (let n = 0; n < words.length; n++) {
    const w = words[n];
    const sep = w.sep;
    if (n > 0) {
      if (/[.!?;:\n,()[\]{}…|]/.test(sep) || / - /.test(sep) || [...DASHES].some((d) => sep.includes(d))) clause++;
      if (/[.!?\n…]/.test(sep)) { sentQ[sentence] = sep.includes('?'); sentence++; }
    }
    for (const ch of sep) {
      if (ch === '"' || ch === '„') quote = !quote;
      else if (ch === '“' || ch === '«') quote = true;
      else if (ch === '”' || ch === '»') quote = false;
    }
    w.clause = clause; w.sentence = sentence; w.quote = quote;
    // a closing quotation mark right after the word still counts it as quoted
  }
  sentQ[sentence] = tail.includes('?');
  for (const w of words) w.question = !!sentQ[w.sentence];
}

function negBefore(L, words, s) {
  for (let k = s - 1, n = 0; k >= 0 && n < NEG_WINDOW; k--, n++) {
    const w = words[k];
    if (w.clause !== words[s].clause) break;
    if (has(L, 'CONJ', w)) break;
    if (has(L, 'NEG', w)) return true;
    if (is(w, 't') && k > 0 && has(L, 'AUXN', words[k - 1])) return true;
  }
  return false;
}

// "not a joke", "no joke", "im not kidding": a joke word denied by the words just before it
function jokeDenied(L, words, k) {
  for (let j = k - 1; j >= 0 && j >= k - 2 && words[j].clause === words[k].clause; j--) if (has(L, 'JOKENEG', words[j])) return true;
  return false;
}

// Counter-speech: a word that condemns what was said (class COUNTER: racist, inhumane, reported),
// in the sentence of the match or the one after it, not denied by a negation just before it ("not
// racist") and not cut from the match by a "but" (class BUT). Returns 0 (none), 1 (condemned) or 2
// (condemned and someone else's words: quoted, or a word of REPORT in the sentence, not cut by a "but";
// or a saying denied before the match: "I never said that").
function counterSpeech(L, words, s, end, quoted) {
  if (!L.classes.has('COUNTER')) return 0;
  const sent = words[s].sentence;
  const butBetween = (a, b) => { for (let j = a + 1; j < b; j++) if (has(L, 'BUT', words[j])) return true; return false; };
  let counter = false, said = quoted;
  for (let k = 0; k < words.length; k++) {
    const w = words[k];
    if ((w.sentence !== sent && w.sentence !== sent + 1) || (k >= s && k < end)) continue;
    if (!counter && has(L, 'COUNTER', w) && !(k < s && butBetween(k, s))) {
      let denied = false;
      for (let j = k - 1; j >= 0 && j >= k - 3 && words[j].clause === w.clause; j--) if (has(L, 'NEG', words[j])) { denied = true; break; }
      if (!denied) counter = true;
    }
    if (!said && w.sentence === sent && has(L, 'REPORT', w) && !(k < s && butBetween(k, s)) && !(k >= end && butBetween(end - 1, k))) said = true;
    // "I never said that", "je n'ai jamais dit que", "maine kabhi nahi kaha ki": a saying denied just
    // before the match (three words at most between them) takes it back, condemning word or not
    if (k < s && k >= s - 4 && w.sentence === sent && has(L, 'REPORT', w) && !butBetween(k, s))
      for (let j = k - 1; j >= 0 && j >= k - 3 && words[j].clause === w.clause; j--) if (has(L, 'NEG', words[j])) return 2;
  }
  return counter ? (said ? 2 : 1) : 0;
}

// ^: only interjections between the start of the clause and pos. words[k].open (set once per text)
// says that every word before k in its clause is an interjection.
function anchorOk(L, words, pos, clause) {
  return pos === 0 || words[pos - 1].clause !== clause || (words[pos - 1].open && has(L, 'INTERJ', words[pos - 1]));
}

// Every way a pattern can end from word pos, in the order a depth-first search meets them, each
// once: [[end, doubt], ...]. Kept per text (memo), so the rules that start the same way ("I will",
// "those people like you") read it once. Not kept when the step budget ran out on the way.
function patternEnds(L, words, name, pos, clause, memo, budget) {
  const key = name + ' ' + pos + ' ' + clause;
  const known = memo.get(key);
  if (known) return known;
  const out = [];
  for (const alt of L.patterns.get(name) ?? []) allEnds(L, words, alt, 0, pos, clause, false, out, memo, budget);
  if (budget.n >= 0) memo.set(key, out);
  return out;
}

function allEnds(L, words, seq, i, pos, clause, doubt, out, memo, budget) {
  if (--budget.n < 0) return;
  if (i === seq.length) { if (!out.some((e) => e[0] === pos && e[1] === doubt)) out.push([pos, doubt]); return; }
  const el = seq[i];
  if (el.k === 'anchor') { if (anchorOk(L, words, pos, clause)) allEnds(L, words, seq, i + 1, pos, clause, doubt, out, memo, budget); return; }
  if (el.k === 'doubt') { allEnds(L, words, seq, i + 1, pos, clause, true, out, memo, budget); return; }
  if (el.k === 'pat') {
    for (const [e, d] of patternEnds(L, words, el.name, pos, clause, memo, budget)) allEnds(L, words, seq, i + 1, e, clause, doubt || d, out, memo, budget);
    if (el.opt) allEnds(L, words, seq, i + 1, pos, clause, doubt, out, memo, budget);
    return;
  }
  const min = el.k === 'gap' ? 0 : el.min, max = el.max;
  let p = pos;
  for (let c = 0; c <= max; c++) {
    if (c >= min) allEnds(L, words, seq, i + 1, p, clause, doubt, out, memo, budget);
    if (c === max || !step(L, words, el, p, clause)) break;
    p++;
  }
}

// Whether word p can be taken by element el (a class, a word, a choice, or a gap).
function step(L, words, el, p, clause) {
  const w = words[p];
  if (!w || w.clause !== clause) return false;
  if (el.k === 'gap') return !(has(L, 'NEG', w) || (el.not && has(L, el.not, w)));
  if (el.k === 'class') return has(L, el.name, w);
  if (el.k === 'alt') return el.names.some((a) => (a.cls ? has(L, a.n, w) : is(w, a.n)));
  return is(w, el.name);
}

// Depth-first: the first way the sequence fits, from word pos. Returns { end, doubt } or null.
function fit(L, words, seq, i, pos, clause, doubt, memo, budget) {
  if (--budget.n < 0) return null;
  if (i === seq.length) return { end: pos, doubt };
  const el = seq[i];
  if (el.k === 'anchor') return anchorOk(L, words, pos, clause) ? fit(L, words, seq, i + 1, pos, clause, doubt, memo, budget) : null;
  if (el.k === 'doubt') return fit(L, words, seq, i + 1, pos, clause, true, memo, budget);
  if (el.k === 'pat') {
    for (const [e, d] of patternEnds(L, words, el.name, pos, clause, memo, budget)) {
      const r = fit(L, words, seq, i + 1, e, clause, doubt || d, memo, budget);
      if (r) return r;
    }
    return el.opt ? fit(L, words, seq, i + 1, pos, clause, doubt, memo, budget) : null;
  }
  const min = el.k === 'gap' ? 0 : el.min, max = el.max;
  let p = pos;
  for (let c = 0; c <= max; c++) {
    if (c >= min) { const r = fit(L, words, seq, i + 1, p, clause, doubt, memo, budget); if (r) return r; }
    if (c === max || !step(L, words, el, p, clause)) break;
    p++;
  }
  return null;
}

// The words used as an exclamation ("putain, je suis nul", "kurwa, przegrałem", "fuck, I lost"):
// a swear word of the class SWEAR at the start of its clause (after interjections only), not
// followed by a word of SWEARNOT ("putain de", "fuck you"), in a sentence that addresses no one
// (no word of YOU or YOUR). Swearing at oneself or at the game is not insulting a person.
export function exclamations(langs, words) {
  const out = new Set();
  for (const L of langs) {
    if (!L.classes.has('SWEAR')) continue;
    for (const w of words) w.cls = classesOf(L, w);
    for (let k = 0; k < words.length; k++)
      words[k].open = k === 0 || words[k].clause !== words[k - 1].clause || (words[k - 1].open && has(L, 'INTERJ', words[k - 1]));
    const addressed = new Set();
    for (const w of words) if (has(L, 'YOU', w) || has(L, 'YOUR', w)) addressed.add(w.sentence);
    for (let k = 0; k < words.length; k++) {
      const w = words[k], next = words[k + 1];
      if (!has(L, 'SWEAR', w) || !w.open || addressed.has(w.sentence)) continue;
      if (next && next.clause === w.clause && has(L, 'SWEARNOT', next)) continue;
      out.add(k);
    }
  }
  return out;
}

// The rule matches in a text, with whether each is in doubt. One per rule and starting word.
export function phraseMatches(langs, words, text) {
  const out = [];
  if (!words.length) return out;
  for (const L of langs) {
    for (const w of words) w.cls = classesOf(L, w);
    for (let k = 0; k < words.length; k++)
      words[k].open = k === 0 || words[k].clause !== words[k - 1].clause || (words[k - 1].open && has(L, 'INTERJ', words[k - 1]));
    let steps = STEPS_PER_TEXT;
    const memo = new Map();
    // where each class and each word stands, so that a rule is tried only where it can start
    const atCls = new Map(), atLit = new Map();
    for (let n = 0; n < words.length; n++) {
      for (const c of words[n].cls) { if (!atCls.has(c)) atCls.set(c, []); atCls.get(c).push(n); }
      for (const r of words[n].rs) { if (!atLit.has(r)) atLit.set(r, []); atLit.get(r).push(n); }
    }
    for (const rule of L.rules) {
      let starts;
      if (rule.first.any) starts = words.map((_, n) => n);
      else {
        const found = new Set();
        for (const c of rule.first.classes) for (const n of atCls.get(c) ?? []) found.add(n);
        for (const l of rule.first.lits) for (const n of atLit.get(l) ?? []) found.add(n);
        starts = [...found].sort((a, b) => a - b);
      }
      let after = 0;   // the next match of this rule starts after this one
      for (const s of starts) {
        if (out.length >= MAX_PHRASE_MATCHES || steps <= 0) break;
        if (s < after) continue;
        const clause = words[s].clause;
        const budget = { n: Math.min(STEPS_PER_TRY, steps) };
        const r = fit(L, words, rule.seq, 0, s, clause, false, memo, budget);
        steps -= Math.min(STEPS_PER_TRY, steps) - Math.max(budget.n, 0);
        if (!r || r.end <= s) continue;
        if (rule.notNext && words[r.end] && words[r.end].clause === clause && has(L, rule.notNext, words[r.end])) continue;
        if (negBefore(L, words, s)) continue;
        let doubt = r.doubt;
        const sent = words[s].sentence;
        if (words[s].question) doubt = true;
        let quoted = false;
        for (let k = s; k < r.end; k++) if (words[k].quote) quoted = true;
        if (quoted) doubt = true;
        // condemned someone else's words: not a threat; condemned only: held at most
        const cs = counterSpeech(L, words, s, r.end, quoted);
        if (cs === 2) continue;
        if (cs === 1) doubt = true;
        for (let k = s - 1; k >= 0 && words[k].sentence === sent; k--) if (has(L, 'REPORT', words[k])) { doubt = true; break; }
        for (let k = 0; k < words.length; k++) {
          const w = words[k];
          if ((w.sentence !== sent && w.sentence !== sent + 1) || (k >= s && k < r.end)) continue;   // not a word of the match itself
          if ((has(L, 'GAME', w) || has(L, 'JOKE', w)) && !jokeDenied(L, words, k)) { doubt = true; break; }
        }
        // laughing emoji in the sentence or just after it
        const from = words[s].start;
        let to = text.length;
        for (const w of words) if (w.sentence > sent + 1) { to = w.start; break; }
        if (LAUGH.test(text.slice(from, to))) doubt = true;
        out.push({ rule, lang: L.lang, from: s, to: r.end, doubt });
        after = r.end;
      }
    }
  }
  return out;
}
