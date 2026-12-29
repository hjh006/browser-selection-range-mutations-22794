#!/usr/bin/env python3
"""Comprehensive self-test suite for W3C live Range & directional Selection mutations."""
from __future__ import annotations

import copy
import json
import random
import sys
import unittest
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

STARTER_DIR = Path(__file__).resolve().parent / "starter"
if str(STARTER_DIR) not in sys.path:
    sys.path.insert(0, str(STARTER_DIR))

import engine


def _assert_doc_invariants(tc: unittest.TestCase, doc: engine.Document) -> None:
    """Verify full tree integrity and zero dangling/out-of-bounds selection endpoints."""
    reachable: Dict[str, engine.Node] = {}

    def walk(node: engine.Node, expected_parent: engine.Node | None) -> None:
        tc.assertIs(node.parent, expected_parent)
        tc.assertNotIn(node.node_id, reachable)
        reachable[node.node_id] = node
        if node.node_type == "text":
            tc.assertEqual(node.children, [])
        for child in node.children:
            walk(child, node)

    walk(doc.root, None)
    tc.assertEqual(set(doc.nodes.keys()), set(reachable.keys()))
    for nid, node in reachable.items():
        tc.assertIs(doc.nodes[nid], node)

    for sid, sel in doc.selections.items():
        tc.assertIn(sel.anchor_node, doc.nodes, f"Dangling anchor in {sid}")
        tc.assertIn(sel.focus_node, doc.nodes, f"Dangling focus in {sid}")
        a_max = doc.nodes[sel.anchor_node].max_offset()
        f_max = doc.nodes[sel.focus_node].max_offset()
        tc.assertGreaterEqual(sel.anchor_offset, 0, f"Negative anchor offset in {sid}")
        tc.assertLessEqual(sel.anchor_offset, a_max, f"OOB anchor offset in {sid}")
        tc.assertGreaterEqual(sel.focus_offset, 0, f"Negative focus offset in {sid}")
        tc.assertLessEqual(sel.focus_offset, f_max, f"OOB focus offset in {sid}")

        snap = doc.snapshot_selection(sel)
        cmp_se = doc.compare_points(
            snap["start_node"], snap["start_offset"], snap["end_node"], snap["end_offset"]
        )
        tc.assertLessEqual(cmp_se, 0)
        if snap["direction"] == "forward":
            tc.assertFalse(snap["is_collapsed"])
            tc.assertEqual((snap["start_node"], snap["start_offset"]), (sel.anchor_node, sel.anchor_offset))
            tc.assertEqual((snap["end_node"], snap["end_offset"]), (sel.focus_node, sel.focus_offset))
        elif snap["direction"] == "backward":
            tc.assertFalse(snap["is_collapsed"])
            tc.assertEqual((snap["start_node"], snap["start_offset"]), (sel.focus_node, sel.focus_offset))
            tc.assertEqual((snap["end_node"], snap["end_offset"]), (sel.anchor_node, sel.anchor_offset))
        else:
            tc.assertEqual(snap["direction"], "none")
            tc.assertTrue(snap["is_collapsed"])
            tc.assertEqual((sel.anchor_node, sel.anchor_offset), (sel.focus_node, sel.focus_offset))
            tc.assertEqual(snap["selected_text"], "")


