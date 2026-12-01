export type Verdict = 'allow' | 'review' | 'refuse';
export type Action = Verdict;
export type PresetName = 'relaxed' | 'standard' | 'strict' | 'kids';
export type Category =
  | 'racism' | 'antisemitism' | 'religious' | 'homophobia' | 'transphobia' | 'ableism' | 'misogyny'
  | 'extremism' | 'incitement' | 'profanity' | 'sexual' | 'insult'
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

export interface Result {
  verdict: Verdict;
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
  /** The project's language(s): words ordinary there pass, ambiguous words of that language wake up. */
  locale?: string | string[];
  /** Only load these languages' entries (nazi slogans always stay). */
  languages?: string[];
  /** Language packs to add, e.g. import fr from 'slurguard/packs/fr.json'. */
  packs?: Array<{ lang: string; entries: Entry[] }>;
  /** Judge at most this many code points (default and maximum 4096). Set 64 for usernames. */
  maxLength?: number;
  /** Words whose own language mostly uses them innocently (apple, banana): off unless true. */
  polysemous?: boolean;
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
}

export function createGuard(options?: Options): Guard;
export function check(text: string, opts?: { mode?: 'name' | 'text' }): Result;
export function isAllowed(text: string, opts?: { mode?: 'name' | 'text' }): boolean;
export const PRESETS: PresetName[];
export default createGuard;
