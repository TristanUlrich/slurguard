# Three verdicts: designing a filter for the people who moderate

*Part of the [slurguard articles](README.md). Every function named here is in the
[API reference](../api.md).*

Most word filters answer one question, *is this bad?*, with yes or no. slurguard answers with
three words, `allow`, `review` and `refuse`, and surrounds the answer with tools for the person who
has to act on it. This article explains why.

## Some cases cannot be decided from the string

*Van Dyke* is a Dutch surname and contains a slur. *Negro* is a slur in English and the colour
black in Spanish. *14/88* is a neo-Nazi code and also two numbers. *Kys* is "kill yourself" and a
surname.

A yes-or-no filter has to pick. If it refuses, a real person is told their name is a slur. If it
allows, every slur with a namesake gets through, and attackers learn which ones. Any fixed answer
is wrong for someone.

`review` is the third answer: *a person should look at this*. The account can be created and
hidden until a moderator sees it, or the name can wait in a queue, depending on the product. What
matters is that the filter does not pretend to know.

## Two axes, four presets

What becomes `review` and what becomes `refuse` depends on two properties of each entry, kept
apart on purpose:

- **severity**, what the word does when used as an insult: 4 for a slur aimed at a group, 3 for
  a derogatory group word, 2 for vulgar words, 1 for merely pejorative ones;
- **certainty**, whether it is really an insult here: clear; ambiguous (it collides with a name or
  a word, rarely or often); contextual (ordinary in another language); polysemous (its own language
  mostly uses it innocently).

A preset is a way of crossing them:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../figures/presets-dark.svg">
  <img alt="Verdicts of the four presets on eight example texts" src="../figures/presets-light.svg" width="100%">
</picture>

`standard` refuses clear hate and holds every collision. `relaxed` lets collisions through.
`strict` refuses rare collisions and holds profanity. `kids` refuses severity 2 and up. Any part
can be overridden per category, per severity threshold or per word. The full grid is in
[severity.md](../severity.md).

**The project's language** is the strongest single setting. `locale: 'es'` tells slurguard that
*negro* is the colour here, and wakes up the Spanish words that are only slurs in a Spanish
context.

## Before switching on: count the holds

A moderator queue that fills faster than people can empty it is worse than no filter. So the first
tool is for the day before launch:

```console
$ slurguard audit existing-usernames.txt
refuse  xX_r4ghead_Xx  (en.racist.13)
review  Van Dyke  (en.slur.01)
2 of 3 names would be refused or held
```

On the 233,614 names of the benchmark, standard holds 32 and refuses 4: at that rate, a million
names would give about 150 to look at. Your names are not the benchmark's, which is why `audit`
exists.

## The verdict never contains the word

A result carries an opaque id (`en.racist.13`), a category, a severity, a span and the disguises
seen through. It never carries the slur. That is deliberate: results end up in logs, dashboards,
moderation tools and support tickets, and none of those should become a place where the worst
words of 325 languages are displayed. `explain()` adds the listed term for the moderator who
needs it, and `--why` on the command line does the same.

## What to tell the person

`message(result, lang)` returns what to show the person who typed it, in six languages:

```text
This name is not available. Please choose another one.
```

It never says which word, which disguise, or how close the attempt was. A message that says
"contains a slur in position 3" is a tutorial: the next attempt moves the slur to position 4, or
swaps one letter. The code in the result (`HATE_DISGUISED`, `RESERVED`, `PERSONAL_DATA`...) is for
your logs and metrics, not for the user.

## Seeing someone probe

Someone who wants a slur as their name rarely succeeds at the first try. They try a spelling, get
refused, try another. `fingerprint(text)` gives every disguise of the same word the same key:

```js
guard.fingerprint('r4ghead') === guard.fingerprint('R.A.G.H.E.A.D')   // true
```

Count distinct spellings per account for the same fingerprint, and fifteen attempts in a minute
stand out even if the sixteenth gets through. The fingerprint is a hash and does not reveal the
text.

## A profile is more than one field

`checkFields({ username, display_name, bio })` judges each field in its own mode (names glued
together, text word by word) and also reads the name fields together, because a slur can be split
between a first and a last name. What only appears across fields is held, never refused: two
innocent names next to each other is the more likely story.

## Learning from moderators

Moderators' decisions are the best data a platform has, and most filters throw them away.
`learn(decisions)` reads them and proposes three lists: names your moderators keep letting through
(candidates for `allow`), texts they refused that slurguard allowed (candidates for `add`), and
entries whose verdicts they overturn most. It never applies anything: a moderator having a bad day
should not rewrite the filter.

## What slurguard leaves to you

It does not store anything, call any network service, or keep any memory between checks. Rate
limits, queues, appeals, bans and the decision of what `review` means in your product are yours.
A filter is the first line; the people who moderate are the rest of it.

## Read next

- [The Scunthorpe problem, measured](scunthorpe.md): why holding beats refusing.
- [Anatomy of a disguise](disguises.md): what the fingerprint sees through.
- [Threat model](../threat-model.md): who slurguard is up against.