class TestCanonicalAndCharacterData(unittest.TestCase):
    def test_canonical_split_text_forward_and_backward(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "left", "type": "text", "text": "abcd"}],
            },
            "selections": [
                {"id": "fwd", "anchor_node": "left", "anchor_offset": 1, "focus_node": "left", "focus_offset": 3},
                {"id": "bwd", "anchor_node": "left", "anchor_offset": 3, "focus_node": "left", "focus_offset": 1},
                {"id": "caret_at_split", "anchor_node": "left", "anchor_offset": 2, "focus_node": "left", "focus_offset": 2},
            ],
            "operations": [
                {"op": "split_text", "node_id": "left", "offset": 2, "new_id": "right"}
            ],
        }
        out = engine.run(payload)
        self.assertEqual(out["text_content"], "abcd")

        fwd = out["selections"]["fwd"]
        self.assertEqual((fwd["anchor_node"], fwd["anchor_offset"]), ("left", 1))
        self.assertEqual((fwd["focus_node"], fwd["focus_offset"]), ("right", 1))
        self.assertEqual((fwd["start_node"], fwd["start_offset"]), ("left", 1))
        self.assertEqual((fwd["end_node"], fwd["end_offset"]), ("right", 1))
        self.assertEqual(fwd["direction"], "forward")
        self.assertFalse(fwd["is_collapsed"])
        self.assertEqual(fwd["selected_text"], "bc")

        bwd = out["selections"]["bwd"]
        self.assertEqual((bwd["anchor_node"], bwd["anchor_offset"]), ("right", 1))
        self.assertEqual((bwd["focus_node"], bwd["focus_offset"]), ("left", 1))
        self.assertEqual((bwd["start_node"], bwd["start_offset"]), ("left", 1))
        self.assertEqual((bwd["end_node"], bwd["end_offset"]), ("right", 1))
        self.assertEqual(bwd["direction"], "backward")
        self.assertFalse(bwd["is_collapsed"])
        self.assertEqual(bwd["selected_text"], "bc")

        caret = out["selections"]["caret_at_split"]
        self.assertEqual((caret["anchor_node"], caret["anchor_offset"]), ("left", 2))
        self.assertEqual((caret["focus_node"], caret["focus_offset"]), ("left", 2))
        self.assertEqual(caret["direction"], "none")
        self.assertTrue(caret["is_collapsed"])

    def test_insert_data_left_affinity_all_positions(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "t1", "type": "text", "text": "abcdef"}],
            },
            "selections": [
                {"id": "before", "anchor_node": "t1", "anchor_offset": 0, "focus_node": "t1", "focus_offset": 2},
                {"id": "at_start_fwd", "anchor_node": "t1", "anchor_offset": 2, "focus_node": "t1", "focus_offset": 5},
                {"id": "at_start_bwd", "anchor_node": "t1", "anchor_offset": 5, "focus_node": "t1", "focus_offset": 2},
                {"id": "caret_at", "anchor_node": "t1", "anchor_offset": 2, "focus_node": "t1", "focus_offset": 2},
                {"id": "strictly_after", "anchor_node": "t1", "anchor_offset": 4, "focus_node": "t1", "focus_offset": 3},
            ],
            "operations": [
                {"op": "insert_data", "node_id": "t1", "offset": 2, "text": "XYZ"},
            ],
        }
        out = engine.run(payload)
        self.assertEqual(out["text_content"], "abXYZcdef")

        # Ends at 2 (<= 2): left affinity keeps it at 2, does not absorb "XYZ"
        s_before = out["selections"]["before"]
        self.assertEqual((s_before["anchor_offset"], s_before["focus_offset"]), (0, 2))
        self.assertEqual(s_before["selected_text"], "ab")

        # Starts at 2 (<= 2), ends at 5 (> 2 -> 8): absorbs "XYZ"
        s_fwd = out["selections"]["at_start_fwd"]
        self.assertEqual((s_fwd["anchor_offset"], s_fwd["focus_offset"]), (2, 8))
        self.assertEqual(s_fwd["direction"], "forward")
        self.assertEqual(s_fwd["selected_text"], "XYZcde")

        # Backward mirror: anchor 5 -> 8, focus 2 -> 2
        s_bwd = out["selections"]["at_start_bwd"]
        self.assertEqual((s_bwd["anchor_offset"], s_bwd["focus_offset"]), (8, 2))
        self.assertEqual(s_bwd["direction"], "backward")
        self.assertEqual(s_bwd["selected_text"], "XYZcde")

        # Caret at 2 stays at 2 (left affinity)
        caret = out["selections"]["caret_at"]
        self.assertEqual((caret["anchor_offset"], caret["focus_offset"]), (2, 2))
        self.assertEqual(caret["direction"], "none")

        # Backward strictly after shifts both by +3
        s_after = out["selections"]["strictly_after"]
        self.assertEqual((s_after["anchor_offset"], s_after["focus_offset"]), (7, 6))
        self.assertEqual(s_after["direction"], "backward")
        self.assertEqual(s_after["selected_text"], "d")

    def test_delete_data_clamping_and_collapse(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "t1", "type": "text", "text": "0123456789"}],
            },
            "selections": [
                {"id": "engulfed_fwd", "anchor_node": "t1", "anchor_offset": 3, "focus_node": "t1", "focus_offset": 6},
                {"id": "engulfed_bwd", "anchor_node": "t1", "anchor_offset": 6, "focus_node": "t1", "focus_offset": 3},
                {"id": "exact_span_bwd", "anchor_node": "t1", "anchor_offset": 6, "focus_node": "t1", "focus_offset": 2},
                {"id": "overlap_left", "anchor_node": "t1", "anchor_offset": 1, "focus_node": "t1", "focus_offset": 4},
                {"id": "overlap_right_bwd", "anchor_node": "t1", "anchor_offset": 8, "focus_node": "t1", "focus_offset": 4},
                {"id": "spanning", "anchor_node": "t1", "anchor_offset": 9, "focus_node": "t1", "focus_offset": 1},
            ],
            "operations": [
                {"op": "delete_data", "node_id": "t1", "offset": 2, "count": 4},  # deletes "2345" -> "016789"
            ],
        }
        out = engine.run(payload)
        self.assertEqual(out["text_content"], "016789")

        for sid in ("engulfed_fwd", "engulfed_bwd", "exact_span_bwd"):
            s = out["selections"][sid]
            self.assertEqual((s["anchor_offset"], s["focus_offset"]), (2, 2))
            self.assertEqual(s["direction"], "none")
            self.assertTrue(s["is_collapsed"])
            self.assertEqual(s["selected_text"], "")

        ol = out["selections"]["overlap_left"]
        self.assertEqual((ol["anchor_offset"], ol["focus_offset"]), (1, 2))
        self.assertEqual(ol["direction"], "forward")
        self.assertEqual(ol["selected_text"], "1")

        or_bwd = out["selections"]["overlap_right_bwd"]
        self.assertEqual((or_bwd["anchor_offset"], or_bwd["focus_offset"]), (4, 2))
        self.assertEqual(or_bwd["direction"], "backward")
        self.assertEqual(or_bwd["selected_text"], "67")

        sp = out["selections"]["spanning"]
        self.assertEqual((sp["anchor_offset"], sp["focus_offset"]), (5, 1))
        self.assertEqual(sp["direction"], "backward")
        self.assertEqual(sp["selected_text"], "1678")

    def test_replace_data_count_clamping_and_boundaries(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "t1", "type": "text", "text": "abcdef"}],
            },
            "selections": [
                {"id": "inside_end", "anchor_node": "t1", "anchor_offset": 3, "focus_node": "t1", "focus_offset": 6},
                {"id": "from_start", "anchor_node": "t1", "anchor_offset": 0, "focus_node": "t1", "focus_offset": 6},
                {"id": "bwd_tail", "anchor_node": "t1", "anchor_offset": 6, "focus_node": "t1", "focus_offset": 1},
            ],
            "operations": [
                # count=999 must clamp to eff_count = 6 - 2 = 4; result = "abWXYZ"
                {"op": "replace_data", "node_id": "t1", "offset": 2, "count": 999, "text": "WXYZ"},
            ],
        }
        out = engine.run(payload)
        self.assertEqual(out["text_content"], "abWXYZ")

        s1 = out["selections"]["inside_end"]
        self.assertEqual((s1["anchor_offset"], s1["focus_offset"]), (2, 2))
        self.assertEqual(s1["direction"], "none")
        self.assertTrue(s1["is_collapsed"])

        s2 = out["selections"]["from_start"]
        self.assertEqual((s2["anchor_offset"], s2["focus_offset"]), (0, 2))
        self.assertEqual(s2["direction"], "forward")
        self.assertEqual(s2["selected_text"], "ab")

        s3 = out["selections"]["bwd_tail"]
        self.assertEqual((s3["anchor_offset"], s3["focus_offset"]), (2, 1))
        self.assertEqual(s3["direction"], "backward")
        self.assertEqual(s3["selected_text"], "b")

    def test_replace_data_middle_all_endpoint_zones(self) -> None:
        # "abcdef" replace(1, 2, "WXYZ") -> "aWXYZdef"
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "t1", "type": "text", "text": "abcdef"}],
            },
            "selections": [
                {"id": "s_0_6", "anchor_node": "t1", "anchor_offset": 0, "focus_node": "t1", "focus_offset": 6},
                {"id": "s_1_3", "anchor_node": "t1", "anchor_offset": 1, "focus_node": "t1", "focus_offset": 3},
                {"id": "s_3_5_bwd", "anchor_node": "t1", "anchor_offset": 5, "focus_node": "t1", "focus_offset": 3},
                {"id": "s_4_6", "anchor_node": "t1", "anchor_offset": 4, "focus_node": "t1", "focus_offset": 6},
            ],
            "operations": [
                {"op": "replace_data", "node_id": "t1", "offset": 1, "count": 2, "text": "WXYZ"},
            ],
        }
        out = engine.run(payload)
        self.assertEqual(out["text_content"], "aWXYZdef")
        self.assertEqual(out["selections"]["s_0_6"]["selected_text"], "aWXYZdef")
        self.assertEqual(out["selections"]["s_0_6"]["focus_offset"], 8)
        self.assertEqual(out["selections"]["s_1_3"]["direction"], "none")
        self.assertEqual((out["selections"]["s_1_3"]["anchor_offset"], out["selections"]["s_1_3"]["focus_offset"]), (1, 1))
        # bp=3 in (1, 3] -> 1; bp=5 > 3 -> 5 + 4 - 2 = 7
        s_3_5 = out["selections"]["s_3_5_bwd"]
        self.assertEqual((s_3_5["anchor_offset"], s_3_5["focus_offset"]), (7, 1))
        self.assertEqual(s_3_5["direction"], "backward")
        self.assertEqual(s_3_5["selected_text"], "WXYZde")
        s_4_6 = out["selections"]["s_4_6"]
        self.assertEqual((s_4_6["anchor_offset"], s_4_6["focus_offset"]), (6, 8))
        self.assertEqual(s_4_6["selected_text"], "ef")


