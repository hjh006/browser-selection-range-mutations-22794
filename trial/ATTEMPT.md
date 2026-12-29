# Isolated Blind Model Trial — Order #22794 / Bid #99648

- **Model / Runner**: Antigravity Isolated Blind Subagent (Gemini series, `TypeName=self`, `Model=inherit`)
- **Subagent Session ID**: `7f4bfb8aefb5fce795cbfe725dca9892`
- **Isolation Boundary**: Executed exclusively inside `/tmp/blind_trial_22794` containing ONLY `instruction.md`, `task.md`, and `starter/*` (zero access to `solution/`, `answer/`, `tests/`, `verify/`, `RUBRIC.md`, or `verify.py`).
- **Scoring Integrity**: Unedited candidate `trial/engine.py` evaluated verbatim via offline `--network=none` Docker image `b6-22794:latest` and host verifier.

---

# Attempt Notes — Order #22794 (`browser-selection-range-mutations-22794`)

## Approach

Implemented full W3C DOM live Range and directional Selection (`anchor`/`focus`) mutation consistency in `starter/engine.py` using only the Python 3.12 standard library.

### Core Design
- **Endpoint-first monotonic transformation (`Document._update_endpoints`)**: Every DOM mutation applies a pure, weakly monotonic boundary-point transform `(bp_node, bp_offset) -> (new_node, new_offset)` independently to both `anchor` and `focus` of every active `Selection` **before** any range projection `(start, end, direction, is_collapsed, selected_text)` in `snapshot_selection`. Because every transform preserves tree order (`p1 <= p2 => f(p1) <= f(p2)`), `"forward"` and `"backward"` directions can only remain intact or collapse cleanly to `"none"`—never spuriously invert.
- **Unicode codepoint offsets & left boundary affinity**: All offsets and lengths operate directly on Python `str` Unicode codepoints (`len(text)`), and boundary points at exact mutation origins (`bp_offset <= offset` / `bp_offset <= index`) follow left affinity.
- **Atomic subtree ID validation (`Document._validate_new_subtree_ids`)**: `insert_node` validates that no node ID in the incoming subtree collides with existing document nodes or duplicates another ID within the subtree before mutating `self.nodes` or `parent.children`.

### Mutation Rules Implemented
1. **`replace_data` / `insert_data` / `delete_data` (W3C DOM §4.10)**:
   - Computes `eff_count = min(count, len(node.text) - offset)`, `end_del = offset + eff_count`, `delta = len(text) - eff_count`.
   - On `node_id`: `bp_offset <= offset` unchanged; `offset < bp_offset <= end_del` clamped to `offset`; `bp_offset > end_del` shifted by `+delta`.
   - `insert_data` delegates with `count=0`; `delete_data` delegates with `text=""`.
2. **`split_text` (W3C DOM §4.11)**:
   - On `node_id`: `bp_offset > offset` remaps to `(new_id, bp_offset - offset)`; `bp_offset <= offset` stays on `node_id`.
   - On `parent.node_id`: `bp_offset > old_idx` (including `old_idx + 1`) shifts by `+1`.
   - Strictly order-preserving across the entire document, guaranteeing exact preservation of `selected_text`, `direction`, and `is_collapsed`.
3. **`merge_text` & `normalize` (W3C DOM §4.4)**:
   - Captures `left_len = len(left.text)` prior to concatenation.
   - Remaps `(right_id, bp_offset) -> (left_id, left_len + bp_offset)`, inter-sibling parent boundary `(parent_id, right_idx) -> (left_id, left_len)`, and `(parent_id, bp_offset > right_idx) -> (parent_id, bp_offset - 1)`.
   - `normalize` recursively walks elements in document order, removing leading empty text nodes via `remove_node` and merging contiguous text runs (including interior/trailing empty text siblings) left-to-right via `merge_text`, never merging across element barriers.
4. **`insert_node` & `remove_node` (W3C DOM §4.2.4)**:
   - `insert_node`: shifts `(parent_id, bp_offset > index)` by `+1`; `<= index` stays unchanged.
   - `remove_node`: computes `removed_ids = set(self._unregister_subtree(node))`, relocates every endpoint in `removed_ids` to `(parent_id, old_idx)`, and shifts `(parent_id, bp_offset > old_idx)` by `-1`.

## Edge Cases Verified (`test_self.py` & `test_base.py`)
- Canonical Bid #99648 `"abcd"` `[1, 3)` split at `2` (forward, backward, and caret at split offset).
- Left boundary affinity for `insert_data` and `insert_node` at exact anchor/focus/caret offsets.
- Clamped `eff_count` when `count > len(text) - offset` in `delete_data` and `replace_data`, plus exact-span deletion/replacement collapse to `"none"`.
- `split_text` at `0`, `len(text)`, and on empty text nodes, plus parent element boundary offsets (`<= old_idx`, `old_idx + 1`, `> old_idx + 1`).
- `merge_text` across inter-sibling parent boundaries `(parent, right_idx)`, zero-width gaps collapsing to `"none"`, empty left/right merges, and `merge_text` + `split_text` round-trips.
- `normalize` with consecutive leading empty text nodes, interior/trailing empty text nodes, element barriers, deeply nested elements, targeted subtree `normalize(node_id)`, text-node target no-op, and all-empty containers.
- Deep subtree `remove_node` relocation across all forward/backward boundary combinations, first/last/only-child removals, and safe ID reuse on subsequent `insert_node`.
- Unicode codepoints (astral emoji, CJK, combining marks), input immutability, determinism, and error atomicity.
- 500-step deterministic seeded randomized fuzz test (`random.Random(22794)`) across 12 simultaneous selections verifying zero dangling/out-of-bounds endpoints, direction non-inversion, `split_text` text/direction/collapse preservation, and `merge_text`/`normalize` text preservation at every step.
