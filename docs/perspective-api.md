# After Perspective API: checking usernames without it

Perspective API stops on 31 December 2026, and Google offers no migration path
([perspectiveapi.com](https://perspectiveapi.com/), read on 7 December 2026). Many projects used
it for more than comments: a username, a display name or a team name was sent to it and refused
above a toxicity score. This page is for that use.

## What changes, honestly

Perspective was a model that scored how toxic a text sounds. slurguard is not a model: it reads a
list of words and every disguise of them, and answers with a verdict. That is a better fit for
names and a worse one for conversation.

| | Perspective API | slurguard |
|---|---|---|
| where it runs | a Google server, an API key, a quota | your own process, no network, no key |
| what it reads | the meaning of a sentence | words, and how they were disguised |
| short names (`xX_n1gg4_Xx`, a slur in Cyrillic letters) | read like any text | each disguise undone, then matched |
| real names that look like slurs (*Van Dyke*, *Cumming*) | no list of real names | held for a person, or allowed |
| insults with no listed word, sarcasm, threats | yes | no |
| answer | a score from 0 to 1, to threshold yourself | allow, review or refuse, and the reason |
| the same text tomorrow | the same score only if the model did not change | the same verdict for a given version |

If you scored chat messages for tone, slurguard replaces only the part about slurs; keep a model
for the rest (see the second tier below).

## The code

```js
// before
const res = await fetch(`https://commentanalyzer.googleapis.com/v1alpha1/comments:analyze?key=${KEY}`, {
  method: 'POST',
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify({ comment: { text: username }, requestedAttributes: { TOXICITY: {} } }),
});
const score = (await res.json()).attributeScores.TOXICITY.summaryScore.value;
if (score > 0.8) reject(username);

// after
import { createGuard } from 'slurguard';
const guard = createGuard({ maxLength: 64 });
const result = guard.check(username);
if (result.verdict === 'refuse') reject(username, guard.message(result));
if (result.verdict === 'review') holdForModerator(username, result.code);
```

```python
# after, in Python
from slurguard import create_guard
guard = create_guard('standard', max_length=64)
result = guard.check(username)
```

## Your old threshold, as a preset

A threshold was the one setting Perspective gave you. Its nearest equivalent is the preset:

| you refused above | you were | start with |
|---|---|---|
| 0.9 | refusing only what is plainly hateful | `relaxed` |
| 0.7 to 0.8 | the usual setting | `standard` (the default) |
| 0.5 or lower | refusing anything doubtful, swear words included | `strict` |
| a children's product | | `kids` |

`strict` and `kids` also read typos made on purpose and words written backwards, and hold them for
a person. The [README](../README.md#severity-certainty-and-presets) shows what each preset does to the same eight names.

## A second tier, for what a list cannot see

The `review` verdict exists for the names a word list cannot decide. If you have no moderators,
those are the ones to send to a model: 32 of 233,614 real names on the benchmark in `standard`,
instead of every name.

```js
const result = guard.check(username);
if (result.verdict === 'allow') accept();
else if (result.verdict === 'refuse') reject(guard.message(result));
else {
  // a hosted moderation endpoint or an open safety model you run yourself, for example
  const flagged = await yourModerationModel(username);
  flagged ? reject() : accept();
}
```

Two cautions. A model sees a name without its context too, so it can be wrong about a surname;
let it decide only the held names, never the refused ones. And log what it
decided: `slurguard audit` on those logs shows which held names keep coming back, and they can go
into `allow`.

## Before the switch

Run the names you already accepted through slurguard, to see what would change on day one:

```console
$ slurguard audit existing-usernames.txt
```

The [migration guide](migration.md) covers the other filters (bad-words, obscenity, leo-profanity,
better_profanity).
