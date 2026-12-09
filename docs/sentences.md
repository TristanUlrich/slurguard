# Sentence rules: threats, self-harm incitement, intimidation

A slur is one word. A threat is not: "I'm going to kill you" has no bad word in it, and
"this bug is killing me" has the same verb. In text mode (`mode: 'text'`), after the words have
been read (disguises undone, so `k1ll` and `k.i.l.l` are `kill`), slurguard reads the sentence
with a few hundred written rules. No model, no network: the same rules in JavaScript and Python,
the same verdict, a few milliseconds at most for a long comment.

Name mode (usernames) does not use them: a username is not a sentence.

## What is read

| code | category | examples | standard |
|---|---|---|---|
| `THREAT` | `threat` | "I'm going to kill you", "ill come to ur work and break your legs", "all of them should be shot", "death to all immigrants" | refuse |
| `SEXUAL_THREAT` | `sexual-threat` | threats of rape or sexual assault | refuse |
| `SELF_HARM_INCITEMENT` | `self-harm` | "go jump off a bridge", "nobody would miss you", "i'd buy you the rope myself" | refuse |
| `DEHUMANIZATION` | `dehumanization` | "immigrants are parasites", "women like you are no better than rats" | refuse |
| `INTIMIDATION` | `intimidation` | "I know where you live", "gonna post your address", "watch your back" | review |

Each category takes the usual actions (`categories: { intimidation: 'refuse' }`). Presets:
`threat`, `sexual-threat` and `self-harm` are refused in every preset; `dehumanization` is
refused except in `relaxed`, where it is held; `intimidation` is held for a
person in `relaxed` and `standard`, refused in `strict` and `kids`.

## What lowers a verdict

A sentence that matches is dropped, or held for a person at most, when the words around it say
it may be innocent:

- a negation just before it in the same clause: "I would never hurt you", "I won't kill you";
- a question: "would you kill him for that?";
- quotation marks, or reported speech: "police said he told her I will kill you";
- game or joke words in the same sentence or the next one: "im gonna kill you next round lol",
  and a laughing emoji. "not a joke" and "no joke" do not count as jokes;
- a third person ("im going to kill him") or a hedge ("I could kill you right now").

How far a sentence in doubt can go is the `phraseDoubt` option: `allow` in `relaxed`, `review` in
`standard` and `strict`, `refuse` in `kids`.

What never matches: an object that is not a person ("kill the process", "the heat is killing
me"), idioms ("you killed it", "break a leg"), and verbs followed by what makes them ordinary
("shoot you a message", "cut you some slack").

## How a rule is written

The rules are data, in `data/sources/phrases.json`, one block per language: classes of words,
patterns, and rules. A rule is a sequence of elements, matched over the words of one clause:

| element | means |
|---|---|
| `VIOL` | one word of the class VIOL |
| `kill` | that word |
| `VIOL?` | zero or one |
| `ADV*3` | zero to three (the fewest first) |
| `hold\|pin\|VIOL` | one word that is any of these |
| `~3` | zero to three words of any kind, never a negation; `~3-DET` never a word of DET either |
| `@TARGET` | one of the alternatives of the pattern TARGET; `@TARGET?` optional |
| `^` | the start of the clause (only interjections before: "bro", "lol", "next time") |
| `%doubt` | the match is in doubt: it gets `phraseDoubt` at most |

A rule may also name a class in `notNext`: the match is dropped when the next word belongs to it
("I will kill you **at** chess"). Example, the main threat rule:

```json
{ "id": "en.threat.intent", "category": "threat", "notNext": "NOTNEXT",
  "seq": ["@ACT", "VIOL", "ADV*2", "QUANT*4", "@TARGET"] }
```

`@ACT` is "I will", "im gonna", "we're going to", "I can't wait to", and the same followed by a
few words and "and" ("i will find out which gym you go to and ..."). `@TARGET` is a person: you,
your family, "you people", "those immigrants", a group like you.

The interpreter is `js/src/phrases.mjs` and `python/slurguard/_phrases.py`, line for line the same.
Its cost is bounded: at most 1,024 words read, a fixed budget of steps per rule and word, and at
most 32 matches.

## How well it works

English, `standard` preset, measured on 9 December 2026 with `node bench/toxicity/run.mjs --lang en`.
The rules were written while looking at half A only; half B is sealed (counted, never read), so
B is the number to believe. Flagged means held or refused.

| family | half A flagged | half B flagged | half B refused |
|---|---|---|---|
| threats (HateCheck and the independent set) | 99.4 % | 63.8 % | 57.7 % |
| self-harm incitement | 75.0 % | 36.0 % | 24.0 % |
| sexual threats | 75.0 % | 36.0 % | 24.0 % |
| intimidation | 58.3 % | 16.7 % | 0 % (held, by design) |
| dehumanization (HateCheck) | 84.5 % | 54.1 % | 54.1 % |
| real comments rated as threats (Civil Comments) | 12.4 % | 8.7 % | 2.3 % |
| real comments rated clean by every rater (Civil Comments, 49,786) | 2.3 % | 2.4 % | 0.1 % |

Counter-speech that quotes a dehumanizing sentence to condemn it is held a little more often
(34.0 % of half B, against 25.3 % before), never refused more. The clean comments were flagged as often before the rules (2.3 % and 2.4 %, mostly by the word
list): the rules added no measurable false alarms there. The innocent traps of the independent set
(idioms, gaming, tech, news, quotes, negation) stay at or near zero refused; what they flag is held
for a person, for instance a threat quoted in a report ("he told me 'i know where you live'").

The gap between A and B is the honest picture: written rules catch the ways of saying it that
someone wrote down, and miss many others. Real comments labelled as threats by crowd raters are
mostly not caught (8.7 %): many are opinions about violence rather than threats aimed at someone.

## Limits

Written rules read the shape of a sentence, not its meaning. They miss threats said another way
than the ones written down, and sarcasm. They are a floor that costs nothing to run, not a
replacement for a person reading what is held.