class TestSplitMergeNormalize(unittest.TestCase):
    def test_split_text_parent_offsets_and_edge_offsets(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "t0", "type": "text", "text": "AA"},
                    {"id": "t1", "type": "text", "text": "BCDE"},
                    {"id": "t2", "type": "text", "text": "FF"},
                ],
            },
            "selections": [
                {"id": "elem_exact", "anchor_node": "root", "anchor_offset": 1, "focus_node": "root", "focus_offset": 2},
                {"id": "elem_after_bwd", "anchor_node": "root", "anchor_offset": 3, "focus_node": "root", "focus_offset": 2},
                {"id": "mixed_end", "anchor_node": "t1", "anchor_offset": 1, "focus_node": "root", "focus_offset": 2},
                {"id": "split0_sel", "anchor_node": "t1", "anchor_offset": 0, "focus_node": "t1", "focus_offset": 4},
            ],
            "operations": [
                {"op": "split_text", "node_id": "t1", "offset": 0, "new_id": "t1_r"},
                {"op": "split_text", "node_id": "t1_r", "offset": 4, "new_id": "t1_empty"},
            ],
        }
        out = engine.run(payload)
        # After first split (t1 at idx 1, offset 0): [t0, t1(""), t1_r("BCDE"), t2]
        step0 = out["steps"][0]["selections"]
        self.assertEqual((step0["elem_exact"]["anchor_offset"], step0["elem_exact"]["focus_offset"]), (1, 3))
        self.assertEqual(step0["elem_exact"]["selected_text"], "BCDE")
        self.assertEqual((step0["elem_after_bwd"]["anchor_offset"], step0["elem_after_bwd"]["focus_offset"]), (4, 3))
        self.assertEqual(step0["elem_after_bwd"]["direction"], "backward")
        self.assertEqual(step0["elem_after_bwd"]["selected_text"], "FF")
        self.assertEqual((step0["mixed_end"]["anchor_node"], step0["mixed_end"]["anchor_offset"]), ("t1_r", 1))
        self.assertEqual((step0["mixed_end"]["focus_node"], step0["mixed_end"]["focus_offset"]), ("root", 3))
        self.assertEqual(step0["mixed_end"]["selected_text"], "CDE")
        self.assertEqual((step0["split0_sel"]["anchor_node"], step0["split0_sel"]["anchor_offset"]), ("t1", 0))
        self.assertEqual((step0["split0_sel"]["focus_node"], step0["split0_sel"]["focus_offset"]), ("t1_r", 4))
        self.assertEqual(step0["split0_sel"]["selected_text"], "BCDE")

        # After second split (t1_r at idx 2, offset 4): [t0, t1(""), t1_r("BCDE"), t1_empty(""), t2]
        step1 = out["steps"][1]["selections"]
        self.assertEqual((step1["elem_exact"]["anchor_offset"], step1["elem_exact"]["focus_offset"]), (1, 4))
        self.assertEqual(step1["elem_exact"]["selected_text"], "BCDE")
        self.assertEqual((step1["elem_after_bwd"]["anchor_offset"], step1["elem_after_bwd"]["focus_offset"]), (5, 4))
        self.assertEqual(step1["elem_after_bwd"]["selected_text"], "FF")
        self.assertEqual((step1["split0_sel"]["focus_node"], step1["split0_sel"]["focus_offset"]), ("t1_r", 4))

    def test_merge_text_all_boundary_cases_and_roundtrip(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "t0", "type": "text", "text": "X"},
                    {"id": "left", "type": "text", "text": "ab"},
                    {"id": "right", "type": "text", "text": "cd"},
                    {"id": "t3", "type": "text", "text": "Y"},
                ],
            },
            "selections": [
                {"id": "cross_fwd", "anchor_node": "left", "anchor_offset": 1, "focus_node": "right", "focus_offset": 1},
                {"id": "cross_bwd", "anchor_node": "right", "anchor_offset": 1, "focus_node": "left", "focus_offset": 1},
                {"id": "inter_boundary_fwd", "anchor_node": "root", "anchor_offset": 2, "focus_node": "right", "focus_offset": 2},
                {"id": "inter_boundary_bwd", "anchor_node": "root", "anchor_offset": 2, "focus_node": "left", "focus_offset": 1},
                {"id": "zero_gap_bwd", "anchor_node": "right", "anchor_offset": 0, "focus_node": "left", "focus_offset": 2},
                {"id": "elem_wrap", "anchor_node": "root", "anchor_offset": 1, "focus_node": "root", "focus_offset": 3},
                {"id": "after_parent", "anchor_node": "root", "anchor_offset": 4, "focus_node": "root", "focus_offset": 3},
            ],
            "operations": [
                {"op": "merge_text", "left_id": "left", "right_id": "right"},
                {"op": "split_text", "node_id": "left", "offset": 2, "new_id": "right"},
            ],
        }
        out = engine.run(payload)
        s0 = out["steps"][0]["selections"]

        self.assertEqual((s0["cross_fwd"]["anchor_node"], s0["cross_fwd"]["anchor_offset"]), ("left", 1))
        self.assertEqual((s0["cross_fwd"]["focus_node"], s0["cross_fwd"]["focus_offset"]), ("left", 3))
        self.assertEqual(s0["cross_fwd"]["direction"], "forward")
        self.assertEqual(s0["cross_fwd"]["selected_text"], "bc")

        self.assertEqual((s0["cross_bwd"]["anchor_node"], s0["cross_bwd"]["anchor_offset"]), ("left", 3))
        self.assertEqual((s0["cross_bwd"]["focus_node"], s0["cross_bwd"]["focus_offset"]), ("left", 1))
        self.assertEqual(s0["cross_bwd"]["direction"], "backward")
        self.assertEqual(s0["cross_bwd"]["selected_text"], "bc")

        # (root, 2) -> (left, 2)
        self.assertEqual((s0["inter_boundary_fwd"]["anchor_node"], s0["inter_boundary_fwd"]["anchor_offset"]), ("left", 2))
        self.assertEqual((s0["inter_boundary_fwd"]["focus_node"], s0["inter_boundary_fwd"]["focus_offset"]), ("left", 4))
        self.assertEqual(s0["inter_boundary_fwd"]["selected_text"], "cd")

        self.assertEqual((s0["inter_boundary_bwd"]["anchor_node"], s0["inter_boundary_bwd"]["anchor_offset"]), ("left", 2))
        self.assertEqual((s0["inter_boundary_bwd"]["focus_node"], s0["inter_boundary_bwd"]["focus_offset"]), ("left", 1))
        self.assertEqual(s0["inter_boundary_bwd"]["direction"], "backward")
        self.assertEqual(s0["inter_boundary_bwd"]["selected_text"], "b")

        # Zero-width gap between (left, 2) and (right, 0) collapses cleanly to (left, 2)
        self.assertEqual((s0["zero_gap_bwd"]["anchor_node"], s0["zero_gap_bwd"]["anchor_offset"]), ("left", 2))
        self.assertEqual(s0["zero_gap_bwd"]["direction"], "none")
        self.assertTrue(s0["zero_gap_bwd"]["is_collapsed"])

        self.assertEqual((s0["elem_wrap"]["anchor_offset"], s0["elem_wrap"]["focus_offset"]), (1, 2))
        self.assertEqual(s0["elem_wrap"]["selected_text"], "abcd")

        self.assertEqual((s0["after_parent"]["anchor_offset"], s0["after_parent"]["focus_offset"]), (3, 2))
        self.assertEqual(s0["after_parent"]["direction"], "backward")
        self.assertEqual(s0["after_parent"]["selected_text"], "Y")

        # Round-trip re-splitting at 2 restores exact cross_fwd / cross_bwd endpoints
        s1 = out["steps"][1]["selections"]
        self.assertEqual((s1["cross_fwd"]["anchor_node"], s1["cross_fwd"]["anchor_offset"]), ("left", 1))
        self.assertEqual((s1["cross_fwd"]["focus_node"], s1["cross_fwd"]["focus_offset"]), ("right", 1))
        self.assertEqual((s1["cross_bwd"]["anchor_node"], s1["cross_bwd"]["anchor_offset"]), ("right", 1))
        self.assertEqual((s1["cross_bwd"]["focus_node"], s1["cross_bwd"]["focus_offset"]), ("left", 1))
        self.assertEqual(s1["cross_bwd"]["direction"], "backward")

    def test_normalize_leading_middle_trailing_empties_and_nested_elements(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "e0", "type": "text", "text": ""},
                    {"id": "e1", "type": "text", "text": ""},
                    {"id": "t1", "type": "text", "text": "AB"},
                    {"id": "e2", "type": "text", "text": ""},
                    {"id": "t2", "type": "text", "text": "CD"},
                    {"id": "e3", "type": "text", "text": ""},
                    {
                        "id": "span",
                        "type": "element",
                        "tag": "span",
                        "children": [
                            {"id": "se0", "type": "text", "text": ""},
                            {"id": "st1", "type": "text", "text": "EF"},
                            {"id": "st2", "type": "text", "text": "GH"},
                        ],
                    },
                    {"id": "e4", "type": "text", "text": ""},
                    {"id": "t3", "type": "text", "text": "IJ"},
                    {"id": "t4", "type": "text", "text": "KL"},
                ],
            },
            "selections": [
                {"id": "on_leading_empty", "anchor_node": "e0", "anchor_offset": 0, "focus_node": "e1", "focus_offset": 0},
                {"id": "from_leading_to_t2", "anchor_node": "e1", "anchor_offset": 0, "focus_node": "t2", "focus_offset": 1},
                {"id": "bwd_across_runs", "anchor_node": "t4", "anchor_offset": 1, "focus_node": "t2", "focus_offset": 1},
                {"id": "in_span_bwd", "anchor_node": "st2", "anchor_offset": 2, "focus_node": "se0", "focus_offset": 0},
                {"id": "elem_between_e2_t2", "anchor_node": "root", "anchor_offset": 4, "focus_node": "root", "focus_offset": 10},
                {"id": "trailing_empty", "anchor_node": "e3", "anchor_offset": 0, "focus_node": "e4", "focus_offset": 0},
            ],
            "operations": [{"op": "normalize"}],
        }
        out = engine.run(payload)
        self.assertEqual(out["text_content"], "ABCDEFGHIJKL")
        # Root children should be: [t1("ABCD"), span([st1("EFGH")]), t3("IJKL")]
        root_children = out["tree"]["children"]
        self.assertEqual([c["id"] for c in root_children], ["t1", "span", "t3"])
        self.assertEqual(root_children[0]["text"], "ABCD")
        self.assertEqual([c["id"] for c in root_children[1]["children"]], ["st1"])
        self.assertEqual(root_children[1]["children"][0]["text"], "EFGH")
        self.assertEqual(root_children[2]["text"], "IJKL")

        sels = out["selections"]
        # Both leading empties collapsed to (root, 0)
        self.assertEqual((sels["on_leading_empty"]["anchor_node"], sels["on_leading_empty"]["anchor_offset"]), ("root", 0))
        self.assertEqual(sels["on_leading_empty"]["direction"], "none")
        self.assertTrue(sels["on_leading_empty"]["is_collapsed"])

        # e1 -> (root, 0), t2@1 -> (t1, 3), text = "ABC"
        self.assertEqual((sels["from_leading_to_t2"]["anchor_node"], sels["from_leading_to_t2"]["anchor_offset"]), ("root", 0))
        self.assertEqual((sels["from_leading_to_t2"]["focus_node"], sels["from_leading_to_t2"]["focus_offset"]), ("t1", 3))
        self.assertEqual(sels["from_leading_to_t2"]["direction"], "forward")
        self.assertEqual(sels["from_leading_to_t2"]["selected_text"], "ABC")

        # Backward across element barrier preserved!
        self.assertEqual((sels["bwd_across_runs"]["anchor_node"], sels["bwd_across_runs"]["anchor_offset"]), ("t3", 3))
        self.assertEqual((sels["bwd_across_runs"]["focus_node"], sels["bwd_across_runs"]["focus_offset"]), ("t1", 3))
        self.assertEqual(sels["bwd_across_runs"]["direction"], "backward")
        self.assertEqual(sels["bwd_across_runs"]["selected_text"], "DEFGHIJK")

        # Inside span: st2@2 -> (st1, 4), se0@0 -> (span, 0)
        self.assertEqual((sels["in_span_bwd"]["anchor_node"], sels["in_span_bwd"]["anchor_offset"]), ("st1", 4))
        self.assertEqual((sels["in_span_bwd"]["focus_node"], sels["in_span_bwd"]["focus_offset"]), ("span", 0))
        self.assertEqual(sels["in_span_bwd"]["direction"], "backward")
        self.assertEqual(sels["in_span_bwd"]["selected_text"], "EFGH")

        # (root, 4) was between e2 and t2 -> (t1, 2); (root, 10) -> (root, 3)
        self.assertEqual((sels["elem_between_e2_t2"]["anchor_node"], sels["elem_between_e2_t2"]["anchor_offset"]), ("t1", 2))
        self.assertEqual((sels["elem_between_e2_t2"]["focus_node"], sels["elem_between_e2_t2"]["focus_offset"]), ("root", 3))
        self.assertEqual(sels["elem_between_e2_t2"]["selected_text"], "CDEFGHIJKL")

        # e3 absorbed into t1 at offset 4; e4 removed to (root, 2) (right after span)
        self.assertEqual((sels["trailing_empty"]["anchor_node"], sels["trailing_empty"]["anchor_offset"]), ("t1", 4))
        self.assertEqual((sels["trailing_empty"]["focus_node"], sels["trailing_empty"]["focus_offset"]), ("root", 2))
        self.assertEqual(sels["trailing_empty"]["selected_text"], "EFGH")

    def test_normalize_subtree_only_and_text_target_noop(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "a", "type": "text", "text": "1"},
                    {"id": "b", "type": "text", "text": "2"},
                    {
                        "id": "sub",
                        "type": "element",
                        "tag": "p",
                        "children": [
                            {"id": "se", "type": "text", "text": ""},
                            {"id": "s1", "type": "text", "text": "3"},
                            {"id": "s2", "type": "text", "text": "4"},
                        ],
                    },
                ],
            },
            "selections": [
                {"id": "sel", "anchor_node": "s2", "anchor_offset": 1, "focus_node": "b", "focus_offset": 0}
            ],
            "operations": [
                {"op": "normalize", "node_id": "a"},
                {"op": "normalize", "node_id": "sub"},
            ],
        }
        out = engine.run(payload)
        # a and b remain separate under root; sub normalized to [s1("34")]
        self.assertEqual([c["id"] for c in out["tree"]["children"]], ["a", "b", "sub"])
        self.assertEqual([c["id"] for c in out["tree"]["children"][2]["children"]], ["s1"])
        sel = out["selections"]["sel"]
        self.assertEqual((sel["anchor_node"], sel["anchor_offset"]), ("s1", 2))
        self.assertEqual((sel["focus_node"], sel["focus_offset"]), ("b", 0))
        self.assertEqual(sel["direction"], "backward")
        self.assertEqual(sel["selected_text"], "234")


