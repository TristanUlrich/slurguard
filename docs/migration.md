# Moving from another filter

slurguard answers with three verdicts instead of yes or no, so a migration is mostly a decision
about the middle one: what your product does with a name that is **held for a person**
(`review`). The rest is a direct translation. The calls below are the ones the
[benchmark](../bench/run_js.mjs) uses for each library.

## The one decision to make first

| your old filter said | slurguard says | what to do |
|---|---|---|
| profane | `refuse` | the same as before: reject, with `guard.message(result)` |
| profane | `review` | **new**: accept the name and hide it until a moderator has looked, or put it in a queue. Refusing it would refuse surnames like *Van Dyke* |
| clean | `allow` | the same as before |

If you have no moderation queue yet, treat `review` as `allow` at first and log it: the logs tell
you how many held names a queue would receive. On the benchmark, the standard preset holds 31 of
233,614 real names.

## From bad-words

```js
// before
const { Filter } = require('bad-words');
const filter = new Filter();
filter.isProfane(name);
filter.clean(text);
filter.addWords('pineapple');

// after
import { createGuard } from 'slurguard';
const guard = createGuard({ maxLength: 64, add: [{ term: 'pineapple', category: 'custom' }] });
const chat = createGuard({ mode: 'text', maxLength: 2000, add: [{ term: 'pineapple', category: 'custom' }] });
!guard.isAllowed(name);        // or read guard.check(name).verdict to tell review from refuse
chat.censor(text);
```

bad-words refuses swear words; the standard preset does not. To keep refusing them, add
`categories: { profanity: 'refuse', sexual: 'refuse' }` or use `preset: 'strict'`.

## From obscenity

```js
// before
const { RegExpMatcher, TextCensor, englishDataset, englishRecommendedTransformers } = require('obscenity');
const matcher = new RegExpMatcher({ ...englishDataset.build(), ...englishRecommendedTransformers });
matcher.hasMatch(name);
new TextCensor().applyTo(text, matcher.getAllMatches(text));

// after
const guard = createGuard({ maxLength: 64 });
!guard.isAllowed(name);
createGuard({ mode: 'text', maxLength: 2000 }).censor(text);
```

obscenity's whitelist becomes `allow: ['Scunthorpe', ...]`; slurguard already knows most real
names, so start with an empty one and add what `audit` shows.

## From leo-profanity

```js
// before
const filter = require('leo-profanity');
filter.check(name);
filter.clean(text);
filter.add(['pineapple']);
filter.addWhitelist('Scunthorpe');

// after
const guard = createGuard({ maxLength: 64, add: [{ term: 'pineapple', category: 'custom' }] });
!guard.isAllowed(name);
createGuard({ mode: 'text', maxLength: 2000 }).censor(text);
guard.allow('Scunthorpe');          // a word that always passes
```

## From better_profanity (Python)

```python
# before
from better_profanity import profanity
profanity.add_censor_words(['pineapple'])
profanity.contains_profanity(name)
profanity.censor(text)

# after
from slurguard import create_guard
guard = create_guard('standard', max_length=2000, add=[{'term': 'pineapple', 'category': 'custom'}])
not guard.is_allowed(name)
guard.censor(text)            # text mode by default
```

## Your own word list

Each word of your list becomes an `add` entry. Its disguises are covered at once: an entry
`pineapple` also catches `xX_p1neapple`, `p i n e a p p l e` and the same word in Cyrillic
letters. `category: 'custom'` is refused in every preset; give a severity and a real category
instead (`{ term, category: 'insult', severity: 2 }`) if the preset should decide.

## Before switching on

Run your existing usernames through the new settings and read what would change:

```console
$ slurguard audit existing-usernames.txt --locale en
```

Every line is a name that would be refused or held. Names that should pass go into `allow`; the
rest is the queue your moderators will see on day one. Do the same after each update of slurguard
to see which verdicts the new version changes.
