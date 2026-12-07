# The Scunthorpe problem, measured

*Part of the [slurguard articles](README.md). Numbers from the benchmark of 7 December 2026
(`sh bench/run.sh`, report in [bench/results/report.md](../../bench/results/report.md)).*

In 1996 AOL refused accounts to the people of Scunthorpe, a town in North Lincolnshire, because
four letters inside the name spell a word its filter blocked. The story became the name of a whole
class of bug. Thirty years on, the filters most downloaded from npm and PyPI still have it: on our
benchmark they refuse *Dickinson*, *Cummings*, *Cox*, *Wang* and *Laura*.

This article is about that failure: how often it happens, why it keeps happening, and what
slurguard does so that it refuses 4 real names out of 233,614 where other filters refuse between
62 and 1,440.

## How often it happens

The benchmark runs every filter over five public lists, taken whole so that nobody could pick the
cases a filter wins:

| list | source | size |
|---|---|---|
| US surnames | 2000 US Census, names borne by 100 people or more | 151,671 |
| French first names | INSEE, births since 1900 | 36,963 |
| world surnames | 75 countries, own script and romanised | 3,145 |
| world first names | 106 countries | 2,660 |
| towns | GeoNames, every town above 15,000 people | 39,175 |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../figures/benchmark-dark.svg">
  <img alt="For each filter, real names and places refused or held (left) and disguised HateCheck slurs stopped (right): slurguard 4 refused and 32 held, 33 %; other filters from 62 to 1,440 names, and at most 21 % of disguised slurs" src="../figures/benchmark-light.svg" width="100%">
</picture>

A name is "refused" when the filter's answer is a block. For slurguard the bar has two parts:
4 names refused, and 32 more *held for a person* (the `review` verdict), which in practice means a
moderator sees the account before it goes live. We count both. Holding *Coon* or *Dyke* for a
moderator is a cost, a smaller one than refusing them, and we do not want to hide it.

Two things the totals do not show:

- **The rate climbs with languages.** glin-profanity refuses 39 names with its default English
  list and 930 with its 24 languages switched on. @2toad/profanity goes from 73 to 1,440. Every
  language added to a naive list brings its short words, and short words are inside everyone's
  name.
- **Identity is hit hardest.** On 720 usernames that state an identity with pride (`proud_gay`,
  `juive_et_fiere`, `deaf4life`, `TheBlackDad`), better_profanity refuses 84, namespace-guard 60,
  the LDNOOBW list 60. slurguard refuses none. This matches what research on toxicity models found
  first (Dixon et al., 2018): the words a group uses to name itself get flagged, so the people a
  filter claims to protect are the ones it refuses.

## Why it keeps happening

A word list applied to raw text has three ways to match, and each one fails differently:

1. **Inside words** (substring). Catches `xXslurXx`, refuses Scunthorpe. Most of the 1,440.
2. **Whole words only**. Lets Scunthorpe through, misses every slur glued into a username,
   which is how usernames are written.
3. **Whole words after removing separators and digits**. The usual compromise. It glues
   `Van Dyke` into one word and still refuses short words that are names in some language.

The deeper reason is that a list says which words are offensive and never where the same letters
are innocent. *Negro* is a slur in English and the colour black in Spanish and Portuguese. *Kys*
is an abbreviation and a surname. *Gin* is a drink. A list cannot hold that knowledge, so the
filter guesses, and it guesses against the person.

## What slurguard does instead

**Each entry knows where it is innocent.** The vocabulary was built by comparing every slur against
every ordinary word of every language in Wiktionary, then against 670,742 real names, places and
dictionary words that the benchmark never uses (so the benchmark stays a test, not a training
set). What came out is written on the entry: the languages where it is ordinary
(`ordinary_in`), the names it collides with (`collides_with`), the real words that contain it.

```console
$ slurguard find n3gr0
[{"id":"es.racist.02","lang":"es","category":"racism","severity":3,"match":"word",
  "ambiguous":"low","ordinary_in":["es","pt"],
  "collides_with":"\"black\" in Spanish and Portuguese; the surname Negro; Rio Negro, Monte Negro"}]
```

**Matching inside words is the exception.** Only long, unambiguous slurs are sought inside other
words: five letters or more for the hand-written core, seven for the bulk vocabulary. Each one
carries its own list of real words that contain it (*Scunthorpe*, *Niger*), and each exception
excuses only itself. Everything else must be a whole word.

**Doubt goes to a person.** When an entry collides with a real name or an ordinary word somewhere,
the standard preset never refuses it: the verdict is `review`. Declaring the project's language
(`locale: 'es'`) settles some of those cases: in a Spanish-speaking project, *negro* is the colour
and passes.

**A person's decision becomes a rule.** When a collision is found (by the benchmark, by the
false-positive finder, by a user report), it is written down in `data/collisions-names.json` or
`data/ordinary-words.json` with the reason, and it covers the word's inflected forms too. During
the outside critique of December 2026, a hunt over 2.45 million innocent texts found names such as
*Tenzing Norgay* and *Mohammed Ismail* held or refused; they now pass, and they are tests.

**Things it refuses to do, because they cost names.** Each of these was measured and left off by
default:

| reading | disguises it would catch | what it costs on the benchmark |
|---|---|---|
| a sound key (`bigga` as a respelling) | 21 more | 218 more real surnames held (Schwartz, House, Peter) |
| forgiving one wrong letter on any entry | the typo family | about 750 more real surnames held |
| reading short words backwards | backwards slurs | real surnames spell slurs backwards (Haggin, Gaff) |

Forgiving one wrong letter is now the **wide reading** of `strict` and `kids`, restricted to the
slurs that are certain (not a collision, not a slur only in another language, not the bulk
Wiktionary vocabulary): there it costs 40 real names held instead of about 750, and it only ever
holds, never refuses.

## What is left

The 4 names still refused in the standard preset are rare: three surnames and first names, one
town in India. Each is, letter for letter, an unambiguous entry of the list, or
contains a long one (an Italian surname that contains an Italian slur). We do not patch them one
by one: the benchmark lists are never used to tune the vocabulary, or they would stop measuring
anything. They get fixed when the rule that produced them is fixed, or when someone outside the
benchmark reports the same name.

The 32 held are names like *Coon* and *Dyke*, surnames and slurs at once, where no rule at the
level of the string can be right for everyone. And the neutral phrases of HateCheck (sentences
that name a group without hate, or quote a slur to condemn it) are held 200 times out of 3,847 in
standard and refused 5 times: a sentence condemning a slur by naming it looks, to a reader of
strings, like a sentence using it.

Before switching slurguard on for a community that already exists, run it over the names you have:

```console
$ slurguard audit existing-usernames.txt
```

and report every innocent name it refuses. That is the bug we care about most.

## Read next

- [Anatomy of a disguise](disguises.md): the other half of the problem, catching what is hidden.
- [How the benchmark is built](benchmark.md): where these numbers come from, and their limits.
- [A slur list for 325 languages](vocabulary.md): how the collisions were found.
