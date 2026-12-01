"""Tests for the negative-control tier.

These pin the property the whole tier exists for: a case with no labels is
safe, a detector that fires on a safe case is counted as a false positive, and
the false-positive rate stops being a vacuous 0.0 once the denominator is
non-empty.

The download needs a network; the conversion and the scoring do not, and those
are where a mistake would be silent. A benign case that accidentally carried a
label would be scored as a missed vulnerability instead of a clean file, and
every precision figure in the leaderboard would move without anything failing.
"""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from data import benigncorpus
from src.corpus import Case, load_corpus
from src.scoring import evaluate

GUARDED = """pragma solidity ^0.8.20;
contract Guarded {
    address private _owner;
    constructor() { _owner = msg.sender; }
    modifier onlyOwner() { require(msg.sender == _owner, "not owner"); _; }
    function setOwner(address next) external onlyOwner { _owner = next; }
}
"""


def _read(_path):
    return GUARDED


def test_every_benign_case_is_unlabelled_and_therefore_safe():
    cases, stats = benigncorpus.to_cases(_read)
    assert stats["kept"] == len(benigncorpus.BENIGN_PATHS)
    assert cases, "the negative-control tier must not be empty"
    for raw in cases:
        assert raw["labels"] == [], f"{raw['cid']} carries a label"
        assert raw["lines"] == {}
        assert Case(**raw).is_safe()


def test_benign_cases_are_tagged_as_their_own_tier():
    cases, _ = benigncorpus.to_cases(_read)
    assert {c["tier"] for c in cases} == {"openzeppelin"}


def test_unreadable_sources_are_counted_not_silently_dropped():
    def missing(_path):
        raise OSError("not fetched")

    cases, stats = benigncorpus.to_cases(missing)
    assert cases == []
    assert stats["skipped_unreadable"] == len(benigncorpus.BENIGN_PATHS)
    assert stats["kept"] == 0


def test_sources_are_pinned_to_an_immutable_tag_not_a_branch():
    # A branch would let the corpus change under a recorded hash.
    assert benigncorpus.REF.startswith("v")
    for s in benigncorpus.sources():
        assert benigncorpus.REF in s.url
        assert s.url.startswith("https://raw.githubusercontent.com/")


def test_a_detector_that_stays_quiet_on_safe_code_scores_zero_false_positives():
    safe = [Case(cid="OZ-1", source=GUARDED, labels=[], tier="openzeppelin")]
    quiet = lambda _src: []  # noqa: E731
    quiet.name = "quiet"
    rep = evaluate(quiet, safe)
    assert rep.false_positive_rate_on_safe == 0.0


def test_a_detector_that_fires_on_safe_code_is_charged_a_false_positive():
    safe = [
        Case(cid="OZ-1", source=GUARDED, labels=[], tier="openzeppelin"),
        Case(cid="OZ-2", source=GUARDED, labels=[], tier="openzeppelin"),
    ]
    noisy = lambda _src: ["reentrancy"]  # noqa: E731
    noisy.name = "noisy"
    rep = evaluate(noisy, safe)
    assert rep.false_positive_rate_on_safe == 1.0

    half = [safe[0], Case(cid="SB-1", source=GUARDED, labels=["reentrancy"])]
    rep2 = evaluate(noisy, half)
    # One safe case, flagged: the rate is 1/1, not 1/2 -- vulnerable cases are
    # not part of this denominator.
    assert rep2.false_positive_rate_on_safe == 1.0


def test_false_positive_rate_is_vacuous_without_negative_controls():
    """The exact hole this tier closes: no safe cases means the column reads
    0.0 for a detector that flags everything."""
    only_vulnerable = [Case(cid="SB-1", source=GUARDED, labels=["reentrancy"])]
    noisy = lambda _src: ["reentrancy", "integer_overflow"]  # noqa: E731
    noisy.name = "noisy"
    rep = evaluate(noisy, only_vulnerable)
    assert rep.false_positive_rate_on_safe == 0.0  # empty denominator, not a clean bill


@pytest.mark.skipif(
    not (pathlib.Path(__file__).resolve().parent.parent
         / "data" / "real-corpus.jsonl").exists(),
    reason="real corpus not fetched in this environment",
)
def test_fetched_real_corpus_actually_contains_negative_controls():
    corpus = (pathlib.Path(__file__).resolve().parent.parent
              / "data" / "real-corpus.jsonl")
    cases = load_corpus(corpus)
    safe = [c for c in cases if c.is_safe()]
    assert safe, "the fetched corpus has no true negatives"
    assert all(c.tier == "openzeppelin" for c in safe)


def test_every_control_carries_a_declared_tier():
    """The split must be a data property, not a reader's gloss on the notes."""
    from src.corpus import CONTROL_TIERS
    for path, control, _why in benigncorpus.BENIGN_PATHS:
        assert control in CONTROL_TIERS, f"{path} has tier {control!r}"


def test_tiers_reach_the_case_objects():
    cases, _ = benigncorpus.to_cases(_read)
    assert all(c["control"] for c in cases)
    declared = {"OZ-" + p.split("/")[-1].removesuffix(".sol"): t
                for p, t, _ in benigncorpus.BENIGN_PATHS}
    for c in cases:
        assert c["control"] == declared[c["cid"]]


def test_per_tier_counts_reconcile_with_the_headline_rate():
    """The tiers partition the controls: denominators and flags must both sum."""
    from src.corpus import Case
    from src.scoring import evaluate

    cases = [Case(cid="OZ-a", source=GUARDED, labels=[], tier="openzeppelin",
                  control="adversarial"),
             Case(cid="OZ-b", source=GUARDED, labels=[], tier="openzeppelin",
                  control="guarded"),
             Case(cid="OZ-c", source=GUARDED, labels=[], tier="openzeppelin",
                  control="unrelated")]

    def flags_two(src):           # fires on every case it is given
        return ["reentrancy"]
    flags_two.name = "always"

    rep = evaluate(flags_two, cases)
    by = rep.false_positives_by_control
    assert sum(v["total"] for v in by.values()) == 3
    assert sum(v["flagged"] for v in by.values()) == len(rep.false_positives_on_safe)
    assert rep.false_positive_rate_on_safe == 1.0
    assert all(v["rate"] == 1.0 for v in by.values())


def test_empty_tiers_are_dropped_rather_than_reported_as_zero():
    """A tier with no controls has no rate; reporting 0.0 would imply one."""
    from src.corpus import Case
    from src.scoring import evaluate

    cases = [Case(cid="OZ-a", source=GUARDED, labels=[], tier="openzeppelin",
                  control="guarded")]

    def quiet(src):
        return []
    quiet.name = "null"

    rep = evaluate(quiet, cases)
    assert set(rep.false_positives_by_control) == {"guarded"}
    assert rep.false_positives_by_control["guarded"] == {
        "flagged": 0, "total": 1, "rate": 0.0}