class TestInsertAndRemoveNode(unittest.TestCase):
    def test_insert_node_left_affinity_and_subtree(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "t0", "type": "text", "text": "AA"},
                    {"id": "t1", "type": "text", "text": "BB"},
                ],
            },
            "selections": [
                {"id": "before_idx", "anchor_node": "root", "anchor_offset": 0, "focus_node": "root", "focus_offset": 1},
                {"id": "at_idx_fwd", "anchor_node": "root", "anchor_offset": 1, "focus_node": "root", "focus_offset": 2},
                {"id": "at_idx_bwd", "anchor_node": "root", "anchor_offset": 2, "focus_node": "root", "focus_offset": 1},
                {"id": "caret_at_idx", "anchor_node": "root", "anchor_offset": 1, "focus_node": "root", "focus_offset": 1},
            ],
            "operations": [
                {
                    "op": "insert_node",
                    "parent_id": "root",
                    "index": 1,
                    "node": {
                        "id": "mid",
                        "type": "element",
                        "tag": "b",
                        "children": [{"id": "mt", "type": "text", "text": "XX"}],
                    },
                },
                {"op": "extend_selection", "id": "caret_at_idx", "focus_node": "mt", "focus_offset": 1},
            ],
        }
        out = engine.run(payload)
        s0 = out["steps"][0]["selections"]

        self.assertEqual((s0["before_idx"]["anchor_offset"], s0["before_idx"]["focus_offset"]), (0, 1))
        self.assertEqual(s0["before_idx"]["selected_text"], "AA")

        self.assertEqual((s0["at_idx_fwd"]["anchor_offset"], s0["at_idx_fwd"]["focus_offset"]), (1, 3))
        self.assertEqual(s0["at_idx_fwd"]["direction"], "forward")
        self.assertEqual(s0["at_idx_fwd"]["selected_text"], "XXBB")

        self.assertEqual((s0["at_idx_bwd"]["anchor_offset"], s0["at_idx_bwd"]["focus_offset"]), (3, 1))
        self.assertEqual(s0["at_idx_bwd"]["direction"], "backward")
        self.assertEqual(s0["at_idx_bwd"]["selected_text"], "XXBB")

        self.assertEqual((s0["caret_at_idx"]["anchor_offset"], s0["caret_at_idx"]["focus_offset"]), (1, 1))
        self.assertEqual(s0["caret_at_idx"]["direction"], "none")

        # After extending into newly inserted subtree
        s1 = out["steps"][1]["selections"]["caret_at_idx"]
        self.assertEqual(s1["direction"], "forward")
        self.assertEqual(s1["selected_text"], "X")

    def test_remove_deep_subtree_all_endpoint_combinations(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "left", "type": "text", "text": "LL"},
                    {
                        "id": "sec",
                        "type": "element",
                        "tag": "section",
                        "children": [
                            {
                                "id": "p1",
                                "type": "element",
                                "tag": "p",
                                "children": [
                                    {"id": "d1", "type": "text", "text": "DEEP1"},
                                    {"id": "d2", "type": "text", "text": "DEEP2"},
                                ],
                            }
                        ],
                    },
                    {"id": "right", "type": "text", "text": "RR"},
                ],
            },
            "selections": [
                {"id": "both_in_fwd", "anchor_node": "d1", "anchor_offset": 1, "focus_node": "d2", "focus_offset": 3},
                {"id": "both_in_bwd", "anchor_node": "d2", "anchor_offset": 3, "focus_node": "p1", "focus_offset": 0},
                {"id": "exact_parent_bwd", "anchor_node": "root", "anchor_offset": 2, "focus_node": "root", "focus_offset": 1},
                {"id": "left_to_in_fwd", "anchor_node": "left", "anchor_offset": 1, "focus_node": "d1", "focus_offset": 2},
                {"id": "in_to_left_bwd", "anchor_node": "d1", "anchor_offset": 2, "focus_node": "left", "focus_offset": 1},
                {"id": "in_to_right_fwd", "anchor_node": "sec", "anchor_offset": 0, "focus_node": "right", "focus_offset": 1},
                {"id": "right_to_in_bwd", "anchor_node": "right", "anchor_offset": 1, "focus_node": "d2", "focus_offset": 1},
                {"id": "spanning_parent", "anchor_node": "root", "anchor_offset": 0, "focus_node": "root", "focus_offset": 3},
                {"id": "after_parent", "anchor_node": "root", "anchor_offset": 2, "focus_node": "root", "focus_offset": 3},
            ],
            "operations": [
                {"op": "remove_node", "node_id": "sec"},
                # Reusing removed ID must work cleanly with no stale pointers
                {"op": "insert_node", "parent_id": "root", "index": 1, "node": {"id": "sec", "type": "text", "text": "NEW"}},
            ],
        }
        out = engine.run(payload)
        s0 = out["steps"][0]["selections"]

        for sid in ("both_in_fwd", "both_in_bwd", "exact_parent_bwd"):
            s = s0[sid]
            self.assertEqual((s["anchor_node"], s["anchor_offset"]), ("root", 1))
            self.assertEqual((s["focus_node"], s["focus_offset"]), ("root", 1))
            self.assertEqual(s["direction"], "none")
            self.assertTrue(s["is_collapsed"])

        self.assertEqual((s0["left_to_in_fwd"]["anchor_node"], s0["left_to_in_fwd"]["anchor_offset"]), ("left", 1))
        self.assertEqual((s0["left_to_in_fwd"]["focus_node"], s0["left_to_in_fwd"]["focus_offset"]), ("root", 1))
        self.assertEqual(s0["left_to_in_fwd"]["direction"], "forward")
        self.assertEqual(s0["left_to_in_fwd"]["selected_text"], "L")

        self.assertEqual((s0["in_to_left_bwd"]["anchor_node"], s0["in_to_left_bwd"]["anchor_offset"]), ("root", 1))
        self.assertEqual((s0["in_to_left_bwd"]["focus_node"], s0["in_to_left_bwd"]["focus_offset"]), ("left", 1))
        self.assertEqual(s0["in_to_left_bwd"]["direction"], "backward")
        self.assertEqual(s0["in_to_left_bwd"]["selected_text"], "L")

        self.assertEqual((s0["in_to_right_fwd"]["anchor_node"], s0["in_to_right_fwd"]["anchor_offset"]), ("root", 1))
        self.assertEqual((s0["in_to_right_fwd"]["focus_node"], s0["in_to_right_fwd"]["focus_offset"]), ("right", 1))
        self.assertEqual(s0["in_to_right_fwd"]["direction"], "forward")
        self.assertEqual(s0["in_to_right_fwd"]["selected_text"], "R")

        self.assertEqual((s0["right_to_in_bwd"]["anchor_node"], s0["right_to_in_bwd"]["anchor_offset"]), ("right", 1))
        self.assertEqual((s0["right_to_in_bwd"]["focus_node"], s0["right_to_in_bwd"]["focus_offset"]), ("root", 1))
        self.assertEqual(s0["right_to_in_bwd"]["direction"], "backward")
        self.assertEqual(s0["right_to_in_bwd"]["selected_text"], "R")

        self.assertEqual((s0["spanning_parent"]["anchor_offset"], s0["spanning_parent"]["focus_offset"]), (0, 2))
        self.assertEqual(s0["spanning_parent"]["selected_text"], "LLRR")

        self.assertEqual((s0["after_parent"]["anchor_offset"], s0["after_parent"]["focus_offset"]), (1, 2))
        self.assertEqual(s0["after_parent"]["selected_text"], "RR")

        # Step 1 re-inserted node with id "sec"
        self.assertEqual(out["text_content"], "LLNEWRR")
        self.assertEqual(out["selections"]["both_in_fwd"]["anchor_node"], "root")
        self.assertEqual(out["selections"]["both_in_fwd"]["anchor_offset"], 1)


