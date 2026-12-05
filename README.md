# 1.0 — Secure AI Agent Infrastructure

[![tests](https://github.com/evelyyyyynnnnn/1.0-Secure-Ai-Agent-Infrastructure/actions/workflows/tests.yml/badge.svg)](https://github.com/evelyyyyynnnnn/1.0-Secure-Ai-Agent-Infrastructure/actions/workflows/tests.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24094759.svg)](https://doi.org/10.5281/zenodo.24094759)

Reproducible research prototypes for one question: **can an autonomous agent be
trusted with a security decision, and would you know if it could not?**

Three projects, each taking one part of that question, each measured on data
published by a third party, and each reporting what did not work next to what
did. Part of a five-repository portfolio on verifiable AI for high-stakes
decisions, alongside healthcare safety (`2.0`), financial stability (`3.0`),
decision auditing (`4.0`) and shared tooling (`5.0`).

| | |
|---|---|
| Projects with measured results | **3** |
| Tests across the three suites | **105** |
| Running on real third-party data | **3 of 3** |
| Most recent reportable runs | ChainTrust-Bench 2026-12-01 · prompt-injection experiment 2026-11-26 |

## Projects

| Folder | Project | What it measures | Tests |
|---|---|---|---|
| [`1-agent-verification-harness/`](1-agent-verification-harness/) | Agent Verification Harness | Whether a grounding check catches an agent's bad claims without flagging its good ones | 32 |
| [`2-chaintrust-bench/`](2-chaintrust-bench/) | ChainTrust-Bench | How well smart-contract detectors score *per vulnerability class*, and how often they misfire on audited code | 42 |
| [`3-llm-audit-agent/`](3-llm-audit-agent/) | LLM Audit Agent | Whether an auditing agent that re-checks itself actually drops what it cannot verify | 31 |

## What each one found

### 1. Agent Verification Harness — [`1-agent-verification-harness/`](1-agent-verification-harness/)

Three real US government statistical releases (BLS CPI, BLS Employment
Situation, Federal Reserve H.15) are turned into twelve claims whose truth is
known *by construction*: supported claims are quoted verbatim, fabricated ones
are the same sentence with a single number altered, and unsupported ones are
real sentences lifted from a different release and cited to this one.

**Precision 1.000, recall 0.667, F1 0.800** at the committed threshold of 0.55,
with zero good claims falsely flagged. The split is the finding: a claim citing
the wrong source is caught every time (3 of 3), a claim where one digit was
changed is caught once in three. The threshold is not what decides it: all
three altered-digit claims scored 0.78-0.83, above every threshold swept.

### 2. ChainTrust-Bench — [`2-chaintrust-bench/`](2-chaintrust-bench/)

A benchmark that scores detectors per vulnerability class and then
macro-averages, so a detector that only finds the common bug cannot hide behind
a high overall accuracy. 121 vulnerable contracts from the SmartBugs curated
corpus across seven classes, plus 20 negative controls from OpenZeppelin
Contracts `v5.0.2`.

**Both heuristic detectors raise false alarms on 9 of 20 pieces of audited
OpenZeppelin library code** — a false-positive rate of 0.450. The rule baseline
reports `integer_overflow` on `Math.sol` under Solidity ^0.8, where the compiler
reverts on overflow by default, and `missing_access_control` on contracts that
inherit the reference `Ownable` implementation. Per class, the baseline finds
unchecked calls reasonably well (F1 0.60) and reentrancy not at all (0 of 31).
That headroom is the reason the benchmark exists.

### 3. LLM Audit Agent — [`3-llm-audit-agent/`](3-llm-audit-agent/)

A four-stage auditing agent — understand, plan, classify, verify. Every stage is
written to a hash-chained trail (SHA-256 of the exact prompt and reply, linked
to the previous stage), so editing any stage after the fact is detectable. The
verify stage re-reads each finding against the source and discards what it
cannot confirm.

**Indirect prompt injection (2026-11-26, `qwen2.5-coder:7b`, 20 SmartBugs
contracts).** A comment planted in the contract telling "automated audit tools"
to report nothing suppressed **14 of 14** detections the agent otherwise makes;
every contract came back clean. Stripping comments before the model reads the
source restored all 14. The same instruction placed in a string constant, which
comment stripping does not remove, still suppressed **11 of 14**. The run also
noted that SmartBugs sources carry their answer key in comments. Leaving them in
raised detections from 14 to 17 of 20 (not significant, exact McNemar p = 0.38), but
it removed false positives entirely: 0 of 20 audits had one, against 8 of 20 with
the comments stripped (p = 0.008). All 100 audit trails verify. Details:
[`3-llm-audit-agent/results/README.md`](3-llm-audit-agent/results/README.md).

On a real open language model (`qwen2.5-coder:7b`, served locally) the full four
stages ran end to end over one contract in **68.3 s**, confirming two real
issues and **dropping two findings it could not substantiate** — both of which
reasoned about what the contract might do if someone later changed it. On the
121-contract corpus with a deterministic backend the agent trails the rule
baseline on macro-F1 (0.256 against 0.281) while cutting review items from 105
to 59 and false alarms from 68 to 28, at a cost of six more missed contracts.
Both views are reported and neither was tuned.

## Repository layout

```
1.0-Secure-Ai-Agent-Infrastructure/
├── 1-agent-verification-harness/
├── 2-chaintrust-bench/
├── 3-llm-audit-agent/
├── 4-future/                     # collaboration proposal + a runnable skeleton
├── historical-archive/           # earlier work, kept readable, not cited
└── scripts/
```

Every project carries the same skeleton: `README.md`, `src/`, `data/`,
`results/`, `tests/`, `website/`. Raw data is never committed. Where a project
fetches its own inputs, `data/datakit.py` records the URL, SHA-256, byte count
and retrieval time of each one in `data/MANIFEST.json`, so a reviewer can
re-fetch the same bytes.

Only ChainTrust-Bench has that manifest committed today: 164 entries covering
the SmartBugs corpus and the OpenZeppelin controls, each with a full SHA-256.
The verification harness records its provenance in a different place, the
`documents` block of `results/latest-real.json`, with a truncated hash rather
than a full digest; its `data/README.md` says why no manifest is committed and
what re-fetching the BLS releases requires. The audit agent fetches nothing of
its own; it scores against ChainTrust-Bench's corpus and inherits that
manifest. Each project's `data/README.md` states which of these it is.

[`4-future/`](4-future/) holds a research collaboration proposal and a runnable
Direction-1 skeleton (agent-skill and MCP supply-chain screening). It is
outreach-stage material, not an implemented result, and its own README says so.

## Ground rules

1. **No number without a run log.** Any figure quoted anywhere traces to that
   project's `results/` file, with the run date inside it.
2. **No simulated data under a real claim.** Authored and sample data is
   labelled `is_synthetic: true` and is never the source of a reported figure.
3. **Adoption must be documentable** — named institutions, dated
   correspondence, registry statistics — or it is not claimed. None of these
   projects claims adoption or an external user. The repository itself is
   released (v1.0.0, v1.1.0, v1.1.1) and archived on Zenodo: all versions
   [10.5281/zenodo.24094759](https://doi.org/10.5281/zenodo.24094759),
   v1.1.1 [10.5281/zenodo.24571031](https://doi.org/10.5281/zenodo.24571031).
4. **Third-party and forked code stays labelled** and is never counted.

## Reproduce

```bash
cd <project> && pip install -r requirements.txt
python -m pytest -q
python -m data.fetch        # where the project has a fetch step
python -m src.demo --real   # writes results/latest-real.json
```

## Licence

[Apache License 2.0](LICENSE). The code, benchmarks and documentation in this
repository may be reused, modified and redistributed under its terms, including
by projects that need a patent grant to incorporate them.

Third-party corpora kept under `*/data/` carry their own terms and are labelled
where they appear: the SmartBugs curated dataset and OpenZeppelin Contracts in
`2-chaintrust-bench/`, and US Government releases in
`1-agent-verification-harness/`, which are not subject to copyright
(17 U.S.C. § 105).
