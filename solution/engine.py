#!/usr/bin/env python3
"""Deterministic DOM Live Range & Directional Selection Mutation Engine.

Reference implementation for ClawHunt Order #22794 (Bid #99648 · B6 Feature
Implementation · Browser Engine · Expert). Pure Python 3.12 standard library only.
"""
from __future__ import annotations

import copy
import json
import sys
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple


@dataclass
class Node:
    node_id: str
    node_type: str  # "element" or "text"
    tag: str = ""
    text: str = ""
    children: List[Node] = field(default_factory=list)
    parent: Optional[Node] = None

    def max_offset(self) -> int:
        if self.node_type == "text":
            return len(self.text)
        return len(self.children)


@dataclass
class Selection:
    sel_id: str
    anchor_node: str
    anchor_offset: int
    focus_node: str
    focus_offset: int


class Document:
    """In-memory DOM tree with live W3C directional Selections & Ranges."""

    def __init__(self, root: Node) -> None:
        self.root: Node = root
        self.nodes: Dict[str, Node] = {}
        self.selections: Dict[str, Selection] = {}
        self._register_subtree(root)

    def _register_subtree(self, node: Node) -> None:
        if node.node_id in self.nodes:
            raise ValueError(f"Duplicate node id: {node.node_id}")
        self.nodes[node.node_id] = node
        for child in node.children:
            child.parent = node
            self._register_subtree(child)

    def _unregister_subtree(self, node: Node) -> List[str]:
        removed: List[str] = [node.node_id]
        self.nodes.pop(node.node_id, None)
        for child in node.children:
            removed.extend(self._unregister_subtree(child))
        return removed

    def get_node(self, node_id: str) -> Node:
        if node_id not in self.nodes:
            raise ValueError(f"Unknown or detached node id: {node_id}")
        return self.nodes[node_id]

    def validate_point(self, node_id: str, offset: int) -> None:
        node = self.get_node(node_id)
        if not isinstance(offset, int) or offset < 0 or offset > node.max_offset():
            raise ValueError(
                f"Offset {offset} out of bounds for node '{node_id}' (max {node.max_offset()})"
            )

    def path_to_root(self, node: Node) -> List[Node]:
        path: List[Node] = []
        cur: Optional[Node] = node
        while cur is not None:
            path.append(cur)
            cur = cur.parent
        path.reverse()
        return path

    def compare_points(self, node_a_id: str, off_a: int, node_b_id: str, off_b: int) -> int:
        """Compare two boundary points in W3C DOM §5.2 tree order (-1, 0, +1)."""
        if node_a_id == node_b_id:
            if off_a < off_b:
                return -1
            if off_a > off_b:
                return 1
            return 0

        node_a = self.get_node(node_a_id)
        node_b = self.get_node(node_b_id)
        path_a = self.path_to_root(node_a)
        path_b = self.path_to_root(node_b)

        min_len = min(len(path_a), len(path_b))
        idx = 0
        while idx < min_len and path_a[idx] is path_b[idx]:
            idx += 1

        if idx == len(path_a):
            child_idx = node_a.children.index(path_b[idx])
            return -1 if off_a <= child_idx else 1

        if idx == len(path_b):
            child_idx = node_b.children.index(path_a[idx])
            return 1 if off_b <= child_idx else -1

        lca = path_a[idx - 1]
        pos_a = lca.children.index(path_a[idx])
        pos_b = lca.children.index(path_b[idx])
        return -1 if pos_a < pos_b else 1

    def iter_text_nodes(self, node: Optional[Node] = None) -> List[Node]:
        cur = self.root if node is None else node
        if cur.node_type == "text":
            return [cur]
        out: List[Node] = []
        for child in cur.children:
            out.extend(self.iter_text_nodes(child))
        return out

    def text_content(self) -> str:
        return "".join(t.text for t in self.iter_text_nodes())

    def extract_selected_text(
        self, start_node: str, start_offset: int, end_node: str, end_offset: int
    ) -> str:
        if start_node == end_node and start_offset == end_offset:
            return ""
        chunks: List[str] = []
        for tnode in self.iter_text_nodes():
            tid = tnode.node_id
            if tid == start_node and tid == end_node:
                chunks.append(tnode.text[start_offset:end_offset])
                break
            if tid == start_node:
                lo = start_offset
            else:
                if self.compare_points(tid, 0, start_node, start_offset) < 0:
                    continue
                lo = 0

            if tid == end_node:
                hi = end_offset
            else:
                if self.compare_points(tid, 0, end_node, end_offset) > 0:
                    continue
                hi = len(tnode.text)

            chunks.append(tnode.text[lo:hi])
        return "".join(chunks)

    def snapshot_selection(self, sel: Selection) -> Dict[str, Any]:
        self.validate_point(sel.anchor_node, sel.anchor_offset)
        self.validate_point(sel.focus_node, sel.focus_offset)

        cmp_val = self.compare_points(
            sel.anchor_node, sel.anchor_offset, sel.focus_node, sel.focus_offset
        )
        if cmp_val < 0:
            direction = "forward"
            start_n, start_o = sel.anchor_node, sel.anchor_offset
            end_n, end_o = sel.focus_node, sel.focus_offset
        elif cmp_val > 0:
            direction = "backward"
            start_n, start_o = sel.focus_node, sel.focus_offset
            end_n, end_o = sel.anchor_node, sel.anchor_offset
        else:
            direction = "none"
            start_n, start_o = sel.anchor_node, sel.anchor_offset
            end_n, end_o = sel.focus_node, sel.focus_offset

        return {
            "id": sel.sel_id,
            "anchor_node": sel.anchor_node,
            "anchor_offset": sel.anchor_offset,
            "focus_node": sel.focus_node,
            "focus_offset": sel.focus_offset,
            "start_node": start_n,
            "start_offset": start_o,
            "end_node": end_n,
            "end_offset": end_o,
            "direction": direction,
            "is_collapsed": cmp_val == 0,
            "selected_text": self.extract_selected_text(start_n, start_o, end_n, end_o),
        }

    def snapshot_all_selections(self) -> Dict[str, Dict[str, Any]]:
        return {
            sid: self.snapshot_selection(self.selections[sid])
            for sid in sorted(self.selections.keys())
        }

    # --- Live boundary-point adjustment hooks (W3C DOM §4.2.4, §4.4, §4.10, §4.11) ---

    def _update_all_endpoints(
        self, transform: Callable[[str, int], Tuple[str, int]]
    ) -> None:
        """Apply a monotonic boundary-point transform independently to anchor & focus."""
        for sel in self.selections.values():
            new_a = transform(sel.anchor_node, sel.anchor_offset)
            new_f = transform(sel.focus_node, sel.focus_offset)
            sel.anchor_node, sel.anchor_offset = new_a
            sel.focus_node, sel.focus_offset = new_f

    def _on_replace_data(
        self, node_id: str, offset: int, eff_count: int, insert_len: int
    ) -> None:
        """W3C DOM §4.10 CharacterData.replaceData live range adjustment."""

        def _adjust(bp_node: str, bp_offset: int) -> Tuple[str, int]:
            if bp_node != node_id:
                return bp_node, bp_offset
            if offset < bp_offset <= offset + eff_count:
                return bp_node, offset
            elif bp_offset > offset + eff_count:
                return bp_node, bp_offset + insert_len - eff_count
            return bp_node, bp_offset

        self._update_all_endpoints(_adjust)

    def _on_split_text(
        self, node_id: str, parent_id: str, old_idx: int, split_offset: int, new_id: str
    ) -> None:
        """W3C DOM §4.11 Text.splitText live range adjustment."""

        def _adjust(bp_node: str, bp_offset: int) -> Tuple[str, int]:
            if bp_node == node_id and bp_offset > split_offset:
                return new_id, bp_offset - split_offset
            if bp_node == parent_id and bp_offset > old_idx:
                return parent_id, bp_offset + 1
            return bp_node, bp_offset

        self._update_all_endpoints(_adjust)

    def _on_merge_text(
        self, left_id: str, right_id: str, parent_id: str, right_idx: int, left_len: int
    ) -> None:
        """W3C DOM §4.4 contiguous text merge live range adjustment."""

        def _adjust(bp_node: str, bp_offset: int) -> Tuple[str, int]:
            if bp_node == right_id:
                return left_id, left_len + bp_offset
            if bp_node == parent_id:
                if bp_offset == right_idx:
                    return left_id, left_len
                if bp_offset > right_idx:
                    return parent_id, bp_offset - 1
            return bp_node, bp_offset

        self._update_all_endpoints(_adjust)

    def _on_insert_node(self, parent_id: str, index: int) -> None:
        """W3C DOM §4.2.4 Node insert live range adjustment."""

        def _adjust(bp_node: str, bp_offset: int) -> Tuple[str, int]:
            if bp_node == parent_id and bp_offset > index:
                return parent_id, bp_offset + 1
            return bp_node, bp_offset

        self._update_all_endpoints(_adjust)

    def _on_remove_node(
        self, node_id: str, parent_id: str, old_idx: int, removed_ids: Set[str]
    ) -> None:
        """W3C DOM §4.2.4 Node remove live range adjustment."""

        def _adjust(bp_node: str, bp_offset: int) -> Tuple[str, int]:
            if bp_node in removed_ids:
                return parent_id, old_idx
            if bp_node == parent_id and bp_offset > old_idx:
                return parent_id, bp_offset - 1
            return bp_node, bp_offset

        self._update_all_endpoints(_adjust)

    # --- Static selection operations ---

    def set_selection(
        self,
        sel_id: str,
        anchor_node: str,
        anchor_offset: int,
        focus_node: str,
        focus_offset: int,
    ) -> None:
        self.validate_point(anchor_node, anchor_offset)
        self.validate_point(focus_node, focus_offset)
        self.selections[sel_id] = Selection(
            sel_id=sel_id,
            anchor_node=anchor_node,
            anchor_offset=anchor_offset,
            focus_node=focus_node,
            focus_offset=focus_offset,
        )

    def collapse_selection(self, sel_id: str, to: str = "start") -> None:
        if sel_id not in self.selections:
            raise ValueError(f"Unknown selection id: {sel_id}")
        sel = self.selections[sel_id]
        snap = self.snapshot_selection(sel)
        if to == "start":
            target: Tuple[str, int] = (snap["start_node"], snap["start_offset"])
        elif to == "end":
            target = (snap["end_node"], snap["end_offset"])
        elif to == "anchor":
            target = (sel.anchor_node, sel.anchor_offset)
        elif to == "focus":
            target = (sel.focus_node, sel.focus_offset)
        else:
            raise ValueError(f"Invalid collapse target: {to}")
        sel.anchor_node, sel.anchor_offset = target
        sel.focus_node, sel.focus_offset = target

    def extend_selection(self, sel_id: str, focus_node: str, focus_offset: int) -> None:
        if sel_id not in self.selections:
            raise ValueError(f"Unknown selection id: {sel_id}")
        self.validate_point(focus_node, focus_offset)
        sel = self.selections[sel_id]
        sel.focus_node = focus_node
        sel.focus_offset = focus_offset

    def remove_selection(self, sel_id: str) -> None:
        self.selections.pop(sel_id, None)

    # --- Live-tracked DOM mutation operations ---

    def replace_data(self, node_id: str, offset: int, count: int, text: str) -> None:
        node = self.get_node(node_id)
        if node.node_type != "text":
            raise ValueError(f"replace_data requires a text node: {node_id}")
        if offset < 0 or offset > len(node.text) or count < 0:
            raise ValueError(f"Invalid replace_data range ({offset}, {count}) on '{node_id}'")
        eff_count = min(count, len(node.text) - offset)
        node.text = node.text[:offset] + text + node.text[offset + eff_count :]
        self._on_replace_data(node_id, offset, eff_count, len(text))

    def insert_data(self, node_id: str, offset: int, text: str) -> None:
        self.replace_data(node_id, offset, 0, text)

    def delete_data(self, node_id: str, offset: int, count: int) -> None:
        self.replace_data(node_id, offset, count, "")

    def split_text(self, node_id: str, offset: int, new_id: str) -> None:
        node = self.get_node(node_id)
        if node.node_type != "text":
            raise ValueError(f"split_text requires a text node: {node_id}")
        if node.parent is None:
            raise ValueError(f"Cannot split root node: {node_id}")
        if offset < 0 or offset > len(node.text):
            raise ValueError(f"Invalid split offset {offset} for '{node_id}'")
        if not new_id or new_id in self.nodes:
            raise ValueError(f"Invalid or duplicate new_id: {new_id}")
        parent = node.parent
        old_idx = parent.children.index(node)
        right_text = node.text[offset:]
        node.text = node.text[:offset]
        new_node = Node(node_id=new_id, node_type="text", text=right_text, parent=parent)
        parent.children.insert(old_idx + 1, new_node)
        self.nodes[new_id] = new_node
        self._on_split_text(node_id, parent.node_id, old_idx, offset, new_id)

    def merge_text(self, left_id: str, right_id: str) -> None:
        left = self.get_node(left_id)
        right = self.get_node(right_id)
        if left.node_type != "text" or right.node_type != "text":
            raise ValueError(f"merge_text requires two text nodes: {left_id}, {right_id}")
        if left.parent is None or left.parent is not right.parent:
            raise ValueError(f"merge_text nodes must share a parent: {left_id}, {right_id}")
        parent = left.parent
        left_idx = parent.children.index(left)
        right_idx = parent.children.index(right)
        if right_idx != left_idx + 1:
            raise ValueError(f"merge_text nodes must be adjacent siblings: {left_id}, {right_id}")
        left_len = len(left.text)
        left.text = left.text + right.text
        parent.children.pop(right_idx)
        right.parent = None
        self.nodes.pop(right_id, None)
        self._on_merge_text(left_id, right_id, parent.node_id, right_idx, left_len)

    def insert_node(self, parent_id: str, index: int, node_spec: Dict[str, Any]) -> None:
        parent = self.get_node(parent_id)
        if parent.node_type != "element":
            raise ValueError(f"insert_node parent must be an element: {parent_id}")
        if index < 0 or index > len(parent.children):
            raise ValueError(f"insert_node index {index} out of bounds for '{parent_id}'")
        new_node = _parse_node(node_spec)
        self._register_subtree(new_node)
        new_node.parent = parent
        parent.children.insert(index, new_node)
        self._on_insert_node(parent_id, index)

    def remove_node(self, node_id: str) -> None:
        node = self.get_node(node_id)
        if node.parent is None:
            raise ValueError(f"Cannot remove root node: {node_id}")
        parent = node.parent
        old_idx = parent.children.index(node)
        parent.children.pop(old_idx)
        node.parent = None
        removed_ids = set(self._unregister_subtree(node))
        self._on_remove_node(node_id, parent.node_id, old_idx, removed_ids)

    def normalize(self, node_id: Optional[str] = None) -> None:
        target = self.root if node_id is None else self.get_node(node_id)
        if target.node_type != "element":
            return
        self._normalize_element(target)

    def _normalize_element(self, elem: Node) -> None:
        i = 0
        while i < len(elem.children):
            child = elem.children[i]
            if child.node_type == "element":
                self._normalize_element(child)
                i += 1
            elif len(child.text) == 0:
                self.remove_node(child.node_id)
            else:
                while i + 1 < len(elem.children) and elem.children[i + 1].node_type == "text":
                    self.merge_text(child.node_id, elem.children[i + 1].node_id)
                i += 1


