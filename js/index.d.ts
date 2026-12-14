/// <reference lib="es2015.iterable" />
export type Verdict = 'allow' | 'review' | 'refuse';
export type Action = Verdict;
export type PresetName = 'relaxed' | 'standard' | 'strict' | 'kids';
export type Category =
  | 'racism' | 'antisemitism' | 'religious' | 'homophobia' | 'transphobia' | 'ableism' | 'misogyny'
  | 'extremism' | 'incitement' | 'profanity' | 'sexual' | 'insult'
  | 'threat' | 'sexual-threat' | 'self-harm' | 'intimidation' | 'dehumanization' | 'identity-attack' | 'harassment' | 'grooming'
  | 'reserved' | 'impersonation' | 'personal-data' | 'custom' | (string & {});

export interface Entry {
  id?: string;
  term: string;
  lang?: string;
  category?: Category;
  /** 4: a slur aimed at a group; 3: derogatory toward a group; 2: vulgar; 1: merely pejorative. */
  severity?: 1 | 2 | 3 | 4;
  match?: 'anywhere' | 'word' | 'phrase' | 'script' | 'code' | 'symbol' | 'echo';
  ambiguous?: 'low' | 'high';
  ordinary_in?: string[];
  collides_with?: string;
  exceptions?: string[];
}

export interface Match {
  id: string;
  category: Category;
  severity: number;
  action: Exclude<Action, 'allow'>;
  /** Offsets in the original text (UTF-16 code units, like String.prototype.slice). */
  start: number;
  end: number;
  /** Which disguises were seen through: leetspeak, mixed-scripts, invisible-characters... */
  how: string[];
  pass: string;
  /** Only in explain(). */
  term?: string;
}

/** Why, in one word, never which word: for logs, metrics and the message shown to the user. */
export type ReasonCode =
  | 'HATE' | 'HATE_DISGUISED' | 'POSSIBLE_HATE' | 'OFFENSIVE' | 'OFFENSIVE_DISGUISED' | 'CUSTOM' | 'CUSTOM_DISGUISED'
  | 'RESERVED' | 'IMPERSONATION' | 'PERSONAL_DATA' | 'DISGUISE_ATTEMPT' | 'TOO_LONG' | 'CONTROL_CHARACTERS'
  | 'THREAT' | 'THREAT_DISGUISED' | 'SEXUAL_THREAT' | 'SEXUAL_THREAT_DISGUISED'
  | 'SELF_HARM_INCITEMENT' | 'SELF_HARM_INCITEMENT_DISGUISED' | 'INTIMIDATION' | 'INTIMIDATION_DISGUISED'
  | 'DEHUMANIZATION' | 'DEHUMANIZATION_DISGUISED'
  | 'IDENTITY_ATTACK' | 'IDENTITY_ATTACK_DISGUISED' | 'INSULT' | 'INSULT_DISGUISED' | 'GROOMING' | 'GROOMING_DISGUISED';

export interface Result {
  verdict: Verdict;
  /** null when the verdict is allow. */
  code: ReasonCode | null;
  matches: Match[];
  /** A disguise was attempted (invisible characters, mixed scripts), even with no known word. */
  evasive: boolean;
  reasons: string[];
}

export type CategoryRule = Action | { action: Action; minSeverity?: number };

