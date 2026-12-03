# ChainTrust-Bench

> A smart-contract security benchmark that scores detectors per vulnerability class,
> so a tool's weaknesses are visible instead of averaged away — and that scores them
> on known-good code too, so a false-positive rate actually exists.

**Repository:** `1.0-Secure-Ai-Agent-Infrastructure` &middot; **Pillar:** Secure Digital Infrastructure

## Status

Working code with a runnable demo and **42 tests**. The benchmark runs on a real,
third-party-annotated corpus, and every figure quoted anywhere in this project traces
back to a committed results file.

Two corpora are maintained, and they are never mixed:

| Corpus | What it is | Where results land |
|---|---|---|
| **Real** | 121 vulnerable contracts from the [SmartBugs curated dataset](https://github.com/smartbugs/smartbugs-curated), annotated by its own authors, plus 20 negative controls from [OpenZeppelin Contracts](https://github.com/OpenZeppelin/openzeppelin-contracts) `v5.0.2` | `results/latest-real.json` |
| **Authored** | A small hand-written seed + hard tier, single-issue by design, kept to unit-test the scorer | `results/latest.json` |

Nothing from the authored corpus is reported as a measured result.

## The headline result

On the real corpus, both heuristic detectors raise false alarms on **9 of 20**
pieces of audited OpenZeppelin library code — a false-positive rate of **0.450** on
code the ecosystem depends on:

| Detector | Macro P | Macro R | Macro F1 | FP rate on known-good code |
|---|---|---|---|---|
| pattern-baseline | 0.353 | 0.368 | **0.273** | **0.450** |
| keyword-floor | 0.280 | 0.479 | 0.266 | 0.450 |
| null (reports nothing) | 0.000 | 0.000 | 0.000 | 0.000 |

Each misfire has a specific cause. `pattern-baseline` reports `integer_overflow` on
`Math`, `ECDSA`, `Nonces`, `SafeERC20`, `ERC20` and `ERC721`, the six controls that
contain an `unchecked { }` block. It reports `missing_access_control` on `Address`,
`ERC20`, `ERC721` and `VestingWallet` because its pattern matches a local variable or
comparison named `owner`, or a read of `address(this).balance`, with no guard it
recognises. `keyword-floor` reports both `reentrancy` and `unchecked_call` on
`Address.sol`, a library that checks low-level call return values, and four
separate classes on `TimelockController`.

### What the aggregate hides

The same two runs, by class, ordered by how many cases each class has rather than
alphabetically, because the ordering is the point:

| Class | Cases | `pattern-baseline` P / R / **F1** | `keyword-floor` P / R / **F1** |
|---|---|---|---|
| `unchecked_call` | 52 | 0.857 / 0.462 / **0.600** | 0.643 / 0.173 / **0.273** |
| `reentrancy` | 31 | 0.000 / 0.000 / **0.000** | 0.000 / 0.000 / **0.000** |
| `integer_overflow` | 15 | 0.125 / 0.333 / **0.182** | 0.103 / 0.267 / **0.148** |
| `missing_access_control` | 12 | 0.138 / 0.333 / **0.195** | 0.151 / 0.417 / **0.222** |
| `timestamp_dependence` | 5 | 0.100 / 0.200 / **0.133** | 0.143 / 1.000 / **0.250** |
| `unprotected_selfdestruct` | 4 | 1.000 / 0.250 / **0.400** | 0.667 / 0.500 / **0.571** |
| `tx_origin_auth` | 2 | 0.250 / 1.000 / **0.400** | 0.250 / 1.000 / **0.400** |
| **macro-average** | 121 | **0.273** | **0.266** |

**Reentrancy is the second-largest class in the corpus, 31 cases, and both detectors
score zero on all of it.** Nothing in the macro figure says so. `tx_origin_auth` has
two cases and an F1 of 0.400, and the macro average weights those two cases exactly
as heavily as the thirty-one — each class contributes one seventh, whatever its size
and whatever is at stake in it.

That is what 0.273 is an average of: one class the detector handles, one class it
cannot see at all, and five in between. A reader given only the aggregate would
reasonably conclude the detector is weak everywhere, which is the wrong conclusion
and would lead to the wrong fix.

This table is why the leaderboard above is not the result. It is the entry point to
the result.

### Where the false alarms sit

A single rate over all twenty files cannot say whether the alarms land on code that
merely *looks* risky. The equal per-file rate stays the headline, and the controls
are also reported by group:

| Group | n | Meaning |
|---|---|---|
| `adversarial` | 5 | guarded code that a named rule was expected to fire on |
| `guarded` | 10 | implements the safe form of a scored class; no rule predicted |
| `unrelated` | 5 | selected by the file's purpose, which is none of the seven classes |

**The split is exploratory.** The twenty files were added on 2026-11-03. The group
field was added on 2026-12-01, after the detectors had been run and the per-file
alerts published (2026-11-21). The notes that single out the five `adversarial`
files date from 2026-11-03, although the one for `Initializable` said only that a
rule "may" fire. The line between `guarded` and `unrelated` was drawn afterwards.
The original selection note also said that every control exercises at least one
of the seven classes in guarded form, which does not fit an `unrelated` group.

| Detector | Headline | `adversarial` | `guarded` | Both guarded groups | `unrelated` |
|---|---|---|---|---|---|
| pattern-baseline | 9/20 (0.450) | 3/5 (0.600) | 3/10 (0.300) | 6/15 (0.400) | 3/5 (0.600) |
| keyword-floor | 9/20 (0.450) | 3/5 (0.600) | 4/10 (0.400) | 7/15 (0.467) | 2/5 (0.400) |

**As labelled, the alarms do not clearly concentrate on risky-looking code**: the
unrelated rate is higher for `pattern-baseline` and slightly lower for
`keyword-floor`.

The result depends on how three files are labelled. Six of the nine files that
`pattern-baseline` flags are flagged for `integer_overflow`, and that rule fires on
`unchecked { }`, which in Solidity `^0.8` does switch the compiler's overflow check
off. Three of the six (`ERC20`, `Nonces`, `ECDSA`) are labelled `unrelated` by
purpose, yet they contain the construct the rule looks for. Counting them as
guarded reverses the direction for `pattern-baseline` and widens the gap for
`keyword-floor`:

| Labelling | Both guarded groups | `unrelated` |
|---|---|---|
| by the file's purpose (as published) | pattern 6/15, keyword 7/15 | pattern 3/5, keyword 2/5 |
| the three files counted as guarded | 9/18 for both | 0/2 for both |

These six alerts respond to a real construct, so they are not a broken rule. They
are treated as false positives because, in these audited files, overflow is either
prevented or handled deliberately. An earlier version of this page said that the
compiler reverts on overflow, as if the alerts could not be correct. That was wrong
for code inside `unchecked { }`.

Setting aside all `integer_overflow` alerts leaves 5 of 20 for both detectors:
3/5 `adversarial`, 1/10 `guarded`, 1/5 `unrelated`. This was also computed after
the results were known and does not establish a concentration. Firing on an
`adversarial` file is not the same as firing for the predicted reason either: of
the three that `pattern-baseline` flags, only `TimelockController` draws a
predicted class. `Address` and `VestingWallet` are flagged for
`missing_access_control` instead.

No weighting across groups is applied. The per-file, per-class alerts are published
in `false_positives_on_safe`, so any other grouping can be checked without rerunning
anything. With denominators this small, the group rates are descriptive only.

**Why the negative controls matter.** Before they existed, the corpus was 121
vulnerable contracts and nothing else, so `false_positive_rate_on_safe` read 0.0
for every detector. That looked like "nobody misfires" and meant "nobody was
asked". Adding true negatives also moved the headline macro-F1 from 0.281 to
0.273, because false positives on clean code now count against precision. The
per-tier figure for the SmartBugs tier alone is unchanged at 0.281, and both are
reported.

### What the negative-control label does and does not assert

These 20 files are audited, released and widely deployed, and a detector firing one
of this benchmark's seven classes on them is almost certainly wrong. That is the
claim. It is **not** a claim of formal verification, and not a claim that the files
contain no bug of any kind. The label is "known-good with respect to this
benchmark's seven classes" — the property a false-positive rate needs, and the only
one claimed. The tier is reported separately throughout, so a reader can discount it
or score the tiers apart.

## Quick start

```bash
pip install -r requirements.txt
python -m pytest tests/ -q     # 42 tests (1 needs the fetched corpus)

python -m data.fetch           # pulls SmartBugs + the OpenZeppelin controls
python -m src.demo --real      # scores on the real corpus -> results/latest-real.json
python -m src.demo             # scores on the authored corpus -> results/latest.json
```

`python -m data.fetch --list` prints every URL it will touch and the category
mapping it applies. `--verify` re-hashes everything already cached. `--no-benign`
skips the negative controls, which is supported but leaves the false-positive rate
unmeasurable.

## Layout

```
README.md
data/
  |-- README.md
  |-- benigncorpus.py      # OpenZeppelin negative controls
  |-- corpus/seed.jsonl    # authored seed cases
  |-- datakit.py           # fetch, hash, manifest
  |-- fetch.py             # builds data/real-corpus.jsonl
  |-- manifests/
  |-- solcorpus.py         # SmartBugs -> benchmark class mapping
docs/
  |-- DATA.md
  |-- METHOD.md
requirements.txt
results/
  |-- README.md
  |-- latest.json          # authored corpus
  |-- latest-real.json     # real corpus
src/
  |-- corpus.py            # Case, CLASSES, load_corpus, corpus_stats
  |-- demo.py
  |-- detectors.py         # pattern-baseline, keyword-floor, null
  |-- scoring.py           # per-class scores, macro-average, FP rate on safe
  |-- site.py / sitekit.py
tests/
  |-- test_benign_corpus.py
  |-- test_data_layer.py
  |-- test_detectors.py
website/
  |-- index.html           # regenerated from results on every demo run
```

## How a detector plugs in

A detector is any callable that takes Solidity source and returns the set of
vulnerability classes it believes are present. That is the entire contract, which is
what lets a rule-based scanner and an LLM auditing agent be scored by the same
harness on the same cases. See `3-llm-audit-agent/`, which is scored here.

Scores are macro-averaged across classes rather than micro-averaged: a corpus is
never balanced, and a micro-average lets a detector look strong by being good at
whichever class happens to be most common.

## The website

`website/` has no build step and is regenerated from the results file on every
`python -m src.demo`, so the figures on the site and the figures the code produces
cannot drift apart. Do not edit numbers on the page by hand.

```bash
cp -r website/ ../my-2-chaintrust-bench-site && cd ../my-2-chaintrust-bench-site
git init && git add -A && git commit -m "site"
vercel deploy --prod
```

## What this benchmark does not establish

- **No language model has been scored on the full corpus.** Only the rule-based and
  symbolic detectors above have. A real-model pass over 121 contracts is slow on CPU
  and has not been run; no claim is made about what it would show.
- **No adoption, DOI, release or external user exists.** Earlier claims of a
  1.2-million-transaction corpus and two fintech adopters are not evidenced in this
  repository and must not be cited to it.
- **The control groups are an author's judgement, made after results existed.** The
  `adversarial` / `guarded` / `unrelated` field was added on 2026-12-01, and the
  `guarded` / `unrelated` line changes the result. A different reader could draw it
  differently. The per-file alerts are published so that any other grouping can be
  applied to the same results.
- **Twenty negative controls is a floor, not a survey.** The 0.450 false-positive
  rate is measured against this specific set of audited files; a larger or differently
  chosen control set would move it.
- The 17 authored seed cases exist to unit-test the scorer. They are not part of any
  reported score.
