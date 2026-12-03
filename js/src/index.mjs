// slurguard: keeps slurs out of usernames and short public text, sees through disguised
// letters, and does its utmost never to refuse a real name.
// This entry point loads every language (the core plus all packs). For browsers, see `slurguard/lite`.
import CORE from '../data/core.json' with { type: 'json' };
import PACKS from '../data/packs/all.mjs';
import { makeApi, SlurguardError } from './engine.mjs';

const DATA = { ...CORE, entries: [...CORE.entries, ...PACKS.flatMap((p) => p.entries)] };
export const { createGuard, PRESETS, check, isAllowed, formsOf } = makeApi(DATA);
export { SlurguardError };
export default createGuard;