class TestUnicodeAndEdgeCases(unittest.TestCase):
    def test_unicode_codepoint_offsets_emoji_cjk_combining(self) -> None:
        # 6 codepoints: 'a', '😀', '中', 'e', '\u0301', '🚀'
        text = "a😀中e\u0301🚀"
        self.assertEqual(len(text), 6)
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "u1", "type": "text", "text": text}],
            },
            "selections": [
                {"id": "fwd", "anchor_node": "u1", "anchor_offset": 1, "focus_node": "u1", "focus_offset": 5},
                {"id": "bwd", "anchor_node": "u1", "anchor_offset": 5, "focus_node": "u1", "focus_offset": 1},
            ],
            "operations": [
                {"op": "split_text", "node_id": "u1", "offset": 3, "new_id": "u2"},
                {"op": "insert_data", "node_id": "u1", "offset": 2, "text": "🌟"},
                {"op": "replace_data", "node_id": "u2", "offset": 0, "count": 2, "text": "é"},
                {"op": "merge_text", "left_id": "u1", "right_id": "u2"},
            ],
        }
        out = engine.run(payload)
        # Step 0: u1="a😀中", u2="e\u0301🚀"; fwd=(u1,1)->(u2,2) "😀中e\u0301"
        s0 = out["steps"][0]["selections"]
        self.assertEqual(s0["fwd"]["selected_text"], "😀中e\u0301")
        self.assertEqual(s0["bwd"]["selected_text"], "😀中e\u0301")
        self.assertEqual(s0["bwd"]["direction"], "backward")

        # Step 1: u1="a😀🌟中"; fwd anchor stays 1, focus (u2,2) -> "😀🌟中e\u0301"
        s1 = out["steps"][1]["selections"]
        self.assertEqual(s1["fwd"]["selected_text"], "😀🌟中e\u0301")

        # Step 2: u2 replace(0, 2, "é") -> "é🚀"; focus at (u2, 2) clamps to (u2, 0)!
        s2 = out["steps"][2]["selections"]
        self.assertEqual((s2["fwd"]["focus_node"], s2["fwd"]["focus_offset"]), ("u2", 0))
        self.assertEqual(s2["fwd"]["selected_text"], "😀🌟中")
        self.assertEqual((s2["bwd"]["anchor_node"], s2["bwd"]["anchor_offset"]), ("u2", 0))
        self.assertEqual(s2["bwd"]["direction"], "backward")

        # Step 3: merge u1("a😀🌟中", len=4) + u2("é🚀") -> "a😀🌟中é🚀"
        s3 = out["steps"][3]["selections"]
        self.assertEqual(out["text_content"], "a😀🌟中é🚀")
        self.assertEqual((s3["fwd"]["anchor_node"], s3["fwd"]["anchor_offset"]), ("u1", 1))
        self.assertEqual((s3["fwd"]["focus_node"], s3["fwd"]["focus_offset"]), ("u1", 4))
        self.assertEqual(s3["fwd"]["selected_text"], "😀🌟中")
        self.assertEqual((s3["bwd"]["anchor_node"], s3["bwd"]["anchor_offset"]), ("u1", 4))
        self.assertEqual((s3["bwd"]["focus_node"], s3["bwd"]["focus_offset"]), ("u1", 1))
        self.assertEqual(s3["bwd"]["direction"], "backward")

    def test_error_validation_and_atomicity(self) -> None:
        root = engine._parse_node(
            {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "t1", "type": "text", "text": "hi"},
                    {"id": "e1", "type": "element", "tag": "span", "children": []},
                    {"id": "t2", "type": "text", "text": "yo"},
                ],
            }
        )
        doc = engine.Document(root)
        doc.set_selection("s1", "root", 1, "root", 3)

        # Atomic duplicate subtree ID rejection: "fresh" must NOT be leaked into doc.nodes
        with self.assertRaises(ValueError):
            doc.insert_node(
                "root",
                0,
                {
                    "id": "fresh",
                    "type": "element",
                    "tag": "div",
                    "children": [{"id": "t1", "type": "text", "text": "dup"}],
                },
            )
        self.assertNotIn("fresh", doc.nodes)
        self.assertEqual(len(doc.root.children), 3)
        self.assertEqual((doc.selections["s1"].anchor_offset, doc.selections["s1"].focus_offset), (1, 3))

        # Internal duplicate inside inserted subtree
        with self.assertRaises(ValueError):
            doc.insert_node(
                "root",
                0,
                {
                    "id": "dup_in",
                    "type": "element",
                    "tag": "div",
                    "children": [{"id": "dup_in", "type": "text", "text": "x"}],
                },
            )
        self.assertNotIn("dup_in", doc.nodes)

        # Non-adjacent merge_text
        with self.assertRaises(ValueError):
            doc.merge_text("t1", "t2")
        # Remove root
        with self.assertRaises(ValueError):
            doc.remove_node("root")
        # Split element
        with self.assertRaises(ValueError):
            doc.split_text("e1", 0, "new1")
        # Invalid replace_data offset
        with self.assertRaises(ValueError):
            doc.replace_data("t1", 3, 1, "x")
        _assert_doc_invariants(self, doc)

    def test_determinism_and_input_immutability(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "t1", "type": "text", "text": "hello world"},
                    {"id": "em", "type": "element", "tag": "em", "children": [{"id": "t2", "type": "text", "text": "!!"}]},
                ],
            },
            "selections": [
                {"id": "s1", "anchor_node": "t2", "anchor_offset": 1, "focus_node": "t1", "focus_offset": 2}
            ],
            "operations": [
                {"op": "split_text", "node_id": "t1", "offset": 5, "new_id": "t1b"},
                {"op": "insert_data", "node_id": "t1b", "offset": 1, "text": "DOM "},
                {"op": "remove_node", "node_id": "em"},
                {"op": "normalize"},
            ],
        }
        snapshot_before = copy.deepcopy(payload)
        out1 = engine.run(payload)
        out2 = engine.run(payload)
        self.assertEqual(payload, snapshot_before)
        self.assertEqual(
            json.dumps(out1, sort_keys=True, ensure_ascii=False),
            json.dumps(out2, sort_keys=True, ensure_ascii=False),
        )

    def test_empty_text_nodes_split_merge_replace_and_all_empty_normalize(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "e1", "type": "text", "text": ""},
                    {"id": "e2", "type": "text", "text": "abc"},
                ],
            },
            "selections": [
                {"id": "s_empty_to_e2", "anchor_node": "e1", "anchor_offset": 0, "focus_node": "e2", "focus_offset": 2},
                {"id": "s_bwd_boundary", "anchor_node": "e2", "anchor_offset": 2, "focus_node": "root", "focus_offset": 1},
                {"id": "s_after_all", "anchor_node": "root", "anchor_offset": 2, "focus_node": "root", "focus_offset": 2},
            ],
            "operations": [
                # Split empty text node at 0: [e1(""), e1b(""), e2("abc")]
                {"op": "split_text", "node_id": "e1", "offset": 0, "new_id": "e1b"},
                # Merge two empty text nodes: [e1(""), e2("abc")]
                {"op": "merge_text", "left_id": "e1", "right_id": "e1b"},
                # Merge empty left with non-empty right: [e1("abc")]
                {"op": "merge_text", "left_id": "e1", "right_id": "e2"},
                # Replace at end of text with oversized count (eff_count=0): "abcXYZ"
                {"op": "replace_data", "node_id": "e1", "offset": 3, "count": 10, "text": "XYZ"},
                # Delete everything -> e1("")
                {"op": "delete_data", "node_id": "e1", "offset": 0, "count": 100},
                # Add another empty text node and normalize all-empty container -> []
                {"op": "insert_node", "parent_id": "root", "index": 1, "node": {"id": "e3", "type": "text", "text": ""}},
                {"op": "normalize"},
            ],
        }
        out = engine.run(payload)
        # Step 2: after merging empty e1("") + e2("abc") -> e1("abc")
        s2 = out["steps"][2]["selections"]
        self.assertEqual((s2["s_empty_to_e2"]["anchor_node"], s2["s_empty_to_e2"]["anchor_offset"]), ("e1", 0))
        self.assertEqual((s2["s_empty_to_e2"]["focus_node"], s2["s_empty_to_e2"]["focus_offset"]), ("e1", 2))
        self.assertEqual(s2["s_empty_to_e2"]["selected_text"], "ab")
        self.assertEqual((s2["s_bwd_boundary"]["anchor_node"], s2["s_bwd_boundary"]["anchor_offset"]), ("e1", 2))
        self.assertEqual((s2["s_bwd_boundary"]["focus_node"], s2["s_bwd_boundary"]["focus_offset"]), ("e1", 0))
        self.assertEqual(s2["s_bwd_boundary"]["direction"], "backward")
        self.assertEqual((s2["s_after_all"]["anchor_node"], s2["s_after_all"]["anchor_offset"]), ("root", 1))

        # Final state: root has 0 children, all selections safely at ("root", 0)
        self.assertEqual(out["tree"]["children"], [])
        self.assertEqual(out["text_content"], "")
        for sid, sel in out["selections"].items():
            self.assertEqual((sel["anchor_node"], sel["anchor_offset"]), ("root", 0), sid)
            self.assertEqual((sel["focus_node"], sel["focus_offset"]), ("root", 0), sid)
            self.assertEqual(sel["direction"], "none", sid)
            self.assertTrue(sel["is_collapsed"], sid)

    def test_remove_first_last_and_only_child_bounds(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "c0", "type": "text", "text": "A"},
                    {"id": "c1", "type": "text", "text": "B"},
                    {"id": "c2", "type": "text", "text": "C"},
                ],
            },
            "selections": [
                {"id": "full_bwd", "anchor_node": "root", "anchor_offset": 3, "focus_node": "root", "focus_offset": 0},
                {"id": "tail", "anchor_node": "c2", "anchor_offset": 1, "focus_node": "root", "focus_offset": 3},
            ],
            "operations": [
                {"op": "remove_node", "node_id": "c2"},  # remove last child -> [c0, c1]
                {"op": "remove_node", "node_id": "c0"},  # remove first child -> [c1]
                {"op": "remove_node", "node_id": "c1"},  # remove only child -> []
            ],
        }
        out = engine.run(payload)
        # After removing c2 (old_idx=2): full_bwd=(root,2)->(root,0) "AB"; tail collapses to (root,2)
        s0 = out["steps"][0]["selections"]
        self.assertEqual((s0["full_bwd"]["anchor_offset"], s0["full_bwd"]["focus_offset"]), (2, 0))
        self.assertEqual(s0["full_bwd"]["direction"], "backward")
        self.assertEqual(s0["full_bwd"]["selected_text"], "AB")
        self.assertEqual((s0["tail"]["anchor_offset"], s0["tail"]["focus_offset"]), (2, 2))
        self.assertEqual(s0["tail"]["direction"], "none")

        # After removing c0 (old_idx=0): full_bwd=(root,1)->(root,0) "B"; tail=(root,1)
        s1 = out["steps"][1]["selections"]
        self.assertEqual((s1["full_bwd"]["anchor_offset"], s1["full_bwd"]["focus_offset"]), (1, 0))
        self.assertEqual(s1["full_bwd"]["direction"], "backward")
        self.assertEqual(s1["full_bwd"]["selected_text"], "B")
        self.assertEqual((s1["tail"]["anchor_offset"], s1["tail"]["focus_offset"]), (1, 1))

        # After removing c1 (only child, old_idx=0): all collapse to (root, 0)
        s2 = out["steps"][2]["selections"]
        for sid in ("full_bwd", "tail"):
            self.assertEqual((s2[sid]["anchor_offset"], s2[sid]["focus_offset"]), (0, 0))
            self.assertEqual(s2[sid]["direction"], "none")
            self.assertTrue(s2[sid]["is_collapsed"])