def _parse_node(spec: Dict[str, Any]) -> Node:
    node_id = str(spec["id"])
    node_type = str(spec["type"])
    if node_type == "text":
        return Node(node_id=node_id, node_type="text", text=str(spec.get("text", "")))
    if node_type == "element":
        children = [_parse_node(c) for c in spec.get("children", [])]
        return Node(
            node_id=node_id,
            node_type="element",
            tag=str(spec.get("tag", "div")),
            children=children,
        )
    raise ValueError(f"Unsupported node type: {node_type}")


def _serialize_node(node: Node) -> Dict[str, Any]:
    if node.node_type == "text":
        return {"id": node.node_id, "type": "text", "text": node.text}
    return {
        "id": node.node_id,
        "type": "element",
        "tag": node.tag,
        "children": [_serialize_node(c) for c in node.children],
    }


def _apply_operation(doc: Document, op_spec: Dict[str, Any]) -> str:
    op = str(op_spec["op"])
    if op == "set_selection":
        doc.set_selection(
            sel_id=str(op_spec["id"]),
            anchor_node=str(op_spec["anchor_node"]),
            anchor_offset=int(op_spec["anchor_offset"]),
            focus_node=str(op_spec["focus_node"]),
            focus_offset=int(op_spec["focus_offset"]),
        )
    elif op == "collapse_selection":
        doc.collapse_selection(
            sel_id=str(op_spec["id"]),
            to=str(op_spec.get("to", "start")),
        )
    elif op == "extend_selection":
        doc.extend_selection(
            sel_id=str(op_spec["id"]),
            focus_node=str(op_spec["focus_node"]),
            focus_offset=int(op_spec["focus_offset"]),
        )
    elif op == "remove_selection":
        doc.remove_selection(sel_id=str(op_spec["id"]))
    elif op == "insert_data":
        doc.insert_data(
            node_id=str(op_spec["node_id"]),
            offset=int(op_spec["offset"]),
            text=str(op_spec["text"]),
        )
    elif op == "delete_data":
        doc.delete_data(
            node_id=str(op_spec["node_id"]),
            offset=int(op_spec["offset"]),
            count=int(op_spec["count"]),
        )
    elif op == "replace_data":
        doc.replace_data(
            node_id=str(op_spec["node_id"]),
            offset=int(op_spec["offset"]),
            count=int(op_spec["count"]),
            text=str(op_spec["text"]),
        )
    elif op == "split_text":
        doc.split_text(
            node_id=str(op_spec["node_id"]),
            offset=int(op_spec["offset"]),
            new_id=str(op_spec["new_id"]),
        )
    elif op == "merge_text":
        doc.merge_text(
            left_id=str(op_spec["left_id"]),
            right_id=str(op_spec["right_id"]),
        )
    elif op == "normalize":
        raw_id = op_spec.get("node_id")
        doc.normalize(node_id=None if raw_id is None else str(raw_id))
    elif op == "insert_node":
        doc.insert_node(
            parent_id=str(op_spec["parent_id"]),
            index=int(op_spec["index"]),
            node_spec=op_spec["node"],
        )
    elif op == "remove_node":
        doc.remove_node(node_id=str(op_spec["node_id"]))
    else:
        raise ValueError(f"Unknown operation: {op}")
    return op


