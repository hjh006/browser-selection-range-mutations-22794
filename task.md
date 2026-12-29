# 文本范围方向及 anchor/focus，在文本节点分裂、插入、删除、合并时维持一致（Order #22794 / Bid #99648）

## Overview

You are given a deterministic Python 3.12 DOM tree & Selection/Range engine (`starter/engine.py`) that supports static element/text trees, W3C DOM §5.2 tree-order boundary comparison, and static selection operations (`set_selection`, `collapse_selection`, `extend_selection`, `remove_selection`) — passing all 8 baseline tests in `starter/test_base.py`.

However, `starter/engine.py` does **not** live-update active selections' directional `anchor` and `focus` endpoints across DOM text and tree mutations (`insert_data`, `delete_data`, `replace_data`, `split_text`, `merge_text`, `normalize`, `insert_node`, `remove_node`).

Implement exact W3C DOM Live Range and Directional Selection tracking in **`engine.py`** (Python 3.12 standard library only) while preserving the `run(payload)` public API, CLI interface, output schema, and all 8 baseline tests.

## Core Invariants & Canonical Example

1. **Codepoint Offsets (`码点偏移`)**:
   - All text offsets and character counts are Python `str` Unicode codepoint indices (`0 <= offset <= len(node.text)`).
   - All element offsets are child-list boundary indices (`0 <= offset <= len(node.children)`), where `(elem, i)` lies immediately before `elem.children[i]` (or after the last child when `i == len(elem.children)`).
2. **Update Both Endpoints Before Range Projection**:
   - Every selection stores raw `(anchor_node, anchor_offset)` and `(focus_node, focus_offset)` endpoints.
   - Every DOM mutation MUST transform **both** `anchor` and `focus` independently using a monotonic boundary-point transform **before** projecting the ordered range `(start, end, direction, is_collapsed)`.
   - Consequently, across any DOM mutation:
     - `"forward"` (`anchor < focus`) can only stay `"forward"` or collapse to `"none"`.
     - `"backward"` (`anchor > focus`) can only stay `"backward"` or collapse to `"none"` (**never** silently inverted to `"forward"`).
     - `"none"` (`anchor == focus`) MUST remain `"none"`.
