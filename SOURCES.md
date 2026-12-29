# Sources, Provenance & Licensing Status (`SOURCES.md`) — Order #22794 / Bid #99648

## Provenance & Per-File Originality Inventory

All source code, synthetic test fixtures, independent verification oracles, mutation specifications, container definitions, and documentation in this repository were newly authored from scratch (100% original, zero copied third-party code) for **ClawHunt Order #22794** (**Bid #99648** · B6 Feature Implementation · 浏览器引擎 · 专家 · `#13781`):

| Path | Origin | Notes |
| :--- | :--- | :--- |
| `starter/engine.py` | 100% original (Python 3.12 stdlib) | Static DOM tree, W3C §5.2 comparison, static selection ops; lacks live mutation hooks. |
| `starter/test_base.py` | 100% original (Python 3.12 stdlib) | 8 deterministic baseline smoke tests passing on both starter and reference. |
| `starter/sample.json`, `starter/SEED.txt`, `starter/README.md` | 100% original synthetic fixture | Fixed deterministic seed `22794`; zero external data. |
| `solution/engine.py` | 100% original (Python 3.12 stdlib) | Full W3C live Range & directional Selection mutation engine. |
| `solution/test.py`, `solution/answer.patch`, `solution/solve.sh`, `solution/notes.md` | 100% original | 20 reference unit tests (incl. canonical `"abcd"` `[1, 3)` split@2), unified patch, Harbor solver script. |
| `tests/oracle.py` | 100% original (Python 3.12 stdlib) | Independent flattened-text + live sentinel-marker oracle (`SentinelStreamOracle`) and invariant auditor. |
| `tests/cases.py` | 100% original synthetic suite | 44 deterministic hidden scenarios (20 `core`, 18 `edge`, 6 `legacy`), zero RNG / zero external corpora. |
| `tests/runner.py`, `tests/weights.json`, `tests/mutation.json`, `tests/test.sh` | 100% original | 6-dimension executable rubric (`40/20/15/15/5/5`), 9 hard blockers, 10 semantic mutants (incl. direction-inversion & endpoint-loss). |
| `verify.py`, `environment/Dockerfile` | 100% original | Offline verifier (`--all`, `--candidate`, `--write-sums`), `python:3.12-slim` Harbor image. |
| `task.toml`, `task.md`, `instruction.md`, `RUBRIC.md`, `BLOCKING.md`, `ENVIRONMENT.md`, `README.md`, `SOURCES.md` | 100% original | Task specification, rubric, blockers, provenance, and reproduction documentation. |

## Synthetic Data & Fixed Generation Parameters

- **Deterministic Seed**: `22794` (`starter/SEED.txt`).
- **Generation Parameters**: 100% deterministic hand-crafted synthetic JSON DOM payloads (`starter/sample.json` and 44 cases in `tests/cases.py`); zero stochastic sampling, zero web scraping, zero third-party datasets, zero PII or credentials.
- **Conceptual Specification References Only (Zero Copied Code)**:
  - W3C DOM Living Standard (§4.2.4 Mutation algorithms `insert`/`remove`, §4.4 `Node.normalize()`, §4.10 `CharacterData.replaceData()`, §4.11 `Text.splitText()`, §5.2 Boundary points).
  - W3C Selection API (`anchorNode`/`anchorOffset`, `focusNode`/`focusOffset`, direction `"forward"|"backward"|"none"`, `isCollapsed`).
- **Runtime Dependencies**: Exclusively Python 3.12 standard library (PSF License) and standard `python:3.12-slim` container base image (`network = false`).

## Licensing & Upstream Terms Status

- **AUTHORIZATION_STATUS**: `CONFIRMED`
- **Rightsholder confirmation (2026-12-29)**: Simon Huang / PhoenAIx Studio explicitly confirmed publication of this repository and authorized MIT licensing of the original materials they own or have authority to license, including AI training, evaluation, benchmarking and derivative modification. The MIT license is recorded in `LICENSE`. This grant applies only to the independently produced original materials covered by that authority; it does not relicense third-party components or override upstream contractual restrictions. Python 3.12 stdlib and the base container retain their respective original licenses.
- **Blind trial evidence**: The independently produced candidate and its original replay evidence are preserved under `trial/` (see `trial/ATTEMPT.md`, `trial/engine.py`, and `trial/review.json`). The recorded blind-trial result is 44/44 cases, rubric 100.0/100, 0 blockers; this is distinct from the reference solution and is not a new rerun by the submitting agent.
- Built against Order #22794 / Bid #99648 (#13781); upstream requirements and any restrictions remain distinct from the grant for independently produced materials.


The complete immutable file inventory and current SHA-256 digests are in `SHA256SUMS`; original trial records are retained without editing.
