#!/usr/bin/env python3
"""Hidden evaluation benchmark suite (44 cases: 20 core, 18 edge, 6 legacy) for Order #22794 / Bid #99648."""
from __future__ import annotations

from typing import Any, Dict, List


def _el(nid: str, tag: str, children: List[Dict[str, Any]]) -> Dict[str, Any]:
    return {"id": nid, "type": "element", "tag": tag, "children": children}


def _tx(nid: str, text: str) -> Dict[str, Any]:
    return {"id": nid, "type": "text", "text": text}


def _sel(sid: str, an: str, ao: int, fn: str, fo: int) -> Dict[str, Any]:
    return {
        "id": sid,
        "anchor_node": an,
        "anchor_offset": ao,
        "focus_node": fn,
        "focus_offset": fo,
    }


CASES: List[Dict[str, Any]] = [
    # =========================================================================
    # CORE CASES (20 cases — 40 pts functional_correctness)
    # =========================================================================
    {
        "id": "core_01_bid99648_canonical_abcd_split2_fwd_and_bwd",
        "category": "core",
        "bug_class": "split_merge_normalize",
        "payload": {
            "tree": _el("root", "div", [_tx("left", "abcd")]),
            "selections": [
                _sel("fwd", "left", 1, "left", 3),
                _sel("bwd", "left", 3, "left", 1),
            ],
            "operations": [
                {"op": "split_text", "node_id": "left", "offset": 2, "new_id": "right"},
            ],
        },
    },
    {
        "id": "core_02_insert_data_inside_forward_selection",
        "category": "core",
        "bug_class": "text_mutation",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "hello world")]),
            "selections": [_sel("s1", "t1", 2, "t1", 9)],
            "operations": [
                {"op": "insert_data", "node_id": "t1", "offset": 5, "text": " DOM"},
            ],
        },
    },
    {
        "id": "core_03_insert_data_inside_backward_selection",
        "category": "core",
        "bug_class": "direction",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "hello world")]),
            "selections": [_sel("bwd", "t1", 9, "t1", 2)],
            "operations": [
                {"op": "insert_data", "node_id": "t1", "offset": 5, "text": " DOM"},
                {"op": "insert_data", "node_id": "t1", "offset": 0, "text": ">> "},
            ],
        },
    },
    {
        "id": "core_04_insert_data_exact_boundary_affinity",
        "category": "core",
        "bug_class": "text_mutation",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "abcdef")]),
            "selections": [
                _sel("at_start_fwd", "t1", 2, "t1", 5),
                _sel("at_end_fwd", "t1", 0, "t1", 2),
                _sel("at_focus_bwd", "t1", 5, "t1", 2),
                _sel("at_anchor_bwd", "t1", 2, "t1", 0),
                _sel("caret", "t1", 2, "t1", 2),
            ],
            "operations": [
                {"op": "insert_data", "node_id": "t1", "offset": 2, "text": "XYZ"},
            ],
        },
    },
    {
        "id": "core_05_delete_data_middle_forward_and_backward",
        "category": "core",
        "bug_class": "text_mutation",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "0123456789")]),
            "selections": [
                _sel("fwd", "t1", 1, "t1", 9),
                _sel("bwd", "t1", 9, "t1", 1),
            ],
            "operations": [
                {"op": "delete_data", "node_id": "t1", "offset": 3, "count": 4},
            ],
        },
    },
    {
        "id": "core_06_delete_data_partial_overlap_start_and_end",
        "category": "core",
        "bug_class": "text_mutation",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "abcdefghij")]),
            "selections": [
                _sel("overlap_start_fwd", "t1", 2, "t1", 7),
                _sel("overlap_start_bwd", "t1", 7, "t1", 2),
                _sel("overlap_end_fwd", "t1", 1, "t1", 6),
                _sel("overlap_end_bwd", "t1", 6, "t1", 1),
            ],
            "operations": [
                {"op": "delete_data", "node_id": "t1", "offset": 1, "count": 3},
                {"op": "delete_data", "node_id": "t1", "offset": 2, "count": 3},
            ],
        },
    },
    {
        "id": "core_07_delete_data_exact_and_superset_collapse",
        "category": "core",
        "bug_class": "direction",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "abcdefgh")]),
            "selections": [
                _sel("exact_fwd", "t1", 2, "t1", 6),
                _sel("exact_bwd", "t1", 6, "t1", 2),
                _sel("inner_bwd", "t1", 5, "t1", 3),
            ],
            "operations": [
                {"op": "delete_data", "node_id": "t1", "offset": 2, "count": 4},
            ],
        },
    },
    {
        "id": "core_08_replace_data_atomic_preserves_backward",
        "category": "core",
        "bug_class": "direction",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "abcdefgh")]),
            "selections": [
                _sel("bwd_span", "t1", 7, "t1", 3),
                _sel("bwd_collapse", "t1", 4, "t1", 2),
            ],
            "operations": [
                {"op": "replace_data", "node_id": "t1", "offset": 2, "count": 2, "text": "QRSTU"},
            ],
        },
    },
    {
        "id": "core_09_replace_data_endpoint_at_offset_plus_count",
        "category": "core",
        "bug_class": "text_mutation",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "abcdef")]),
            "selections": [
                _sel("at_del_end_fwd", "t1", 4, "t1", 6),
                _sel("at_del_end_bwd", "t1", 5, "t1", 4),
                _sel("caret_at_del_end", "t1", 4, "t1", 4),
            ],
            "operations": [
                {"op": "replace_data", "node_id": "t1", "offset": 2, "count": 2, "text": "WXYZ"},
            ],
        },
    },
    {
        "id": "core_10_split_text_at_exact_anchor_focus_boundary",
        "category": "core",
        "bug_class": "split_merge_normalize",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "01234567")]),
            "selections": [
                _sel("fwd_start_at_split", "t1", 4, "t1", 7),
                _sel("fwd_end_at_split", "t1", 1, "t1", 4),
                _sel("bwd_focus_at_split", "t1", 7, "t1", 4),
                _sel("bwd_anchor_at_split", "t1", 4, "t1", 1),
                _sel("caret_at_split", "t1", 4, "t1", 4),
            ],
            "operations": [
                {"op": "split_text", "node_id": "t1", "offset": 4, "new_id": "t2"},
            ],
        },
    },
    {
        "id": "core_11_split_text_updates_parent_element_offsets",
        "category": "core",
        "bug_class": "split_merge_normalize",
        "payload": {
            "tree": _el("root", "div", [_tx("t0", "AA"), _tx("t1", "BBBB"), _tx("t2", "CC")]),
            "selections": [
                _sel("before", "root", 0, "root", 1),
                _sel("enclose_t1_fwd", "root", 1, "root", 2),
                _sel("enclose_t1_bwd", "root", 2, "root", 1),
                _sel("after_t1", "root", 2, "root", 3),
                _sel("all", "root", 0, "root", 3),
            ],
            "operations": [
                {"op": "split_text", "node_id": "t1", "offset": 2, "new_id": "t1_r"},
            ],
        },
    },
    {
        "id": "core_12_merge_text_forward_and_backward_cross_siblings",
        "category": "core",
        "bug_class": "split_merge_normalize",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "hello"), _tx("t2", " world"), _tx("t3", "!")]),
            "selections": [
                _sel("fwd_cross", "t1", 2, "t2", 4),
                _sel("bwd_cross", "t2", 4, "t1", 2),
                _sel("in_right_bwd", "t2", 6, "t2", 1),
                _sel("after_t2", "root", 2, "root", 3),
            ],
            "operations": [
                {"op": "merge_text", "left_id": "t1", "right_id": "t2"},
            ],
        },
    },
    {
        "id": "core_13_merge_text_parent_boundary_between_siblings",
        "category": "core",
        "bug_class": "split_merge_normalize",
        "payload": {
            "tree": _el("root", "div", [_tx("t0", "X"), _tx("t1", "hello"), _tx("t2", " world"), _tx("t3", "Y")]),
            "selections": [
                _sel("left_only_fwd", "root", 1, "root", 2),
                _sel("left_only_bwd", "root", 2, "root", 1),
                _sel("right_only_fwd", "root", 2, "root", 3),
                _sel("right_only_bwd", "root", 3, "root", 2),
                _sel("both_nodes", "root", 1, "root", 3),
                _sel("caret_between", "root", 2, "root", 2),
            ],
            "operations": [
                {"op": "merge_text", "left_id": "t1", "right_id": "t2"},
            ],
        },
    },
    {
        "id": "core_14_normalize_three_contiguous_text_nodes",
        "category": "core",
        "bug_class": "split_merge_normalize",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "ab"), _tx("t2", "cde"), _tx("t3", "fghi")]),
            "selections": [
                _sel("fwd_1_to_3", "t1", 1, "t3", 2),
                _sel("bwd_3_to_2", "t3", 3, "t2", 1),
                _sel("between_2_3", "root", 2, "root", 3),
                _sel("end_all", "root", 0, "root", 3),
            ],
            "operations": [{"op": "normalize"}],
        },
    },
    {
        "id": "core_15_normalize_empty_text_nodes_leading_middle_trailing",
        "category": "core",
        "bug_class": "split_merge_normalize",
        "payload": {
            "tree": _el(
                "root",
                "div",
                [_tx("e0", ""), _tx("t1", "ab"), _tx("e1", ""), _tx("t2", "cd"), _tx("e2", "")],
            ),
            "selections": [
                _sel("bwd_t2_to_e0", "t2", 1, "e0", 0),
                _sel("fwd_e1_to_e2", "e1", 0, "e2", 0),
                _sel("caret_e0", "e0", 0, "e0", 0),
                _sel("elem_end", "root", 0, "root", 5),
            ],
            "operations": [{"op": "normalize"}],
        },
    },
    {
        "id": "core_16_remove_node_relocates_anchor_or_focus_separately",
        "category": "core",
        "bug_class": "tree_mutation",
        "payload": {
            "tree": _el("root", "div", [_tx("t0", "one "), _tx("t1", "two "), _tx("t2", "three")]),
            "selections": [
                _sel("bwd_focus_removed", "t2", 3, "t1", 2),
                _sel("bwd_anchor_removed", "t1", 3, "t0", 1),
                _sel("fwd_anchor_removed", "t1", 1, "t2", 4),
                _sel("fwd_focus_removed", "t0", 2, "t1", 2),
            ],
            "operations": [{"op": "remove_node", "node_id": "t1"}],
        },
    },
    {
        "id": "core_17_remove_node_deep_subtree_relocation",
        "category": "core",
        "bug_class": "tree_mutation",
        "payload": {
            "tree": _el(
                "root",
                "div",
                [
                    _tx("t0", "start "),
                    _el(
                        "sec",
                        "section",
                        [_el("em", "em", [_tx("deep1", "AAA"), _tx("deep2", "BBB")])],
                    ),
                    _tx("t2", " end"),
                ],
            ),
            "selections": [
                _sel("bwd_from_t2_to_deep1", "t2", 3, "deep1", 1),
                _sel("fwd_from_deep2_to_t2", "deep2", 2, "t2", 4),
                _sel("both_inside_bwd", "deep2", 2, "deep1", 1),
                _sel("elem_after_sec", "root", 2, "root", 3),
            ],
            "operations": [{"op": "remove_node", "node_id": "sec"}],
        },
    },
    {
        "id": "core_18_insert_node_element_offset_shift_rules",
        "category": "core",
        "bug_class": "tree_mutation",
        "payload": {
            "tree": _el("root", "div", [_tx("t0", "A"), _tx("t1", "B"), _tx("t2", "C")]),
            "selections": [
                _sel("before_idx", "root", 0, "root", 1),
                _sel("starts_at_idx_fwd", "root", 1, "root", 2),
                _sel("ends_at_idx_bwd", "root", 1, "root", 0),
                _sel("strictly_after_bwd", "root", 3, "root", 2),
                _sel("caret_at_idx", "root", 1, "root", 1),
            ],
            "operations": [
                {"op": "insert_node", "parent_id": "root", "index": 1, "node": _tx("tx", "NEW")},
            ],
        },
    },
    {
        "id": "core_19_chained_split_insert_delete_merge_roundtrip",
        "category": "core",
        "bug_class": "split_merge_normalize",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "alpha beta gamma")]),
            "selections": [
                _sel("fwd", "t1", 2, "t1", 14),
                _sel("bwd", "t1", 14, "t1", 2),
                _sel("caret", "t1", 6, "t1", 6),
            ],
            "operations": [
                {"op": "split_text", "node_id": "t1", "offset": 6, "new_id": "t2"},
                {"op": "insert_data", "node_id": "t2", "offset": 4, "text": "-Z"},
                {"op": "delete_data", "node_id": "t1", "offset": 1, "count": 3},
                {"op": "merge_text", "left_id": "t1", "right_id": "t2"},
            ],
        },
    },
    {
        "id": "core_20_multiple_concurrent_selections_heterogeneous",
        "category": "core",
        "bug_class": "direction",
        "payload": {
            "tree": _el(
                "root",
                "div",
                [
                    _tx("t1", "Hello "),
                    _el("b1", "b", [_tx("t2", "BoldText")]),
                    _tx("t3", " World"),
                ],
            ),
            "selections": [
                _sel("s1_fwd", "t1", 1, "t2", 4),
                _sel("s2_bwd", "t3", 5, "t1", 2),
                _sel("s3_in_b", "t2", 7, "t2", 2),
                _sel("s4_elem", "root", 1, "root", 3),
                _sel("s5_caret", "t2", 4, "t2", 4),
            ],
            "operations": [
                {"op": "split_text", "node_id": "t2", "offset": 4, "new_id": "t2b"},
                {"op": "insert_data", "node_id": "t2", "offset": 4, "text": "_MID"},
                {"op": "replace_data", "node_id": "t3", "offset": 1, "count": 5, "text": "DOM"},
                {"op": "normalize", "node_id": "b1"},
            ],
        },
    },
    # =========================================================================
    # EDGE CASES (18 cases — boundary_and_regression)
    # =========================================================================
    {
        "id": "edge_01_split_text_at_zero_offset",
        "category": "edge",
        "bug_class": "split_merge_normalize",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "abcd")]),
            "selections": [
                _sel("zero_to_three", "t1", 0, "t1", 3),
                _sel("bwd_three_to_zero", "t1", 3, "t1", 0),
                _sel("caret_zero", "t1", 0, "t1", 0),
                _sel("elem_wrap", "root", 0, "root", 1),
            ],
            "operations": [
                {"op": "split_text", "node_id": "t1", "offset": 0, "new_id": "t2"},
            ],
        },
    },
    {
        "id": "edge_02_split_text_at_full_length",
        "category": "edge",
        "bug_class": "split_merge_normalize",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "abcd"), _tx("t9", "Z")]),
            "selections": [
                _sel("full_bwd", "t1", 4, "t1", 0),
                _sel("caret_end", "t1", 4, "t1", 4),
                _sel("elem_t1", "root", 0, "root", 1),
                _sel("elem_t9", "root", 1, "root", 2),
            ],
            "operations": [
                {"op": "split_text", "node_id": "t1", "offset": 4, "new_id": "t1_empty"},
            ],
        },
    },
    {
        "id": "edge_03_merge_zero_width_cross_boundary_collapses",
        "category": "edge",
        "bug_class": "split_merge_normalize",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "ab"), _tx("t2", "cd")]),
            "selections": [
                _sel("fwd_zero", "t1", 2, "t2", 0),
                _sel("bwd_zero", "t2", 0, "t1", 2),
                _sel("parent_to_t2", "root", 1, "t2", 0),
                _sel("t1_to_parent", "t1", 2, "root", 1),
            ],
            "operations": [{"op": "merge_text", "left_id": "t1", "right_id": "t2"}],
        },
    },
    {
        "id": "edge_04_normalize_all_empty_text_nodes_only",
        "category": "edge",
        "bug_class": "split_merge_normalize",
        "payload": {
            "tree": _el("root", "div", [_tx("e1", ""), _tx("e2", ""), _tx("e3", "")]),
            "selections": [
                _sel("fwd", "e1", 0, "e3", 0),
                _sel("bwd", "e3", 0, "e1", 0),
                _sel("elem", "root", 0, "root", 3),
            ],
            "operations": [{"op": "normalize"}],
        },
    },
    {
        "id": "edge_05_normalize_recursive_nested_elements_and_barriers",
        "category": "edge",
        "bug_class": "split_merge_normalize",
        "payload": {
            "tree": _el(
                "root",
                "div",
                [
                    _tx("a1", "he"),
                    _tx("a2", "llo"),
                    _el("sp", "span", [_tx("e0", ""), _tx("b1", "W"), _tx("b2", "orld")]),
                    _tx("c1", "!"),
                ],
            ),
            "selections": [
                _sel("bwd_cross", "c1", 1, "a2", 1),
                _sel("in_sp_bwd", "b2", 3, "e0", 0),
            ],
            "operations": [{"op": "normalize"}],
        },
    },
    {
        "id": "edge_06_normalize_subtree_scoped_only",
        "category": "edge",
        "bug_class": "split_merge_normalize",
        "payload": {
            "tree": _el(
                "root",
                "div",
                [
                    _tx("o1", "out"),
                    _tx("o2", "side"),
                    _el("sub", "p", [_tx("i1", "in"), _tx("i2", "side")]),
                ],
            ),
            "selections": [
                _sel("outer_bwd", "o2", 2, "o1", 1),
                _sel("inner_bwd", "i2", 3, "i1", 1),
            ],
            "operations": [{"op": "normalize", "node_id": "sub"}],
        },
    },
    {
        "id": "edge_07_delete_data_count_exceeds_remaining_length",
        "category": "edge",
        "bug_class": "text_mutation",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "abcdef")]),
            "selections": [
                _sel("bwd", "t1", 6, "t1", 2),
                _sel("fwd_tail", "t1", 4, "t1", 6),
            ],
            "operations": [
                {"op": "delete_data", "node_id": "t1", "offset": 3, "count": 999},
                {"op": "replace_data", "node_id": "t1", "offset": 1, "count": 500, "text": "ZZ"},
            ],
        },
    },
    {
        "id": "edge_08_zero_length_insert_and_delete_noops",
        "category": "edge",
        "bug_class": "text_mutation",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "abcdef")]),
            "selections": [_sel("bwd", "t1", 5, "t1", 1)],
            "operations": [
                {"op": "insert_data", "node_id": "t1", "offset": 3, "text": ""},
                {"op": "delete_data", "node_id": "t1", "offset": 3, "count": 0},
                {"op": "replace_data", "node_id": "t1", "offset": 3, "count": 0, "text": ""},
            ],
        },
    },
    {
        "id": "edge_09_replace_data_shrink_equal_grow_sequence",
        "category": "edge",
        "bug_class": "text_mutation",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "0123456789")]),
            "selections": [_sel("bwd", "t1", 9, "t1", 1)],
            "operations": [
                {"op": "replace_data", "node_id": "t1", "offset": 2, "count": 4, "text": "X"},
                {"op": "replace_data", "node_id": "t1", "offset": 2, "count": 2, "text": "YZ"},
                {"op": "replace_data", "node_id": "t1", "offset": 2, "count": 1, "text": "12345"},
            ],
        },
    },
    {
        "id": "edge_10_ancestor_descendant_mixed_endpoints",
        "category": "edge",
        "bug_class": "direction",
        "payload": {
            "tree": _el(
                "root",
                "div",
                [
                    _tx("t0", "AA"),
                    _el("p1", "p", [_tx("t1", "BBBB")]),
                    _tx("t2", "CC"),
                ],
            ),
            "selections": [
                _sel("anc_before_fwd", "root", 1, "t1", 2),
                _sel("anc_after_bwd", "root", 2, "t1", 2),
                _sel("desc_to_anc_fwd", "t1", 2, "root", 2),
                _sel("desc_to_anc_bwd", "t1", 2, "root", 1),
            ],
            "operations": [
                {"op": "split_text", "node_id": "t1", "offset": 2, "new_id": "t1b"},
                {"op": "insert_data", "node_id": "t1b", "offset": 1, "text": "XX"},
                {"op": "merge_text", "left_id": "t1", "right_id": "t1b"},
            ],
        },
    },
    {
        "id": "edge_11_remove_node_collapses_spanning_element_selection",
        "category": "edge",
        "bug_class": "tree_mutation",
        "payload": {
            "tree": _el("root", "div", [_tx("t0", "A"), _tx("t1", "BB"), _tx("t2", "C")]),
            "selections": [
                _sel("bwd_elem_to_text", "root", 2, "t1", 0),
                _sel("fwd_elem_to_elem", "root", 1, "root", 2),
            ],
            "operations": [{"op": "remove_node", "node_id": "t1"}],
        },
    },
    {
        "id": "edge_12_remove_all_children_sequentially",
        "category": "edge",
        "bug_class": "tree_mutation",
        "payload": {
            "tree": _el("root", "div", [_tx("t0", "one"), _tx("t1", "two"), _tx("t2", "three")]),
            "selections": [
                _sel("bwd_all", "t2", 4, "t0", 1),
                _sel("elem_all", "root", 0, "root", 3),
            ],
            "operations": [
                {"op": "remove_node", "node_id": "t1"},
                {"op": "remove_node", "node_id": "t2"},
                {"op": "remove_node", "node_id": "t0"},
            ],
        },
    },
    {
        "id": "edge_13_insert_subtree_extend_split_then_remove",
        "category": "edge",
        "bug_class": "tree_mutation",
        "payload": {
            "tree": _el("root", "div", [_tx("t0", "head "), _tx("t9", " tail")]),
            "selections": [_sel("s1", "t9", 4, "t0", 2)],
            "operations": [
                {
                    "op": "insert_node",
                    "parent_id": "root",
                    "index": 1,
                    "node": _el("sp", "span", [_tx("m1", "mid1"), _tx("m2", "mid2")]),
                },
                {"op": "extend_selection", "id": "s1", "focus_node": "m2", "focus_offset": 2},
                {"op": "split_text", "node_id": "m2", "offset": 2, "new_id": "m2b"},
                {"op": "remove_node", "node_id": "sp"},
            ],
        },
    },
    {
        "id": "edge_14_unicode_cjk_emoji_codepoint_offsets",
        "category": "edge",
        "bug_class": "direction",
        "payload": {
            "tree": _el("root", "div", [_tx("u1", "文本🚀节点分裂与合并")]),
            "selections": [
                _sel("bwd_u", "u1", 8, "u1", 1),
                _sel("fwd_u", "u1", 2, "u1", 7),
            ],
            "operations": [
                {"op": "split_text", "node_id": "u1", "offset": 4, "new_id": "u2"},
                {"op": "insert_data", "node_id": "u2", "offset": 2, "text": "🌟"},
                {"op": "replace_data", "node_id": "u1", "offset": 1, "count": 2, "text": "字"},
                {"op": "merge_text", "left_id": "u1", "right_id": "u2"},
            ],
        },
    },
    {
        "id": "edge_15_double_split_edit_all_three_then_normalize",
        "category": "edge",
        "bug_class": "split_merge_normalize",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "ABCDEFGHIJKL")]),
            "selections": [
                _sel("bwd_wide", "t1", 11, "t1", 1),
                _sel("fwd_mid", "t1", 4, "t1", 8),
            ],
            "operations": [
                {"op": "split_text", "node_id": "t1", "offset": 4, "new_id": "t2"},
                {"op": "split_text", "node_id": "t2", "offset": 4, "new_id": "t3"},
                {"op": "delete_data", "node_id": "t2", "offset": 1, "count": 2},
                {"op": "insert_data", "node_id": "t1", "offset": 2, "text": "--"},
                {"op": "replace_data", "node_id": "t3", "offset": 0, "count": 2, "text": "+++"},
                {"op": "normalize"},
            ],
        },
    },
    {
        "id": "edge_16_interleaved_collapse_extend_and_mutations",
        "category": "edge",
        "bug_class": "direction",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "hello world")]),
            "selections": [_sel("s1", "t1", 9, "t1", 2)],
            "operations": [
                {"op": "split_text", "node_id": "t1", "offset": 5, "new_id": "t2"},
                {"op": "collapse_selection", "id": "s1", "to": "anchor"},
                {"op": "extend_selection", "id": "s1", "focus_node": "t1", "focus_offset": 1},
                {"op": "delete_data", "node_id": "t1", "offset": 0, "count": 2},
                {"op": "merge_text", "left_id": "t1", "right_id": "t2"},
                {"op": "collapse_selection", "id": "s1", "to": "focus"},
            ],
        },
    },
    {
        "id": "edge_17_remove_selection_and_recreate_on_new_nodes",
        "category": "edge",
        "bug_class": "split_merge_normalize",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "abcdef")]),
            "selections": [
                _sel("s1", "t1", 5, "t1", 1),
                _sel("s2", "t1", 0, "t1", 6),
            ],
            "operations": [
                {"op": "split_text", "node_id": "t1", "offset": 3, "new_id": "t2"},
                {"op": "remove_selection", "id": "s2"},
                {"op": "set_selection", "id": "s3", "anchor_node": "t2", "anchor_offset": 2, "focus_node": "t1", "focus_offset": 2},
                {"op": "merge_text", "left_id": "t1", "right_id": "t2"},
            ],
        },
    },
    {
        "id": "edge_18_full_rich_text_editor_stress_pipeline",
        "category": "edge",
        "bug_class": "direction",
        "payload": {
            "tree": _el(
                "root",
                "article",
                [
                    _el(
                        "p1",
                        "p",
                        [
                            _tx("t1", "Alpha "),
                            _el("b1", "b", [_tx("t2", "Bravo Charlie")]),
                            _tx("t3", " Delta"),
                        ],
                    ),
                    _el("p2", "p", [_tx("e0", ""), _tx("t4", "Echo "), _tx("t5", "Foxtrot")]),
                ],
            ),
            "selections": [
                _sel("s_fwd_cross", "t1", 2, "t4", 3),
                _sel("s_bwd_cross", "t5", 5, "t2", 3),
                _sel("s_bwd_inner", "t2", 11, "t2", 2),
                _sel("s_elem_p1", "p1", 1, "p1", 3),
                _sel("s_elem_root", "root", 0, "root", 2),
                _sel("s_caret", "t2", 6, "t2", 6),
            ],
            "operations": [
                {"op": "split_text", "node_id": "t2", "offset": 6, "new_id": "t2_r"},
                {"op": "insert_data", "node_id": "t2", "offset": 6, "text": "++"},
                {"op": "delete_data", "node_id": "t2_r", "offset": 0, "count": 3},
                {"op": "replace_data", "node_id": "t1", "offset": 1, "count": 4, "text": "LPHA"},
                {"op": "insert_node", "parent_id": "p1", "index": 2, "node": _el("i1", "i", [_tx("ti", "Ital")])},
                {"op": "split_text", "node_id": "t5", "offset": 3, "new_id": "t5_r"},
                {"op": "normalize", "node_id": "p2"},
                {"op": "remove_node", "node_id": "i1"},
                {"op": "merge_text", "left_id": "t2", "right_id": "t2_r"},
                {"op": "delete_data", "node_id": "t3", "offset": 0, "count": 6},
                {"op": "normalize"},
            ],
        },
    },
    # =========================================================================
    # LEGACY / BASELINE REGRESSION CASES (6 cases — boundary_and_regression)
    # =========================================================================
    {
        "id": "legacy_01_static_forward_and_backward_single_text",
        "category": "legacy",
        "bug_class": "direction",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "selection")]),
            "selections": [
                _sel("f", "t1", 0, "t1", 4),
                _sel("b", "t1", 9, "t1", 4),
            ],
            "operations": [],
        },
    },
    {
        "id": "legacy_02_static_collapsed_caret_at_bounds",
        "category": "legacy",
        "bug_class": "direction",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "abc")]),
            "selections": [
                _sel("c0", "t1", 0, "t1", 0),
                _sel("c3", "t1", 3, "t1", 3),
                _sel("ce", "root", 1, "root", 1),
            ],
            "operations": [],
        },
    },
    {
        "id": "legacy_03_static_cross_element_deep_backward",
        "category": "legacy",
        "bug_class": "direction",
        "payload": {
            "tree": _el(
                "root",
                "div",
                [
                    _el("a", "span", [_tx("t1", "left")]),
                    _el("b", "span", [_el("c", "em", [_tx("t2", "mid")])]),
                    _tx("t3", "right"),
                ],
            ),
            "selections": [_sel("bwd", "t3", 3, "t1", 2)],
            "operations": [],
        },
    },
    {
        "id": "legacy_04_static_element_boundary_offsets_entire_subtree",
        "category": "legacy",
        "bug_class": "direction",
        "payload": {
            "tree": _el(
                "root",
                "div",
                [
                    _tx("t1", "A"),
                    _el("s", "span", [_tx("t2", "BC")]),
                    _tx("t3", "D"),
                ],
            ),
            "selections": [
                _sel("fwd", "root", 0, "root", 3),
                _sel("bwd", "root", 2, "root", 1),
            ],
            "operations": [],
        },
    },
    {
        "id": "legacy_05_static_extend_and_collapse_all_modes",
        "category": "legacy",
        "bug_class": "direction",
        "payload": {
            "tree": _el("root", "div", [_tx("t1", "0123456789")]),
            "selections": [
                _sel("s_start", "t1", 8, "t1", 2),
                _sel("s_end", "t1", 8, "t1", 2),
                _sel("s_anchor", "t1", 8, "t1", 2),
                _sel("s_focus", "t1", 8, "t1", 2),
            ],
            "operations": [
                {"op": "collapse_selection", "id": "s_start", "to": "start"},
                {"op": "collapse_selection", "id": "s_end", "to": "end"},
                {"op": "collapse_selection", "id": "s_anchor", "to": "anchor"},
                {"op": "collapse_selection", "id": "s_focus", "to": "focus"},
                {"op": "extend_selection", "id": "s_start", "focus_node": "t1", "focus_offset": 6},
            ],
        },
    },
    {
        "id": "legacy_06_empty_root_and_no_selections",
        "category": "legacy",
        "bug_class": "direction",
        "payload": {
            "tree": _el("root", "div", []),
            "selections": [],
            "operations": [],
        },
    },
]
