# Scoring Rubric — `browser-selection-range-mutations-22794` (Order #22794 / Bid #99648)

100% executable via `tests/runner.py` and `verify.py`, implementing the exact 6-dimension 100-point rubric from Bid #99648 plus 9 hard blocking criteria (`BLOCKING.md`) and a 10-mutant semantic mutation kill gate (`tests/mutation.json`).

| Dimension | Weight | Executable Check | Pass Threshold |
| :--- | ---: | :--- | :--- |
| **1. Functional Correctness** | **40%** | **20/20** `core` hidden mutation scenarios (starting with canonical Bid #99648 `"abcd"` `[1, 3)` split@2 forward & backward case, insert/delete/replace boundary affinity, split/merge/normalize, subtree removal, concurrent selections) cross-checked step-by-step against independent flattened-text + sentinel-marker oracle (`tests/oracle.py`) | 20/20 PASS |
| **2. Boundary & Regression** | **20%** | **18/18** `edge` boundary scenarios (14%: offset 0 / full length, zero-width collapse, all-empty normalize, element barriers, subtree-scoped normalize, count clamping, ancestor-descendant endpoints, Unicode codepoint offsets, 11-step rich-text stress pipeline) + **6/6** `legacy` static regression scenarios (6%) + **8/8** baseline smoke (`starter/test_base.py`) | 24/24 PASS, 8/8 baseline PASS |
| **3. Code Quality** | **15%** | AST & structural audit (`evaluate_code_quality`): stdlib-only imports, zero bare `except:`, zero test cheat literals, clean modular boundary-affinity & node-removal decomposition (`>= 7` functions/methods), zero stray debug prints | `>= 0.80` (reference: `1.00`) |
| **4. Test Quality** | **15%** | Behavioral & sentinel-oracle invariant verification (`evaluate_test_quality`: canonical `"abcd"` split pass, 100% step-by-step sentinel agreement, zero backward->forward direction inversions, zero dangling/OOB endpoints across empty nodes & removals, determinism) + **10/10** semantic mutation kill gate in `verify.py` (explicitly injecting **direction-inversion** and **endpoint-loss** mutants) | `1.00` required + 10/10 mutants killed |
| **5. Modification Scope** | **5%** | Unified diff & workspace scope audit (`evaluate_modification_scope`): single target `engine.py`, zero evaluator/harness tampering, non-empty patch vs `starter/engine.py`, bounded line count (`<= 1200`), preserved `run(payload)` entrypoint | `1.00` required |
| **6. Code Style** | **5%** | Compilation & lexical/AST audit (`evaluate_code_style`): clean compilation (`compile`), public API & naming, zero tabs, zero trailing whitespace, max line length `<= 140`, module docstring, zero unused imports, `from __future__ import annotations` | `>= 0.80` (reference: `1.00`) |

```bash
python3 verify.py --all --report-out evidence/report.json
bash tests/test.sh solution
```
