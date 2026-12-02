# data/ — Agent Verification Harness

Manifests and pointers only.

- `raw/` — never committed. Reproduce with the command in `docs/DATA.md`.
- `sample/` — small, clearly-labelled sample data for rendering only. Never
  cite a number computed from this folder.
- `manifests/` — empty placeholder. `data/fetch.py` writes `MANIFEST.json` here
  with the URL, SHA-256 and retrieval time of each source, but no manifest is
  committed yet: the two sources (`www.bls.gov`, `www.federalreserve.gov`) are
  unreachable from the environment this was last built in. Until one is
  committed, treat this directory as a promise, not a record.

Target scale: **Public agent-trajectory datasets only**
