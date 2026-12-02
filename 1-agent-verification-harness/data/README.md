# data/ — Agent Verification Harness

Manifests and pointers only.

- `raw/` — never committed. Reproduce with the command in `docs/DATA.md`.
- `sample/` — small, clearly-labelled sample data for rendering only. Never
  cite a number computed from this folder.
- `manifests/` — empty placeholder. No manifest is committed for this project.

### Where this project's provenance actually lives

`results/latest-real.json` carries a `documents` block recording, for each of
the three releases the grounding experiment ran on, its source id, URL,
retrieval time, character count and a hash:

| id | URL | retrieved | chars |
|---|---|---|---|
| `CPI` | `https://www.bls.gov/news.release/cpi.nr0.htm` | 2026-09-06 | 24,190 |
| `EMPSIT` | `https://www.bls.gov/news.release/empsit.nr0.htm` | 2026-09-06 | 14,714 |
| `H15` | `https://www.federalreserve.gov/releases/h15/` | 2026-09-06 | 14,842 |

Two caveats, stated rather than left to be discovered. The hash in that block
is the first 16 hex characters of the SHA-256, not the full digest, so it
fingerprints a document but is weaker than the full-digest records
ChainTrust-Bench keeps. And `www.bls.gov` returns 403 to a generic User-Agent:
re-fetching the two BLS releases needs `DATAKIT_UA` set to a real contact, as
`data/datakit.py` says. The Federal Reserve release re-fetches without one.

`data/fetch.py` writes a full `data/MANIFEST.json` on a successful run. None is
committed because a run that skips the two BLS documents would produce a
manifest covering one of the three releases the results use, which would look
like a provenance record and not be one.

Target scale: **Public agent-trajectory datasets only**
