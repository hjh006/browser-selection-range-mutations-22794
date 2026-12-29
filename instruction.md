# Instruction — `browser-selection-range-mutations-22794`

Implement full W3C live Range & directional Selection (`anchor`/`focus`) mutation consistency in `/workspace/engine.py` per `task.md`:
1. Use Python Unicode **codepoint offsets** (`len(text)`) and **left boundary affinity**: update **both** `anchor` and `focus` endpoints independently **before** projecting ordered `(start, end, direction, is_collapsed)` so `"forward"`/`"backward"` direction is never spuriously inverted.
2. **`insert_data` / `delete_data` / `replace_data` (W3C DOM §4.10)**: clamp `eff_count = min(count, len(text) - offset)`; endpoints `<= offset` stay fixed; endpoints in `(offset, offset + eff_count]` clamp to `offset`; endpoints `> offset + eff_count` shift by `+len(text) - eff_count`.
3. **`split_text(node_id, offset, new_id)` (W3C DOM §4.11)**: endpoints on `node_id` with `bp_offset > offset` move to `(new_id, bp_offset - offset)` (canonical `"abcd"` `[1, 3)` split at `2` -> `(left, 1)` to `(right, 1)` preserving `"bc"`, and backward `(right, 1)` -> `(left, 1)`); `<= offset` stay on `node_id`; parent element offsets `> old_idx` shift by `+1`.
4. **`merge_text(left_id, right_id)` & `normalize(node_id?)` (W3C DOM §4.4)**: remap `(right_id, off) -> (left_id, left_len + off)`, remap inter-sibling parent boundary `(parent_id, right_idx) -> (left_id, left_len)`, shift parent offsets `> right_idx` by `-1`, remove empty leading text nodes via `remove_node`, and merge contiguous text runs into the leftmost non-empty sibling recursively.
5. **`insert_node(parent_id, index, node)` & `remove_node(node_id)` (W3C DOM §4.2.4)**: shift parent offsets `> index` by `+1` on insert; on subtree removal, relocate every endpoint inside the removed subtree to `(parent_id, old_idx)` and shift parent offsets `> old_idx` by `-1` with zero dangling or out-of-bounds endpoints.

Verify baseline tests via `python3 -m unittest test_base.py -v` and `python3 engine.py sample.json`. Use Python 3.12 stdlib only.
