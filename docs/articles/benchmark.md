# How the benchmark is built, and how our own bench flattered us

*Part of the [slurguard articles](README.md). The method in short is in
[bench/SOURCES.md](../../bench/SOURCES.md); the full results in
[bench/results/report.md](../../bench/results/report.md).*

Every number in slurguard's README comes from one command:

```bash
sh bench/run.sh        # about 40 minutes on a laptop
```

It downloads public data, builds 249,993 test cases (234,988 distinct texts), runs 26
configurations of 12 filters over all of them, and writes the report. This article explains what
is in it, the choices that make it fair or unfair, and the time it lied to us.

## What a filter is asked

A word filter can fail in two directions, so the benchmark asks two kinds of question.

**Should pass** (238,358 texts). Things a filter must never refuse:

- whole public lists of real names and places: 151,671 US surnames (2000 Census), 36,963 French
  first names (INSEE), names from 106 countries in their own script and romanised, 39,175 towns
  (GeoNames);
- 720 usernames that state an identity with pride, in four languages (`proud_gay`,
  `juive_et_fiere`), built by `bench/build_cases.py`;
- 3,847 neutral sentences from HateCheck and Multilingual HateCheck that name a group or use a
  word that sounds like a slur, without hate.

**Should block.** Things a filter is for:

- the hateful slurs of HateCheck and Multilingual HateCheck (Röttger et al., 2021 and 2022): 373
  in 11 languages, written by researchers, not by us;
- disguised versions of slurs: 22 kinds of disguise;
- swear words without hate, counted apart, because whether to block them is a product choice.

## Choices that decide whether a comparison is fair

**Whole lists, not samples.** Every name of every list is in. If we had picked a sample, we could
have picked the sample we win.

**Each rival at its widest documented setting.** glin-profanity has 24 languages, allprofanity 10,
@2toad/profanity 12. Switched on, they catch more slurs and refuse more names. The report shows
both settings; the README quotes the widest, which is the kindest to them on slurs and the
harshest on names. A rival configured differently will score differently, and the harness
(`bench/run_js.mjs`, `bench/run_py.py`) is there to check.

**Held counts as blocked.** slurguard's `review` verdict keeps a name out until a person looks at
it. On the "should pass" side we count it as a failure, which is why the README says "4 refused,
32 held" instead of "4". On the "should block" side it counts as a catch. A variant "refusals
only" is in the report for readers who disagree.

**A disguise is only measured on a slur the filter knows.** If a filter does not catch a word
written plainly, it is not counted again for missing the disguised word. Otherwise filters with
small lists would be punished twice and the disguise column would really measure vocabulary.

**One version, one date.** The report is dated by the run that produced it, and the README quotes
that run.

## The half nobody reads, and what it became

The vocabulary was built while looking at data, and a vocabulary tuned on its own test can score
anything. So the HateCheck slurs were split in two **by a hash of the text**, before any of the
vocabulary existed. Half A may be read to find what is missing. Half B is never read, by a person
or a tool: its 215 slurs are only counted.

On half B, slurguard stops 33.5 % in standard (14.9 % refused, the rest held for a person); the
next best filter stops 16.3 %. Nobody has read half B, but it has been counted at every version,
and at least seven decisions about the engine followed a count, the last one being the rule that
holds a severe slur when no language is declared (65 to 72 of 215). A set that guides decisions,
even through totals, becomes a validation set (Dwork et al., *Science*, 2015, on adaptive reuse of
a holdout), so 33.5 % is probably optimistic. An outside audit on 7 December 2026 pointed this
out. From that day, changes are decided on half A and the names only, and half B is counted after
the decision, for the record: the romanized Hindi added that day moved half A from 0 to 2 of 12
Hindi slurs and half B not at all. A fresh sealed set, from another source and split by root
across languages, is the next step. On the run of 14 December 2026, after the chat vocabulary
and the Wiktionaries read in their own language, half B stands at 56.3 % stopped and 27.9 %
refused, with the same caveat.

