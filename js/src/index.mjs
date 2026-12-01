// slurguard: keeps slurs out of usernames and short public text, sees through disguised
// letters, and never refuses a real name because of the letters inside it.
// This entry point loads every language. For browsers, see `slurguard/lite`.
import DATA from '../data/all.json' with { type: 'json' };
import { makeApi } from './engine.mjs';

export const { createGuard, PRESETS, check, isAllowed, formsOf } = makeApi(DATA);
export default createGuard;