export interface Options {
  preset?: PresetName;
  /** 'name' (default): words glued together count. 'text': sentences, reasoned word by word. */
  mode?: 'name' | 'text';
  categories?: Partial<Record<Category, CategoryRule>>;
  ambiguous?: { low?: Action; high?: Action };
  evasive?: Action;
  /** Text mode: the most a sentence rule gets when it may be innocent (a question, a quote, reported
   *  speech, game or joke talk, a third person). Default from the preset: allow, review, review, refuse. */
  phraseDoubt?: Action;
  /** The project's language(s): words ordinary there pass, ambiguous words of that language wake up. */
  locale?: string | string[];
  /** Only load these languages' entries (nazi slogans always stay). */
  languages?: string[];
  /** Language packs to add, e.g. import fr from 'slurguard/packs/fr.json'. */
  packs?: Array<{ lang: string; entries: readonly object[] }>;
  /** Judge at most this many code points (default and maximum 4096). Set 64 for usernames. */
  maxLength?: number;
  /** Text mode, no locale set: wake the contextual words of the language a message's common words
   *  point to (a word that is also a name stays asleep when written with a capital). On unless false. */
  guessLocale?: boolean;
  /** Words whose own language mostly uses them innocently (apple, banana): off unless true. */
  polysemous?: boolean;
  /** Forgive a typo made on purpose (one letter off, on the certain hate slurs of six letters or more
   *  and your custom words), held for a person. Part of the wide reading. */
  typos?: boolean;
  /** The wide reading: typos, plus words written backwards from five letters; held for a person,
   *  never refused. On in strict and kids, off in relaxed and standard. */
  wide?: boolean;
  allow?: string[];
  remove?: string[];
  add?: Entry[];
  /** true: a built-in list (admin, support...); 'extended': 600+ web paths and roles; or your own list. */
  reserved?: boolean | 'extended' | string[];
  /** Names that must not be imitated with lookalike letters (PayPal, your brand). */
  protect?: string[];
  data?: unknown;
}

export interface Guard {
  check(text: string, opts?: { mode?: 'name' | 'text' }): Result;
  explain(text: string, opts?: { mode?: 'name' | 'text' }): Result;
  isAllowed(text: string, opts?: { mode?: 'name' | 'text' }): boolean;
  censor(text: string, opts?: { mask?: string; mode?: 'name' | 'text' }): string;
  list(filter?: { category?: Category; lang?: string; severity?: number; ambiguous?: string; withTerms?: boolean }): Entry[];
  find(word: string, opts?: { withTerms?: boolean }): Entry[];
  remove(idOrTerm: string): number;
  add(entry: Entry): Guard;
  allow(word: string): Guard;
  audit(names: string[], opts?: { mode?: 'name' | 'text' }): Array<{ text: string; verdict: Verdict; ids: string[] }>;
  export(): Options;
  readonly settings: Options;
  isSafeCode(code: string): boolean;
  safeCode(length?: number, alphabet?: string): string;
  /** What to tell the person who typed it (en, fr, es, de, pt, it), never the word; null for allow. */
  message(result: Result, lang?: string, mode?: 'name' | 'text'): string | null;
  /** The same key for every disguise of the same word: count distinct attempts to see probing. */
  fingerprint(text: string): string;
  /** The version of the built-in data, twelve hexadecimal digits: log it next to verdicts. */
  readonly dataVersion: string;
  /** A whole profile: each field in its mode, and the name fields read together (held at most). */
  checkFields(record: Record<string, string | null | undefined> | Map<string, string | null | undefined>, opts?: { modes?: Record<string, 'name' | 'text'> }): {
    verdict: Verdict; fields: Record<string, Result>; cross: Result | null;
  };
  /** Suggestions from moderators' decisions; never applied by itself. */
  learn(decisions: Iterable<{ text: string; decision: Verdict; mode?: 'name' | 'text' }>, opts?: { min?: number }): {
    allow: Array<{ word: string; count: number }>;
    add: Array<{ term: string; count: number }>;
    entries: Array<{ id: string; seen: number; overturned: number }>;
  };
  /** The languages of the packs this guard was given (slurguard/lite), to pass them again. */
  readonly packs: string[];
}

/** A wrong setting or entry. */
export class SlurguardError extends Error {
  /** BAD_OPTIONS, UNKNOWN_OPTION, UNKNOWN_PRESET, UNKNOWN_CATEGORY, BAD_VALUE, BAD_ENTRY, TOO_LONG, NO_SAFE_CODE */
  readonly code: string;
  /** Which setting, as a dotted path (categories.racism). */
  readonly path: string;
}

export function createGuard(options?: Options): Guard;
export function check(text: string, opts?: { mode?: 'name' | 'text' }): Result;
export function isAllowed(text: string, opts?: { mode?: 'name' | 'text' }): boolean;
export const PRESETS: PresetName[];
/** @internal The forms computed for an entry, for the test of the precomputed data. */
export function formsOf(entry: Entry): [string, string, string, string[]];
export default createGuard;
