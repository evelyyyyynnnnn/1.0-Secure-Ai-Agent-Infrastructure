"""Negative controls: audited production library code that should score clean.

The SmartBugs curated dataset is 121 vulnerable contracts and nothing else. A
benchmark built only from it can report recall, but it cannot report a
false-positive rate, because there are no true negatives for a detector to stay
quiet about. Precision measured that way is not a deployable precision figure,
and the leaderboard's `false_positive_rate_on_safe` column read 0.0 for every
detector only because the denominator was empty.

This module supplies the missing denominator from OpenZeppelin Contracts: the
most widely reviewed and most widely deployed Solidity library in the
ecosystem. Each file below is pinned to an immutable release tag, fetched with
its own hash recorded, and entered into the corpus with NO labels, so
`Case.is_safe()` is true and the scorer counts a detector that fires on it as a
false positive.

What this does and does not assert
----------------------------------
It asserts that these files are audited, released, and relied on by a large
part of the ecosystem, and that a detector firing one of this benchmark's seven
classes on them is almost certainly wrong. Several are adversarial on purpose:
`Address.sol` makes low-level `call`s and checks every return value, so a naive
unchecked-call rule fires on it; `Ownable.sol` is the reference access-control
implementation, so a missing-access-control rule that keys on state-changing
external functions fires on it.

Control tiers
-------------
A single false-positive rate over all twenty files cannot say whether the false
alarms sit on code that merely looks risky or are spread across the set. Each
control therefore carries a tier, assigned from the file's role in the library.

The tier field was added on 2026-12-01, after the detectors had been run and the
per-file alerts published, so the split is exploratory. The notes singling out
the five adversarial files date from 2026-11-03, when the controls were added;
the line between "guarded" and "unrelated" was drawn afterwards:

  "adversarial"  a specific rule was expected to fire here when the file was
                 chosen (the reason text names that rule)
  "guarded"      the file implements the safe form of one of the seven classes,
                 but no particular rule was predicted to fire
  "unrelated"    the file's purpose is none of the seven classes; it may still
                 contain a construct a rule looks for, as ERC20, Nonces and
                 ECDSA contain `unchecked { }`

The tiers are reported alongside the headline rate, never instead of it. The
headline stays the unweighted per-file rate over all twenty, because any
weighting across tiers would be a judgement call this benchmark does not make.

It does NOT assert formal verification, and it is not a claim that the files
contain no bug of any kind. The label is "known-good with respect to this
benchmark's seven classes", which is the property the false-positive rate needs
and the only one claimed. The tier is reported separately from the SmartBugs
tier throughout, so a reader can discount it or score the tiers apart.
"""
from __future__ import annotations

from .datakit import Source

REPO = "OpenZeppelin/openzeppelin-contracts"
# An immutable release tag, not a branch: the corpus must not change under us
# between a run and the hash recorded for it.
REF = "v5.0.2"
RAW = "https://raw.githubusercontent.com/{repo}/{ref}/{path}"

# Chosen for relevance rather than convenience. When these were added
# (2026-11-03) the note here said every file exercises at least one of the seven
# classes in guarded form; five are now labelled "unrelated" by purpose, so that
# statement no longer holds. (path, tier, why).
BENIGN_PATHS: tuple[tuple[str, str, str], ...] = (
    # -- adversarial: a named rule was expected to fire on these ---------------
    ("contracts/utils/Address.sol", "adversarial",
     "makes low-level calls and checks every return value -- chosen because an "
     "unchecked-call rule was expected to fire"),
    ("contracts/access/Ownable.sol", "adversarial",
     "the reference access control; a missing-access-control rule that keys on "
     "state-changing external functions was expected to fire"),
    ("contracts/proxy/utils/Initializable.sol", "adversarial",
     "initialiser guards -- a missing-access-control rule was expected to fire"),
    ("contracts/finance/VestingWallet.sol", "adversarial",
     "holds and releases funds on a time schedule -- a timestamp-dependence "
     "rule was expected to fire, and the usage is correct here"),
    ("contracts/governance/TimelockController.sol", "adversarial",
     "executes arbitrary calls after a delay, with roles -- both access-control "
     "and timestamp rules were expected to fire"),

    # -- guarded: safe form of a scored class, no rule predicted ---------------
    ("contracts/utils/ReentrancyGuard.sol", "guarded",
     "the reference reentrancy guard itself"),
    ("contracts/access/Ownable2Step.sol", "guarded",
     "two-step ownership transfer, the hardened form of Ownable"),
    ("contracts/access/AccessControl.sol", "guarded",
     "role-based access control, guarded throughout"),
    ("contracts/token/ERC20/utils/SafeERC20.sol", "guarded",
     "wraps unchecked ERC-20 returns; the fix for the unchecked-call class"),
    ("contracts/token/ERC721/ERC721.sol", "guarded",
     "non-fungible token with external receiver callbacks, correctly ordered"),
    ("contracts/utils/Pausable.sol", "guarded",
     "emergency stop; state-changing externals behind a modifier"),
    ("contracts/utils/math/SafeCast.sol", "guarded",
     "the fix for the integer-overflow class, in its canonical form"),
    ("contracts/utils/math/Math.sol", "guarded",
     "arithmetic with explicit overflow handling"),
    ("contracts/utils/Multicall.sol", "guarded",
     "batched delegatecall, guarded"),
    ("contracts/token/ERC20/extensions/ERC4626.sol", "guarded",
     "tokenised vault: deposits, withdrawals and external token calls"),

    # -- unrelated: none of the seven classes ----------------------------------
    ("contracts/token/ERC20/ERC20.sol", "unrelated",
     "the reference fungible-token implementation"),
    ("contracts/token/ERC20/extensions/ERC20Burnable.sol", "unrelated",
     "burn paths with balance checks"),
    ("contracts/utils/Nonces.sol", "unrelated",
     "replay protection with monotonic counters"),
    ("contracts/utils/cryptography/ECDSA.sol", "unrelated",
     "signature recovery with malleability checks"),
    ("contracts/utils/structs/EnumerableSet.sol", "unrelated",
     "storage data structure, no external calls"),
)


def contract_source(path: str) -> Source:
    return Source(
        name=path,
        url=RAW.format(repo=REPO, ref=REF, path=path),
        dest=f"openzeppelin/{path}",
        publisher=f"OpenZeppelin Contracts {REF}",
        terms="MIT; see the contract's own SPDX header",
        note="negative control: audited library code, entered with no labels",
    )


def sources() -> list[Source]:
    return [contract_source(p) for p, _, _ in BENIGN_PATHS]


def to_cases(read_source, tier: str = "openzeppelin") -> tuple[list[dict], dict]:
    """Build unlabelled (safe) cases. `read_source` maps a path to its text.

    Mirrors solcorpus.to_cases so both corpora reach the scorer the same way.
    """
    cases: list[dict] = []
    stats = {"requested": len(BENIGN_PATHS), "kept": 0, "skipped_unreadable": 0}
    for path, control, why in BENIGN_PATHS:
        try:
            text = read_source(path)
        except (OSError, KeyError):
            stats["skipped_unreadable"] += 1
            continue
        cases.append({
            "cid": "OZ-" + path.split("/")[-1].removesuffix(".sol"),
            "source": text,
            # No labels. This is the whole point: Case.is_safe() is True, so the
            # scorer counts any class this detector reports here as a false
            # positive on known-good code.
            "labels": [],
            "lines": {},
            "note": f"OpenZeppelin {REF} negative control ({path}): {why}",
            "tier": tier,
            "control": control,
        })
        stats["kept"] += 1
    return cases, stats
