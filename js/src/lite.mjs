// slurguard/lite: the hand-curated core only (about 530 kB, 120 kB compressed), for browsers and small bundles.
// Add the languages you need:
//   import { createGuard } from 'slurguard/lite';
//   import fr from 'slurguard/packs/fr.json' with { type: 'json' };
//   const guard = createGuard({ packs: [fr] });
import DATA from '../data/core.json' with { type: 'json' };
import { makeApi, SlurguardError } from './engine.mjs';

export const { createGuard, PRESETS, check, isAllowed, formsOf } = makeApi(DATA);
export { SlurguardError };
export default createGuard;