3. **Canonical Example (Bid #99648)**:
   - Given text node `left = "abcd"` with selection `[1, 3)` (`selected_text == "bc"`), executing `split_text("left", offset=2, new_id="right")` produces `left = "ab"` and `right = "cd"`:
     - Forward selection `anchor=(left, 1), focus=(left, 3)` → **`anchor=(left, 1), focus=(right, 1)`**, `direction="forward"`, `selected_text="bc"`.
     - Backward selection `anchor=(left, 3), focus=(left, 1)` → **`anchor=(right, 1), focus=(left, 1)`**, `direction="backward"`, `start=(left, 1), end=(right, 1)`, `selected_text="bc"`.

## Input / Output Contract

`run(payload: dict) -> dict` accepts:
- `tree`: root element node `{"id": str, "type": "element", "tag": str, "children": [...]}` with element and text (`{"id": str, "type": "text", "text": str}`) descendants.
- `selections`: optional list of initial selections `{"id", "anchor_node", "anchor_offset", "focus_node", "focus_offset"}`.
- `operations`: list of sequential operations:
  - Static selection ops: `set_selection`, `collapse_selection` (`to`: `"start"|"end"|"anchor"|"focus"`), `extend_selection`, `remove_selection`.
  - Live DOM mutation ops: `insert_data`, `delete_data`, `replace_data`, `split_text`, `merge_text`, `normalize`, `insert_node`, `remove_node`.

Returns:
```json
{
  "status": "ok",
  "tree": { "...": "final serialized DOM tree" },
  "text_content": "concatenation of all text nodes in document order",
  "selections": {
    "s1": {
      "id": "s1",
      "anchor_node": "left",
      "anchor_offset": 1,
      "focus_node": "right",
      "focus_offset": 1,
      "start_node": "left",
      "start_offset": 1,
      "end_node": "right",
      "end_offset": 1,
      "direction": "forward",
      "is_collapsed": false,
      "selected_text": "bc"
    }
  },
  "steps": [
    { "step": 0, "op": "split_text", "selections": { "...": "snapshot after step 0" } }
  ]
}
```

## Exact Live Boundary-Point Mutation Rules (Boundary Affinity / `边界亲和`)

Every rule below applies identically and independently to both `anchor` and `focus` of **every** active selection.

### 1. `replace_data(node_id, offset, count, text)` (W3C DOM §4.10)
- Clamp `eff_count = min(count, len(node.text) - offset)`.
- Replace `node.text = node.text[:offset] + text + node.text[offset + eff_count:]`.
- For every endpoint `(bp_node, bp_offset)` on `node_id`:
  - `bp_offset <= offset` (**left boundary affinity**): unchanged (`bp_offset`).
  - `offset < bp_offset <= offset + eff_count` (inside or at end of deleted span): clamp to `offset`.
  - `bp_offset > offset + eff_count` (strictly after deleted span): shift to `bp_offset + len(text) - eff_count`.
- **`insert_data(node_id, offset, text)`** is exact `replace_data(node_id, offset, 0, text)`:
  - `bp_offset <= offset` stays at `bp_offset` (left affinity); `bp_offset > offset` shifts by `+len(text)`.
- **`delete_data(node_id, offset, count)`** is exact `replace_data(node_id, offset, count, "")`:
  - `bp_offset <= offset` stays; `offset < bp_offset <= offset + eff_count` clamps to `offset`; `bp_offset > offset + eff_count` shifts by `-eff_count`.
  - If `anchor` and `focus` collapse to the identical boundary point, `direction` becomes `"none"` and `is_collapsed = True`.

### 2. `split_text(node_id, offset, new_id)` (W3C DOM §4.11)
- Let `parent = node.parent`, `old_idx = parent.children.index(node)`.
- Split `node.text` into `node.text[:offset]` (kept on `node_id`) and `node.text[offset:]` (new text node `new_id` inserted at `parent.children[old_idx + 1]`).
- Endpoint adjustments:
  - `(node_id, bp_offset)` with `bp_offset > offset` → `(new_id, bp_offset - offset)`.
  - `(node_id, bp_offset)` with `bp_offset <= offset` (**left boundary affinity**) → stays `(node_id, bp_offset)`.
  - `(parent.id, bp_offset)` with `bp_offset > old_idx` (including `old_idx + 1`) → `(parent.id, bp_offset + 1)`.
  - `split_text` MUST preserve `selected_text`, `direction`, and `is_collapsed` for every active selection.

### 3. `merge_text(left_id, right_id)` & `normalize(node_id?)` (W3C DOM §4.4)
- **`merge_text(left_id, right_id)`** (adjacent sibling text nodes with `right_idx == left_idx + 1` under `parent`):
  - Let `left_len = len(left.text)`. Append `right.text` to `left.text` and detach `right`.
  - Endpoint adjustments:
    - `(right_id, bp_offset)` → `(left_id, left_len + bp_offset)`.
    - `(parent.id, right_idx)` (exact inter-sibling boundary between `left` and `right`) → `(left_id, left_len)`.
    - `(parent.id, bp_offset)` with `bp_offset > right_idx` → `(parent.id, bp_offset - 1)`.
    - `(left_id, bp_offset)` and `(parent.id, bp_offset < right_idx)` → unchanged.
- **`normalize(node_id?)`** (defaults to document root):
  - Recursively normalizes element subtrees in document order:
    - Leading empty text nodes (`len(text) == 0`) are removed via `remove_node` semantics.
    - Every maximal contiguous run of text siblings following a non-empty text node is merged left-to-right into that first non-empty text node via `merge_text` semantics (empty text siblings inside/trailing a run are absorbed cleanly).
    - Element nodes break contiguous text runs and are never merged across.

### 4. `insert_node(parent_id, index, node)` & `remove_node(node_id)` (W3C DOM §4.2.4)
- **`insert_node(parent_id, index, node)`**:
  - Inserts `node` (single node or subtree) into `parent.children` at `index`.
  - Endpoints on `parent_id` with `bp_offset > index` shift by `+1`; endpoints with `bp_offset <= index` (**left boundary affinity**) stay unchanged.
- **`remove_node(node_id)`** (`整棵子树删除按父节点原位置回落`):
  - Let `parent = node.parent`, `old_idx = parent.children.index(node)`, and `removed_ids` be the set of `node_id` plus **all** its descendant node IDs.
  - Every endpoint referencing any node in `removed_ids` relocates to `(parent.id, old_idx)`.
  - Every endpoint on `parent.id` with `bp_offset > old_idx` shifts by `-1`; `bp_offset <= old_idx` stays unchanged.
  - Zero dangling/detached pointers and `0 <= offset <= max_offset(node)` MUST hold after every step.

## Constraints
- Python 3.12 standard library only (`stdlib_only = true`, `network = false`).
- Edit only `engine.py`.
- 100% deterministic across repeated invocations.
