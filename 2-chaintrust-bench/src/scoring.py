"""Scoring and leaderboard construction.

Scores are computed per vulnerability class and then macro-averaged, because a
corpus is never balanced across classes and a micro-average would let a detector
score well by being good at whichever class happens to be most common.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict, field

from .corpus import CLASSES, CONTROL_TIERS, Case


@dataclass
class ClassScore:
    cls: str
    tp: int
    fp: int
    fn: int

    @property
    def precision(self) -> float:
        d = self.tp + self.fp
        return self.tp / d if d else 0.0

    @property
    def recall(self) -> float:
        d = self.tp + self.fn
        return self.tp / d if d else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if (p + r) else 0.0

    def as_dict(self) -> dict:
        d = asdict(self)
        d.update(precision=round(self.precision, 4),
                 recall=round(self.recall, 4),
                 f1=round(self.f1, 4))
        return d


@dataclass
class Report:
    detector: str
    per_class: dict
    macro_precision: float
    macro_recall: float
    macro_f1: float
    false_positive_rate_on_safe: float
    n_cases: int
    # Which safe cases drew an alert, and which classes fired on each. The
    # headline rate is per file and deliberately unweighted, but the rate alone
    # cannot say whether the false alarms sit on controls chosen to look risky
    # or spread across the set, nor whether one rule accounts for most of them.
    # Recording the cases lets a reader check both without rerunning anything.
    false_positives_on_safe: dict = field(default_factory=dict)
    # The same false positives split by control tier, so a reader can see
    # whether the alarms concentrate on controls that look risky. The headline
    # rate above is reported unchanged and remains the comparison measure: a
    # weighting across tiers would be a judgement this benchmark does not make.
    false_positives_by_control: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "detector": self.detector,
            "macro_precision": round(self.macro_precision, 4),
            "macro_recall": round(self.macro_recall, 4),
            "macro_f1": round(self.macro_f1, 4),
            "false_positive_rate_on_safe": round(self.false_positive_rate_on_safe, 4),
            "n_cases": self.n_cases,
            "per_class": {k: v.as_dict() for k, v in self.per_class.items()},
            "false_positives_on_safe": {
                cid: sorted(classes)
                for cid, classes in sorted(self.false_positives_on_safe.items())
            },
            "false_positives_by_control": self.false_positives_by_control,
        }


def evaluate(detector, cases: list[Case]) -> Report:
    counts = {c: ClassScore(c, 0, 0, 0) for c in CLASSES}
    safe_cases = [c for c in cases if c.is_safe()]
    safe_flagged = 0
    fp_on_safe: dict[str, set] = {}

    by_control: dict[str, dict] = {
        t: {"flagged": 0, "total": 0, "rate": 0.0}
        for t in (*CONTROL_TIERS, "unclassified")
    }
    for case in safe_cases:
        by_control[case.control or "unclassified"]["total"] += 1

    for case in cases:
        predicted = set(detector(case.source))
        truth = set(case.labels)
        if case.is_safe() and predicted:
            safe_flagged += 1
            fp_on_safe[case.cid] = set(predicted)
            by_control[case.control or "unclassified"]["flagged"] += 1
        for cls in CLASSES:
            in_pred, in_truth = cls in predicted, cls in truth
            if in_pred and in_truth:
                counts[cls].tp += 1
            elif in_pred and not in_truth:
                counts[cls].fp += 1
            elif in_truth and not in_pred:
                counts[cls].fn += 1

    for tier in by_control.values():
        tier["rate"] = round(tier["flagged"] / tier["total"], 4) if tier["total"] else 0.0
    # Drop tiers with no controls so the report does not imply a rate of zero
    # where the denominator is simply empty.
    by_control = {k: v for k, v in by_control.items() if v["total"]}

    # Macro-average over classes that actually occur in this corpus.
    present = [c for c in CLASSES if counts[c].tp + counts[c].fn > 0]
    n = len(present) or 1
    return Report(
        detector=getattr(detector, "name", detector.__class__.__name__),
        per_class=counts,
        macro_precision=sum(counts[c].precision for c in present) / n,
        macro_recall=sum(counts[c].recall for c in present) / n,
        macro_f1=sum(counts[c].f1 for c in present) / n,
        false_positive_rate_on_safe=(safe_flagged / len(safe_cases)) if safe_cases else 0.0,
        n_cases=len(cases),
        false_positives_on_safe=fp_on_safe,
        false_positives_by_control=by_control,
    )


def leaderboard(reports: list[Report]) -> list[dict]:
    """Rank by macro-F1, breaking ties toward the lower false-positive rate."""
    ranked = sorted(
        reports,
        key=lambda r: (-r.macro_f1, r.false_positive_rate_on_safe),
    )
    return [
        {"rank": i + 1, **r.as_dict()} for i, r in enumerate(ranked)
    ]
