#!/usr/bin/env python3
"""Independent Flattened-Text + Sentinel Marker Oracle & Invariant Checker for Order #22794 (Bid #99648).

Uses a completely independent flat token-stream representation with live sentinel markers
(展平文本及独立标记对照) rather than importing solution/engine.py, cross-checking every
step, endpoint, direction, selected text, and structural invariant.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional, Set, Tuple

Token = Tuple[Any, ...]

SELECTION_ONLY_OPS = {
    "set_selection",
    "collapse_selection",
    "extend_selection",
    "remove_selection",
}

REQ_TOP_KEYS = ("status", "tree", "text_content", "selections", "steps")
REQ_SEL_KEYS = (
    "id",
    "anchor_node",
    "anchor_offset",
    "focus_node",
    "focus_offset",
    "start_node",
    "start_offset",
    "end_node",
    "end_offset",
    "direction",
    "is_collapsed",
    "selected_text",
)


class SentinelStreamOracle:
    """Independent flat token-stream DOM with live sentinel markers for anchor & focus."""

    def __init__(self, tree_spec: Dict[str, Any]) -> None:
        self.stream: List[Token] = []
        self.sel_ids: List[str] = []
        self.root_id: str = str(tree_spec["id"])
        self.stream.extend(self._flatten_node(tree_spec))

    def _flatten_node(self, spec: Dict[str, Any]) -> List[Token]:
        nid = str(spec["id"])
        ntype = str(spec["type"])
        if ntype == "text":
            toks: List[Token] = [("TX_OPEN", nid)]
            for ch in str(spec.get("text", "")):
                toks.append(("CHAR", ch))
            toks.append(("TX_CLOSE", nid))
            return toks
        toks = [("EL_OPEN", nid, str(spec.get("tag", "div")))]
        for child in spec.get("children", []):
            toks.extend(self._flatten_node(child))
        toks.append(("EL_CLOSE", nid))
        return toks

    def _find_open(self, node_id: str) -> Tuple[int, str]:
        for i, tok in enumerate(self.stream):
            if tok[0] in ("EL_OPEN", "TX_OPEN") and tok[1] == node_id:
                return i, tok[0]
        raise ValueError(f"SentinelOracle: unknown node {node_id}")

    def _find_close(self, node_id: str) -> int:
        for i, tok in enumerate(self.stream):
            if tok[0] in ("EL_CLOSE", "TX_CLOSE") and tok[1] == node_id:
                return i
        raise ValueError(f"SentinelOracle: missing close tag for {node_id}")

    def _find_marker(self, sel_id: str, role: str) -> int:
        target = ("MARK", sel_id, role)
        for i, tok in enumerate(self.stream):
            if tok == target:
                return i
        raise ValueError(f"SentinelOracle: missing marker {target}")

    def _remove_marker(self, sel_id: str, role: str) -> None:
        target = ("MARK", sel_id, role)
        self.stream = [t for t in self.stream if t != target]

    def _slot_index(self, node_id: str, offset: int) -> int:
        """Return insertion index right AFTER all existing markers at (node_id, offset)."""
        open_i, kind = self._find_open(node_id)
        i = open_i + 1
        if kind == "TX_OPEN":
            seen = 0
            while seen < offset:
                if self.stream[i][0] == "CHAR":
                    seen += 1
                i += 1
            while i < len(self.stream) and self.stream[i][0] == "MARK":
                i += 1
            return i

        # Element node: skip `offset` direct children
        seen_children = 0
        depth = 0
        while seen_children < offset:
            t = self.stream[i][0]
            if t in ("EL_OPEN", "TX_OPEN"):
                depth += 1
            elif t in ("EL_CLOSE", "TX_CLOSE"):
                depth -= 1
                if depth == 0:
                    seen_children += 1
            i += 1
        while i < len(self.stream) and self.stream[i][0] == "MARK":
            i += 1
        return i

    def _decode_pos(self, pos: int) -> Tuple[str, int]:
        depth = 0
        child_count = 0
        char_count = 0
        for k in range(pos - 1, -1, -1):
            tok = self.stream[k]
            tk = tok[0]
            if tk == "MARK":
                continue
            if tk == "CHAR":
                if depth == 0:
                    char_count += 1
            elif tk == "TX_OPEN":
                if depth == 0:
                    return str(tok[1]), char_count
                depth -= 1
                if depth == 0:
                    child_count += 1
            elif tk == "TX_CLOSE":
                depth += 1
            elif tk == "EL_OPEN":
                if depth == 0:
                    return str(tok[1]), child_count
                depth -= 1
                if depth == 0:
                    child_count += 1
            elif tk == "EL_CLOSE":
                depth += 1
        raise RuntimeError(f"SentinelOracle: failed to decode position {pos}")

    def _compare_marker_positions(self, pos_a: int, pos_f: int) -> int:
        lo, hi = (pos_a, pos_f) if pos_a <= pos_f else (pos_f, pos_a)
        has_structural = any(self.stream[k][0] != "MARK" for k in range(lo + 1, hi))
        if not has_structural:
            return 0
        return -1 if pos_a < pos_f else 1

    def _snapshot_sel(self, sel_id: str) -> Dict[str, Any]:
        pos_a = self._find_marker(sel_id, "anchor")
        pos_f = self._find_marker(sel_id, "focus")
        a_node, a_off = self._decode_pos(pos_a)
        f_node, f_off = self._decode_pos(pos_f)
        cmp_val = self._compare_marker_positions(pos_a, pos_f)
        if cmp_val < 0:
            direction = "forward"
            sn, so, en, eo = a_node, a_off, f_node, f_off
            sel_text = "".join(
                tok[1] for tok in self.stream[pos_a:pos_f] if tok[0] == "CHAR"
            )
        elif cmp_val > 0:
            direction = "backward"
            sn, so, en, eo = f_node, f_off, a_node, a_off
            sel_text = "".join(
                tok[1] for tok in self.stream[pos_f:pos_a] if tok[0] == "CHAR"
            )
        else:
            direction = "none"
            sn, so, en, eo = a_node, a_off, f_node, f_off
            sel_text = ""

        return {
            "id": sel_id,
            "anchor_node": a_node,
            "anchor_offset": a_off,
            "focus_node": f_node,
            "focus_offset": f_off,
            "start_node": sn,
            "start_offset": so,
            "end_node": en,
            "end_offset": eo,
            "direction": direction,
            "is_collapsed": cmp_val == 0,
            "selected_text": sel_text,
        }

    def snapshot_all(self) -> Dict[str, Dict[str, Any]]:
        return {sid: self._snapshot_sel(sid) for sid in sorted(self.sel_ids)}

    def text_content(self) -> str:
        return "".join(tok[1] for tok in self.stream if tok[0] == "CHAR")

    def rebuild_tree(self) -> Dict[str, Any]:
        tokens = [t for t in self.stream if t[0] != "MARK"]
        node, nxt = self._rebuild_at(tokens, 0)
        assert nxt == len(tokens)
        return node

    def _rebuild_at(self, tokens: List[Token], idx: int) -> Tuple[Dict[str, Any], int]:
        tok = tokens[idx]
        if tok[0] == "TX_OPEN":
            nid = str(tok[1])
            chars: List[str] = []
            i = idx + 1
            while tokens[i][0] != "TX_CLOSE":
                chars.append(str(tokens[i][1]))
                i += 1
            return {"id": nid, "type": "text", "text": "".join(chars)}, i + 1
        assert tok[0] == "EL_OPEN"
        nid = str(tok[1])
        tag = str(tok[2])
        children: List[Dict[str, Any]] = []
        i = idx + 1
        while tokens[i][0] != "EL_CLOSE":
            child, i = self._rebuild_at(tokens, i)
            children.append(child)
        return {"id": nid, "type": "element", "tag": tag, "children": children}, i + 1

    # --- Operations ---

    def set_selection(
        self, sel_id: str, a_node: str, a_off: int, f_node: str, f_off: int
    ) -> None:
        self._remove_marker(sel_id, "anchor")
        self._remove_marker(sel_id, "focus")
        if sel_id not in self.sel_ids:
            self.sel_ids.append(sel_id)
        slot_a = self._slot_index(a_node, a_off)
        self.stream.insert(slot_a, ("MARK", sel_id, "anchor"))
        slot_f = self._slot_index(f_node, f_off)
        self.stream.insert(slot_f, ("MARK", sel_id, "focus"))

    def collapse_selection(self, sel_id: str, to: str = "start") -> None:
        snap = self._snapshot_sel(sel_id)
        if to == "start":
            tn, toff = snap["start_node"], snap["start_offset"]
        elif to == "end":
            tn, toff = snap["end_node"], snap["end_offset"]
        elif to == "anchor":
            tn, toff = snap["anchor_node"], snap["anchor_offset"]
        else:
            tn, toff = snap["focus_node"], snap["focus_offset"]
        self.set_selection(sel_id, tn, toff, tn, toff)

    def extend_selection(self, sel_id: str, f_node: str, f_off: int) -> None:
        self._remove_marker(sel_id, "focus")
        slot_f = self._slot_index(f_node, f_off)
        self.stream.insert(slot_f, ("MARK", sel_id, "focus"))

    def remove_selection(self, sel_id: str) -> None:
        self._remove_marker(sel_id, "anchor")
        self._remove_marker(sel_id, "focus")
        self.sel_ids = [s for s in self.sel_ids if s != sel_id]

    def replace_data(self, node_id: str, offset: int, count: int, text: str) -> None:
        open_i, kind = self._find_open(node_id)
        assert kind == "TX_OPEN"
        close_i = self._find_close(node_id)
        cur_len = sum(1 for t in self.stream[open_i + 1 : close_i] if t[0] == "CHAR")
        eff_count = min(count, cur_len - offset)

        lo_slot = self._slot_index(node_id, offset)
        new_chars: List[Token] = [("CHAR", ch) for ch in text]
        if eff_count == 0:
            self.stream[lo_slot:lo_slot] = new_chars
            return

        hi = lo_slot
        removed_chars = 0
        while removed_chars < eff_count:
            if self.stream[hi][0] == "CHAR":
                removed_chars += 1
            hi += 1
        while hi < len(self.stream) and self.stream[hi][0] == "MARK":
            hi += 1

        swept_marks = [t for t in self.stream[lo_slot:hi] if t[0] == "MARK"]
        self.stream[lo_slot:hi] = swept_marks + new_chars

    def split_text(self, node_id: str, offset: int, new_id: str) -> None:
        close_i = self._find_close(node_id)
        self.stream[close_i] = ("TX_CLOSE", new_id)
        slot = self._slot_index(node_id, offset)
        self.stream[slot:slot] = [("TX_CLOSE", node_id), ("TX_OPEN", new_id)]

    def merge_text(self, left_id: str, right_id: str) -> None:
        left_close = self._find_close(left_id)
        right_open, _ = self._find_open(right_id)
        right_close = self._find_close(right_id)
        self.stream[right_close] = ("TX_CLOSE", left_id)
        del self.stream[right_open]
        del self.stream[left_close]

    def insert_node(self, parent_id: str, index: int, node_spec: Dict[str, Any]) -> None:
        slot = self._slot_index(parent_id, index)
        self.stream[slot:slot] = self._flatten_node(node_spec)

    def remove_node(self, node_id: str) -> None:
        open_i, _ = self._find_open(node_id)
        close_i = self._find_close(node_id)
        preserved_marks = [t for t in self.stream[open_i : close_i + 1] if t[0] == "MARK"]
        self.stream[open_i : close_i + 1] = preserved_marks

    def _direct_children_info(self, elem_id: str) -> List[Tuple[str, str]]:
        open_i, kind = self._find_open(elem_id)
        assert kind == "EL_OPEN"
        close_i = self._find_close(elem_id)
        children: List[Tuple[str, str]] = []
        depth = 0
        for tok in self.stream[open_i + 1 : close_i]:
            tk = tok[0]
            if tk in ("EL_OPEN", "TX_OPEN"):
                if depth == 0:
                    children.append(("element" if tk == "EL_OPEN" else "text", str(tok[1])))
                depth += 1
            elif tk in ("EL_CLOSE", "TX_CLOSE"):
                depth -= 1
        return children

    def _text_len(self, text_id: str) -> int:
        open_i, _ = self._find_open(text_id)
        close_i = self._find_close(text_id)
        return sum(1 for t in self.stream[open_i + 1 : close_i] if t[0] == "CHAR")

    def normalize(self, node_id: Optional[str] = None) -> None:
        target_id = self.root_id if node_id is None else node_id
        _, kind = self._find_open(target_id)
        if kind != "EL_OPEN":
            return
        self._normalize_elem(target_id)

    def _normalize_elem(self, elem_id: str) -> None:
        idx = 0
        while True:
            children = self._direct_children_info(elem_id)
            if idx >= len(children):
                break
            ctype, cid = children[idx]
            if ctype == "element":
                self._normalize_elem(cid)
                idx += 1
            elif self._text_len(cid) == 0:
                self.remove_node(cid)
            else:
                while True:
                    cur_children = self._direct_children_info(elem_id)
                    if idx + 1 < len(cur_children) and cur_children[idx + 1][0] == "text":
                        self.merge_text(cid, cur_children[idx + 1][1])
                    else:
                        break
                idx += 1

    def run_payload(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        for s in payload.get("selections", []):
            self.set_selection(
                str(s["id"]),
                str(s["anchor_node"]),
                int(s["anchor_offset"]),
                str(s["focus_node"]),
                int(s["focus_offset"]),
            )
        steps: List[Dict[str, Any]] = []
        for idx, op_spec in enumerate(payload.get("operations", [])):
            op = str(op_spec["op"])
            if op == "set_selection":
                self.set_selection(
                    str(op_spec["id"]),
                    str(op_spec["anchor_node"]),
                    int(op_spec["anchor_offset"]),
                    str(op_spec["focus_node"]),
                    int(op_spec["focus_offset"]),
                )
            elif op == "collapse_selection":
                self.collapse_selection(str(op_spec["id"]), str(op_spec.get("to", "start")))
            elif op == "extend_selection":
                self.extend_selection(
                    str(op_spec["id"]),
                    str(op_spec["focus_node"]),
                    int(op_spec["focus_offset"]),
                )
            elif op == "remove_selection":
                self.remove_selection(str(op_spec["id"]))
            elif op == "insert_data":
                self.replace_data(str(op_spec["node_id"]), int(op_spec["offset"]), 0, str(op_spec["text"]))
            elif op == "delete_data":
                self.replace_data(str(op_spec["node_id"]), int(op_spec["offset"]), int(op_spec["count"]), "")
            elif op == "replace_data":
                self.replace_data(
                    str(op_spec["node_id"]),
                    int(op_spec["offset"]),
                    int(op_spec["count"]),
                    str(op_spec["text"]),
                )
            elif op == "split_text":
                self.split_text(str(op_spec["node_id"]), int(op_spec["offset"]), str(op_spec["new_id"]))
            elif op == "merge_text":
                self.merge_text(str(op_spec["left_id"]), str(op_spec["right_id"]))
            elif op == "normalize":
                raw_id = op_spec.get("node_id")
                self.normalize(None if raw_id is None else str(raw_id))
            elif op == "insert_node":
                self.insert_node(str(op_spec["parent_id"]), int(op_spec["index"]), op_spec["node"])
            elif op == "remove_node":
                self.remove_node(str(op_spec["node_id"]))
            else:
                raise ValueError(f"Unknown op: {op}")

            steps.append({"step": idx, "op": op, "selections": self.snapshot_all()})

        return {
            "status": "ok",
            "tree": self.rebuild_tree(),
            "text_content": self.text_content(),
            "selections": self.snapshot_all(),
            "steps": steps,
        }


def run_independent_oracle(payload: Dict[str, Any]) -> Dict[str, Any]:
    data = copy.deepcopy(payload)
    oracle = SentinelStreamOracle(data["tree"])
    return oracle.run_payload(data)


# --- Independent structural & behavioral invariant verification ---

def _index_tree(tree: Any) -> Tuple[Optional[Dict[str, Dict[str, Any]]], str]:
    nodes: Dict[str, Dict[str, Any]] = {}
    chunks: List[str] = []

    def _walk(node: Any) -> bool:
        if not isinstance(node, dict) or "id" not in node or "type" not in node:
            return False
        nid = str(node["id"])
        if nid in nodes:
            return False
        nodes[nid] = node
        if node["type"] == "text":
            if not isinstance(node.get("text"), str):
                return False
            chunks.append(node["text"])
            return True
        if node["type"] == "element":
            if not isinstance(node.get("children"), list):
                return False
            return all(_walk(c) for c in node["children"])
        return False

    if not _walk(tree):
        return None, ""
    return nodes, "".join(chunks)


def _node_max_offset(node: Dict[str, Any]) -> int:
    if node["type"] == "text":
        return len(node["text"])
    return len(node["children"])


def _check_schema(out: Any, expected_steps: int) -> List[str]:
    if not isinstance(out, dict):
        return ["B1_SCHEMA:output_not_dict"]
    miss = [k for k in REQ_TOP_KEYS if k not in out]
    if miss:
        return [f"B1_SCHEMA:missing_keys={miss}"]
    if out["status"] != "ok":
        return [f"B1_SCHEMA:status={out['status']}"]
    if not isinstance(out["selections"], dict) or not isinstance(out["steps"], list):
        return ["B1_SCHEMA:invalid_selections_or_steps_type"]
    if len(out["steps"]) != expected_steps:
        return [f"B1_SCHEMA:steps_len={len(out['steps'])}!=exp={expected_steps}"]
    for sid, sel in out["selections"].items():
        if not isinstance(sel, dict):
            return [f"B1_SCHEMA:selection_{sid}_not_dict"]
        smiss = [k for k in REQ_SEL_KEYS if k not in sel]
        if smiss:
            return [f"B1_SCHEMA:selection_{sid}_missing={smiss}"]
    for st in out["steps"]:
        if not isinstance(st, dict) or not isinstance(st.get("selections"), dict):
            return ["B1_SCHEMA:invalid_step_entry"]
    return []


def _check_invariants(out: Dict[str, Any], payload: Dict[str, Any]) -> List[str]:
    blockers: List[str] = []
    nodes, flat_text = _index_tree(out["tree"])
    if nodes is None:
        return ["B1_SCHEMA:malformed_output_tree"]
    if out["text_content"] != flat_text:
        blockers.append("B6_TREE_INSERT_REMOVE:text_content_mismatch_tree")

    # 1. Final endpoints must be attached and strictly in-bounds [0, max_offset]
    for sid, sel in out["selections"].items():
        for role in ("anchor", "focus", "start", "end"):
            nid = sel[f"{role}_node"]
            off = sel[f"{role}_offset"]
            if nid not in nodes:
                blockers.append(f"B2_DANGLING_OR_OOB_ENDPOINT:{sid}_{role}_detached({nid})")
                continue
            max_o = _node_max_offset(nodes[nid])
            if not isinstance(off, int) or off < 0 or off > max_o:
                blockers.append(f"B2_DANGLING_OR_OOB_ENDPOINT:{sid}_{role}_oob({nid}:{off}/{max_o})")

        # Direction / collapse consistency
        d = sel["direction"]
        collapsed = sel["is_collapsed"]
        if d not in ("forward", "backward", "none"):
            blockers.append(f"B3_DIRECTION_AND_ANCHOR_FOCUS:{sid}_invalid_direction({d})")
        if (d == "none") != bool(collapsed):
            blockers.append(f"B3_DIRECTION_AND_ANCHOR_FOCUS:{sid}_direction_collapse_mismatch")
        if d == "forward":
            if (sel["start_node"], sel["start_offset"]) != (sel["anchor_node"], sel["anchor_offset"]) or (
                sel["end_node"], sel["end_offset"]
            ) != (sel["focus_node"], sel["focus_offset"]):
                blockers.append(f"B3_DIRECTION_AND_ANCHOR_FOCUS:{sid}_forward_projection_mismatch")
        elif d == "backward":
            if (sel["start_node"], sel["start_offset"]) != (sel["focus_node"], sel["focus_offset"]) or (
                sel["end_node"], sel["end_offset"]
            ) != (sel["anchor_node"], sel["anchor_offset"]):
                blockers.append(f"B3_DIRECTION_AND_ANCHOR_FOCUS:{sid}_backward_projection_mismatch")
        elif d == "none":
            if (sel["anchor_node"], sel["anchor_offset"]) != (sel["focus_node"], sel["focus_offset"]):
                blockers.append(f"B3_DIRECTION_AND_ANCHOR_FOCUS:{sid}_collapsed_endpoints_differ")
            if sel["selected_text"] != "":
                blockers.append(f"B3_DIRECTION_AND_ANCHOR_FOCUS:{sid}_collapsed_nonempty_text")

    # 2. Direction monotonicity & split/merge/normalize text invariants across DOM mutation steps
    prev_sels: Optional[Dict[str, Dict[str, Any]]] = None
    # Seed initial directions from independent oracle before step 0
    if payload.get("selections"):
        init_oracle = SentinelStreamOracle(copy.deepcopy(payload["tree"]))
        for s in payload["selections"]:
            init_oracle.set_selection(
                str(s["id"]),
                str(s["anchor_node"]),
                int(s["anchor_offset"]),
                str(s["focus_node"]),
                int(s["focus_offset"]),
            )
        prev_sels = init_oracle.snapshot_all()

    ops = payload.get("operations", [])
    for idx, (op_spec, st) in enumerate(zip(ops, out["steps"])):
        op_name = str(op_spec["op"])
        cur_sels = st["selections"]
        if prev_sels is not None and op_name not in SELECTION_ONLY_OPS:
            for sid, ps in prev_sels.items():
                if sid not in cur_sels:
                    continue
                cs = cur_sels[sid]
                pdir = ps.get("direction")
                cdir = cs.get("direction")
                if pdir == "backward" and cdir == "forward":
                    blockers.append(f"B3_DIRECTION_AND_ANCHOR_FOCUS:step_{idx}_{op_name}_{sid}_backward_flipped_forward")
                elif pdir == "forward" and cdir == "backward":
                    blockers.append(f"B3_DIRECTION_AND_ANCHOR_FOCUS:step_{idx}_{op_name}_{sid}_forward_flipped_backward")
                elif pdir == "none" and cdir != "none":
                    blockers.append(f"B3_DIRECTION_AND_ANCHOR_FOCUS:step_{idx}_{op_name}_{sid}_collapsed_uncollapsed")

                if op_name == "split_text":
                    if cdir != pdir or cs.get("selected_text") != ps.get("selected_text"):
                        blockers.append(f"B5_SPLIT_MERGE_NORMALIZE:step_{idx}_split_altered_selection_{sid}")
                elif op_name in ("merge_text", "normalize"):
                    if cs.get("selected_text") != ps.get("selected_text"):
                        blockers.append(f"B5_SPLIT_MERGE_NORMALIZE:step_{idx}_{op_name}_altered_text_{sid}")
        prev_sels = cur_sels

    return blockers


def verify_case(case_spec: Dict[str, Any], candidate_output: Any) -> Tuple[bool, List[str], List[str]]:
    payload = case_spec["payload"]
    ops = payload.get("operations", [])
    blockers = _check_schema(candidate_output, len(ops))
    if blockers:
        return False, blockers, blockers

    blockers.extend(_check_invariants(candidate_output, payload))
    expected = run_independent_oracle(payload)
    diffs: List[str] = []
    bug_cls = case_spec.get("bug_class", "general")

    def _tag(detail: str) -> None:
        if bug_cls == "text_mutation":
            blockers.append(f"B4_TEXT_MUTATION_OFFSET:{detail}")
        elif bug_cls == "split_merge_normalize":
            blockers.append(f"B5_SPLIT_MERGE_NORMALIZE:{detail}")
        elif bug_cls == "tree_mutation":
            blockers.append(f"B6_TREE_INSERT_REMOVE:{detail}")
        elif bug_cls == "direction":
            blockers.append(f"B3_DIRECTION_AND_ANCHOR_FOCUS:{detail}")

    if candidate_output["text_content"] != expected["text_content"]:
        diffs.append(
            f"text_content: got={candidate_output['text_content']!r} exp={expected['text_content']!r}"
        )
        blockers.append("B6_TREE_INSERT_REMOVE:text_content_mismatch")

    if candidate_output["tree"] != expected["tree"]:
        diffs.append("tree_structure_mismatch")
        blockers.append("B6_TREE_INSERT_REMOVE:tree_mismatch")

    c_sels = candidate_output["selections"]
    e_sels = expected["selections"]
    if set(c_sels.keys()) != set(e_sels.keys()):
        diffs.append(f"selection_keys: got={sorted(c_sels)} exp={sorted(e_sels)}")
        blockers.append("B1_SCHEMA:selection_keys_mismatch")
    else:
        for sid, es in e_sels.items():
            cs = c_sels[sid]
            for fld in REQ_SEL_KEYS:
                if cs.get(fld) != es.get(fld):
                    diffs.append(f"sel[{sid}].{fld}: got={cs.get(fld)!r} exp={es.get(fld)!r}")
                    if fld in ("direction", "is_collapsed", "selected_text"):
                        blockers.append(f"B3_DIRECTION_AND_ANCHOR_FOCUS:final_{sid}_{fld}")
                    else:
                        _tag(f"final_{sid}_{fld}")

    # Step-by-step sentinel cross-check
    for idx, (cst, est) in enumerate(zip(candidate_output["steps"], expected["steps"])):
        if cst.get("op") != est.get("op"):
            diffs.append(f"step[{idx}].op: got={cst.get('op')} exp={est.get('op')}")
            blockers.append(f"B1_SCHEMA:step_{idx}_op_mismatch")
            continue
        cs_map = cst.get("selections", {})
        es_map = est.get("selections", {})
        if cs_map != es_map:
            for sid, es in es_map.items():
                cs = cs_map.get(sid, {})
                for fld in REQ_SEL_KEYS:
                    if cs.get(fld) != es.get(fld):
                        diffs.append(
                            f"step[{idx}]({est['op']}).{sid}.{fld}: got={cs.get(fld)!r} exp={es.get(fld)!r}"
                        )
                        if fld == "direction" and es.get("direction") == "backward" and cs.get("direction") == "forward":
                            blockers.append(f"B3_DIRECTION_AND_ANCHOR_FOCUS:step_{idx}_{sid}_inverted")
                        elif fld == "selected_text":
                            blockers.append(f"B3_DIRECTION_AND_ANCHOR_FOCUS:step_{idx}_{sid}_selected_text")
                        else:
                            _tag(f"step_{idx}_{sid}_{fld}")
                        break

    uniq: List[str] = list(dict.fromkeys(blockers))
    return (len(diffs) == 0 and len(uniq) == 0), uniq, diffs