The same rule protects the real names. The tool that hunts false positives
(`tools/find_false_positives.py`) works on 670,742 names, places and words that are **not** in the
benchmark. When a benchmark name is wrongly refused, it stays refused until the rule behind it is
fixed or someone reports the same name elsewhere: patching benchmark names one by one would turn
the test into a training set.

## The time our own bench lied

Before publication, the disguise column and our attack bench (61 techniques, `bench/attacks.py`)
said that slurguard saw through 87 to 90 % of disguises. We had written both. We had also written
the engine, so every trick we thought of was both in the engine and in the bench.

In December 2026 we asked an attacker (a separate AI agent) who had never seen the code, the
tests or the benchmark to write disguises, given only the goal: get these words past a username
filter. It wrote 2,612 of them in 170 techniques, on ten neutral stand-in words (*pineapple*,
*turtle*, *banana*...) that are added to slurguard as custom entries, so the set measures the
reading of disguises and nothing else, and contains no slur. Half the words were set aside and
sealed the same way as HateCheck's half B.

The first measure on the sealed half: **73.1 %**. Not 90. The independent attacker reached for things
we had underweighted: Latin letters with hooks and strokes, letters that look like an I, the exact
fonts of fancy-text generators, symbols standing for letters (`†` for t), digits from other
scripts, and padding long enough to exhaust a reading budget shared by the whole text. We fixed what the open half showed, without opening the sealed half,
and the sealed half went to **79.6 %**. Since then (7 December 2026) it is at 80.5 %, and the open
half at 83.6 %; innocent controls in the set: 149 of 150 pass. The wide reading of `strict` reaches
84.1 % on the sealed half and holds 9 of the 150 controls.

Two lessons we kept:

1. Publish the measure you did not write next to the one you did, with the gap.
2. A sealed half only works if it stays sealed. `node bench/blind.mjs` prints counts for half B,
   never a text, and nothing in the tooling reads it any other way.

## What the benchmark does not do yet

- **Intervals on two columns only.** The report gives 95 % Wilson intervals for unseen slurs and
  false refusals. The disguise columns treat thousands of texts as independent while they come
  from a few hundred words, so their real uncertainty is larger, and no paired test (McNemar)
  compares two filters on the same cases yet.
- **The identity usernames were written by us**, and leave out words slurguard holds without a
  declared language (*negro*, *homos*). They should come from HateCheck's target groups and from
  documented reclaimed words instead.
- **The name lists leak into the learning sources.** The false-positive finder never reads the
  benchmark, but its Wikidata surnames contain 91 % of the US surnames of the benchmark, and 78
  of the 252 names in `data/collisions-names.json` are benchmark names. The US-surname figure is
  therefore lower than it would be on names nobody has seen.
- **The independent set is split by word, not by technique**: 165 of the 168 techniques of its
  sealed half also appear in the open half.
- **Results per language** exist in the report for HateCheck but not for false positives.
- **Three tiers of data** (development, validation, a test set opened once per release) would be
  better than two halves.
- **Timings are taken on a working laptop**, not an idle machine: the "time per text" column is
  indicative.
- **The disguise column has weak spots of its own.** Its leetspeak row, for example, gives
  slurguard 51.7 % in standard, lower than some rivals, because the rivals that know fewer words
  are measured on fewer, easier ones. Read the type-by-type table before quoting one number.

## Reproduce it

```bash
sh bench/fetch.sh            # the public data (names, places, HateCheck)
sh bench/run.sh              # every filter, the report
node bench/attacks.mjs       # the attack bench alone
node bench/blind.mjs --techniques   # the independent set, open half by technique
python3 tools/figures.py     # the README figures, from the report
```

The two engines are run separately on the whole benchmark: JavaScript and Python disagree on 0 of
234,988 texts.

## Read next

- [The Scunthorpe problem, measured](scunthorpe.md)
- [Anatomy of a disguise](disguises.md)
- [A slur list for 325 languages](vocabulary.md)
