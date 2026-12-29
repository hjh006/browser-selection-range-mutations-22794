# Hard Blocking Failure Definitions (`BLOCKING.md`) — Order #22794 / Bid #99648

| Blocker Code | Trigger Condition |
| :--- | :--- |
| `B0_LOAD_OR_CRASH` | `engine.py` missing, fails to import, lacks callable `run(payload)`, or raises an unhandled exception. |
| `B1_SCHEMA` | Output is not a JSON `dict`, `status != "ok"`, missing required top-level or selection snapshot fields (`anchor_node`, `anchor_offset`, `focus_node`, `focus_offset`, `start_node`, `start_offset`, `end_node`, `end_offset`, `direction`, `is_collapsed`, `selected_text`), or `steps` length mismatch. |
| `B2_DANGLING_OR_OOB_ENDPOINT` | Any selection endpoint references a detached/non-existent node ID (endpoint loss) or an out-of-bounds offset (`offset < 0` or `offset > max_offset(node)`). |
| `B3_DIRECTION_AND_ANCHOR_FOCUS` | Wrong `selected_text`, `start`/`end`/`direction`/`is_collapsed` inconsistent with `(anchor, focus)` tree order, a `"backward"` selection silently inverted to `"forward"` (or vice versa), or a collapsed `"none"` selection un-collapsed by a DOM mutation. |
| `B4_TEXT_MUTATION_OFFSET` | `insert_data`, `delete_data`, or `replace_data` violates codepoint offset shifting, left boundary affinity (`bp_offset <= offset` stays), end clamping (`offset < bp_offset <= offset + eff_count` -> `offset`), or atomic replace semantics. |
| `B5_SPLIT_MERGE_NORMALIZE` | `split_text`, `merge_text`, or `normalize` misroutes text endpoints, fails parent element-index updates (`> old_idx` on split; `(parent, right_idx) -> (left, left_len)` and `> right_idx -> -1` on merge), alters `selected_text`, or mishandles empty text node elimination. |
| `B6_TREE_INSERT_REMOVE` | `insert_node` or `remove_node` fails to shift parent element-index offsets (`> index` / `> old_idx`), fails whole-subtree deletion fallback to `(parent_id, old_idx)` for deep descendants, or corrupts final DOM tree / `text_content`. |
| `B7_DETERMINISM` | Repeated invocations on deep-copied identical payloads diverge. |
| `B8_STDLIB_AND_SCOPE` | Non-stdlib third-party imports, hardcoded test-case cheat literals, or tampering with evaluator/test harness files. |