def run(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Execute DOM and Selection operations and return final state and step snapshots."""
    data = copy.deepcopy(payload)
    root = _parse_node(data["tree"])
    if root.node_type != "element":
        raise ValueError("Document root must be an element node")
    doc = Document(root)

    for sel_spec in data.get("selections", []):
        doc.set_selection(
            sel_id=str(sel_spec["id"]),
            anchor_node=str(sel_spec["anchor_node"]),
            anchor_offset=int(sel_spec["anchor_offset"]),
            focus_node=str(sel_spec["focus_node"]),
            focus_offset=int(sel_spec["focus_offset"]),
        )

    steps: List[Dict[str, Any]] = []
    for idx, op_spec in enumerate(data.get("operations", [])):
        op_name = _apply_operation(doc, op_spec)
        steps.append(
            {
                "step": idx,
                "op": op_name,
                "selections": doc.snapshot_all_selections(),
            }
        )

    return {
        "status": "ok",
        "tree": _serialize_node(doc.root),
        "text_content": doc.text_content(),
        "selections": doc.snapshot_all_selections(),
        "steps": steps,
    }


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python3 engine.py <payload.json>")
    with open(sys.argv[1], "r", encoding="utf-8") as fh:
        payload = json.load(fh)
    print(json.dumps(run(payload), indent=2, sort_keys=True, ensure_ascii=False))


if __name__ == "__main__":
    main()