class TestPropertyBasedFuzz(unittest.TestCase):
    def test_seeded_randomized_mutation_invariants(self) -> None:
        """Execute 500 randomized DOM & selection ops across 12 live selections and check W3C invariants after every step."""
        rng = random.Random(22794)
        alphabet = ["a", "b", "c", "中", "文", "😀", "🚀", "e", "\u0301", " "]

        root = engine._parse_node(
            {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "t0", "type": "text", "text": "alpha😀"},
                    {
                        "id": "p1",
                        "type": "element",
                        "tag": "p",
                        "children": [
                            {"id": "t1", "type": "text", "text": "beta中文"},
                            {"id": "t2", "type": "text", "text": ""},
                            {"id": "t3", "type": "text", "text": "gamma"},
                        ],
                    },
                    {"id": "t4", "type": "text", "text": "delta"},
                ],
            }
        )
        doc = engine.Document(root)
        next_id_counter = 100

        def random_point() -> Tuple[str, int]:
            nid = rng.choice(sorted(doc.nodes.keys()))
            node = doc.nodes[nid]
            return nid, rng.randint(0, node.max_offset())

        def rand_text(max_len: int = 5) -> str:
            return "".join(rng.choice(alphabet) for _ in range(rng.randint(0, max_len)))

        # Create 12 diverse selections (forward, backward, collapsed)
        for i in range(12):
            an, ao = random_point()
            if i % 4 == 0:
                fn, fo = an, ao
            else:
                fn, fo = random_point()
            doc.set_selection(f"sel_{i}", an, ao, fn, fo)

        _assert_doc_invariants(self, doc)

        for step in range(500):
            before_snaps = doc.snapshot_all_selections()
            before_text = doc.text_content()

            text_nodes = [doc.nodes[k] for k in sorted(doc.nodes.keys()) if doc.nodes[k].node_type == "text"]
            elem_nodes = [doc.nodes[k] for k in sorted(doc.nodes.keys()) if doc.nodes[k].node_type == "element"]
            removable_nodes = [doc.nodes[k] for k in sorted(doc.nodes.keys()) if doc.nodes[k].parent is not None]

            # Find adjacent text pairs for merge_text
            adj_text_pairs: List[Tuple[str, str]] = []
            for en in elem_nodes:
                for idx in range(len(en.children) - 1):
                    if en.children[idx].node_type == "text" and en.children[idx + 1].node_type == "text":
                        adj_text_pairs.append((en.children[idx].node_id, en.children[idx + 1].node_id))

            op_choices = ["insert_node", "normalize", "collapse_selection", "extend_selection", "set_selection"]
            if text_nodes:
                op_choices.extend(["insert_data", "delete_data", "replace_data", "split_text", "split_text"])
            if adj_text_pairs:
                op_choices.extend(["merge_text", "merge_text"])
            if len(removable_nodes) > 2:
                op_choices.append("remove_node")

            op = rng.choice(op_choices)
            is_dom_mutation = op not in ("collapse_selection", "extend_selection", "set_selection")

            if op == "insert_data":
                tn = rng.choice(text_nodes)
                doc.insert_data(tn.node_id, rng.randint(0, len(tn.text)), rand_text(4))
            elif op == "delete_data":
                tn = rng.choice(text_nodes)
                off = rng.randint(0, len(tn.text))
                cnt = rng.randint(0, len(tn.text) + 3)
                doc.delete_data(tn.node_id, off, cnt)
            elif op == "replace_data":
                tn = rng.choice(text_nodes)
                off = rng.randint(0, len(tn.text))
                cnt = rng.randint(0, len(tn.text) + 2)
                doc.replace_data(tn.node_id, off, cnt, rand_text(4))
            elif op == "split_text":
                tn = rng.choice(text_nodes)
                off = rng.randint(0, len(tn.text))
                new_id = f"n{next_id_counter}"
                next_id_counter += 1
                doc.split_text(tn.node_id, off, new_id)
            elif op == "merge_text":
                lid, rid = rng.choice(adj_text_pairs)
                doc.merge_text(lid, rid)
            elif op == "normalize":
                target = None if rng.random() < 0.6 else rng.choice(elem_nodes).node_id
                doc.normalize(target)
            elif op == "insert_node":
                parent = rng.choice(elem_nodes)
                idx = rng.randint(0, len(parent.children))
                nid = f"n{next_id_counter}"
                next_id_counter += 1
                if rng.random() < 0.65:
                    spec: Dict[str, Any] = {"id": nid, "type": "text", "text": rand_text(4)}
                else:
                    cid = f"n{next_id_counter}"
                    next_id_counter += 1
                    spec = {
                        "id": nid,
                        "type": "element",
                        "tag": rng.choice(["span", "em", "b", "p"]),
                        "children": [{"id": cid, "type": "text", "text": rand_text(3)}] if rng.random() < 0.7 else [],
                    }
                doc.insert_node(parent.node_id, idx, spec)
            elif op == "remove_node":
                victim = rng.choice(removable_nodes)
                doc.remove_node(victim.node_id)
            elif op == "collapse_selection":
                sid = rng.choice(sorted(doc.selections.keys()))
                doc.collapse_selection(sid, to=rng.choice(["start", "end", "anchor", "focus"]))
            elif op == "extend_selection":
                sid = rng.choice(sorted(doc.selections.keys()))
                fn, fo = random_point()
                doc.extend_selection(sid, fn, fo)
            elif op == "set_selection":
                sid = rng.choice(sorted(doc.selections.keys()))
                an, ao = random_point()
                fn, fo = random_point()
                doc.set_selection(sid, an, ao, fn, fo)

            _assert_doc_invariants(self, doc)
            after_snaps = doc.snapshot_all_selections()

            if is_dom_mutation:
                for sid, b in before_snaps.items():
                    a = after_snaps[sid]
                    # Direction monotonicity across ALL DOM mutations
                    if b["direction"] == "forward":
                        self.assertIn(a["direction"], ("forward", "none"), f"Step {step} ({op}) inverted forward -> {a['direction']}")
                    elif b["direction"] == "backward":
                        self.assertIn(a["direction"], ("backward", "none"), f"Step {step} ({op}) inverted backward -> {a['direction']}")
                    else:
                        self.assertEqual(a["direction"], "none", f"Step {step} ({op}) un-collapsed none -> {a['direction']}")

                    # split_text MUST strictly preserve selected_text, direction, and is_collapsed
                    if op == "split_text":
                        self.assertEqual(a["selected_text"], b["selected_text"], f"Step {step} split_text changed text")
                        self.assertEqual(a["direction"], b["direction"], f"Step {step} split_text changed direction")
                        self.assertEqual(a["is_collapsed"], b["is_collapsed"], f"Step {step} split_text changed collapse")

                    # merge_text and normalize MUST preserve text_content and selected_text
                    if op in ("merge_text", "normalize"):
                        self.assertEqual(doc.text_content(), before_text)
                        self.assertEqual(a["selected_text"], b["selected_text"], f"Step {step} {op} changed selected_text")
                        if b["selected_text"]:
                            self.assertEqual(a["direction"], b["direction"], f"Step {step} {op} changed non-empty direction")
                            self.assertFalse(a["is_collapsed"])


if __name__ == "__main__":
    unittest.main()
