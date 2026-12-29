#!/usr/bin/env python3
"""Comprehensive reference self-tests (20 cases) for solution/engine.py."""
from __future__ import annotations

import unittest

import engine


class TestLiveSelectionMutations(unittest.TestCase):
    def test_01_insert_data_forward_and_backward_interior(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "t1", "type": "text", "text": "abcdef"}],
            },
            "selections": [
                {"id": "fwd", "anchor_node": "t1", "anchor_offset": 1, "focus_node": "t1", "focus_offset": 5},
                {"id": "bwd", "anchor_node": "t1", "anchor_offset": 5, "focus_node": "t1", "focus_offset": 1},
            ],
            "operations": [{"op": "insert_data", "node_id": "t1", "offset": 3, "text": "XYZ"}],
        }
        out = engine.run(payload)
        self.assertEqual(out["text_content"], "abcXYZdef")
        fwd = out["selections"]["fwd"]
        bwd = out["selections"]["bwd"]
        self.assertEqual((fwd["anchor_offset"], fwd["focus_offset"], fwd["direction"]), (1, 8, "forward"))
        self.assertEqual((bwd["anchor_offset"], bwd["focus_offset"], bwd["direction"]), (8, 1, "backward"))
        self.assertEqual(fwd["selected_text"], "bcXYZde")
        self.assertEqual(bwd["selected_text"], "bcXYZde")

    def test_02_insert_data_exact_boundary_stays(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "t1", "type": "text", "text": "hello"}],
            },
            "selections": [
                {"id": "at_start", "anchor_node": "t1", "anchor_offset": 2, "focus_node": "t1", "focus_offset": 4},
                {"id": "at_end", "anchor_node": "t1", "anchor_offset": 0, "focus_node": "t1", "focus_offset": 2},
                {"id": "caret", "anchor_node": "t1", "anchor_offset": 2, "focus_node": "t1", "focus_offset": 2},
            ],
            "operations": [{"op": "insert_data", "node_id": "t1", "offset": 2, "text": "!!"}],
        }
        sels = engine.run(payload)["selections"]
        self.assertEqual((sels["at_start"]["anchor_offset"], sels["at_start"]["focus_offset"]), (2, 6))
        self.assertEqual((sels["at_end"]["anchor_offset"], sels["at_end"]["focus_offset"]), (0, 2))
        self.assertEqual((sels["caret"]["anchor_offset"], sels["caret"]["focus_offset"]), (2, 2))
        self.assertTrue(sels["caret"]["is_collapsed"])

    def test_03_delete_data_preserves_backward_direction(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "t1", "type": "text", "text": "0123456789"}],
            },
            "selections": [
                {"id": "bwd", "anchor_node": "t1", "anchor_offset": 8, "focus_node": "t1", "focus_offset": 2}
            ],
            "operations": [{"op": "delete_data", "node_id": "t1", "offset": 4, "count": 2}],
        }
        sel = engine.run(payload)["selections"]["bwd"]
        self.assertEqual(sel["direction"], "backward")
        self.assertEqual((sel["anchor_offset"], sel["focus_offset"]), (6, 2))
        self.assertEqual(sel["selected_text"], "2367")

    def test_04_delete_data_collapses_exact_selection(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "t1", "type": "text", "text": "abcdefgh"}],
            },
            "selections": [
                {"id": "bwd", "anchor_node": "t1", "anchor_offset": 6, "focus_node": "t1", "focus_offset": 2}
            ],
            "operations": [{"op": "delete_data", "node_id": "t1", "offset": 2, "count": 4}],
        }
        sel = engine.run(payload)["selections"]["bwd"]
        self.assertEqual(sel["direction"], "none")
        self.assertTrue(sel["is_collapsed"])
        self.assertEqual((sel["anchor_offset"], sel["focus_offset"]), (2, 2))
        self.assertEqual(sel["selected_text"], "")

    def test_05_replace_data_atomic_endpoint_at_offset_plus_count(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "t1", "type": "text", "text": "abcdef"}],
            },
            "selections": [
                {"id": "s_end", "anchor_node": "t1", "anchor_offset": 4, "focus_node": "t1", "focus_offset": 6},
                {"id": "s_bwd", "anchor_node": "t1", "anchor_offset": 5, "focus_node": "t1", "focus_offset": 4},
            ],
            "operations": [{"op": "replace_data", "node_id": "t1", "offset": 2, "count": 2, "text": "WXYZ"}],
        }
        sels = engine.run(payload)["selections"]
        self.assertEqual((sels["s_end"]["anchor_offset"], sels["s_end"]["focus_offset"]), (2, 8))
        self.assertEqual(sels["s_end"]["selected_text"], "WXYZef")
        self.assertEqual((sels["s_bwd"]["anchor_offset"], sels["s_bwd"]["focus_offset"]), (7, 2))
        self.assertEqual(sels["s_bwd"]["direction"], "backward")
        self.assertEqual(sels["s_bwd"]["selected_text"], "WXYZe")

    def test_06_canonical_bid99648_abcd_split2_forward_and_backward(self) -> None:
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
            ],
            "operations": [{"op": "split_text", "node_id": "left", "offset": 2, "new_id": "right"}],
        }
        out = engine.run(payload)
        self.assertEqual(out["tree"]["children"][0]["text"], "ab")
        self.assertEqual(out["tree"]["children"][1]["text"], "cd")
        sels = out["selections"]
        self.assertEqual((sels["fwd"]["anchor_node"], sels["fwd"]["anchor_offset"]), ("left", 1))
        self.assertEqual((sels["fwd"]["focus_node"], sels["fwd"]["focus_offset"]), ("right", 1))
        self.assertEqual(sels["fwd"]["direction"], "forward")
        self.assertEqual(sels["fwd"]["selected_text"], "bc")
        self.assertEqual((sels["bwd"]["anchor_node"], sels["bwd"]["anchor_offset"]), ("right", 1))
        self.assertEqual((sels["bwd"]["focus_node"], sels["bwd"]["focus_offset"]), ("left", 1))
        self.assertEqual(sels["bwd"]["direction"], "backward")
        self.assertEqual(sels["bwd"]["selected_text"], "bc")

    def test_07_split_text_exact_offset_stays_left(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "t1", "type": "text", "text": "abcdef"}],
            },
            "selections": [
                {"id": "s1", "anchor_node": "t1", "anchor_offset": 3, "focus_node": "t1", "focus_offset": 6},
                {"id": "c1", "anchor_node": "t1", "anchor_offset": 3, "focus_node": "t1", "focus_offset": 3},
            ],
            "operations": [{"op": "split_text", "node_id": "t1", "offset": 3, "new_id": "t2"}],
        }
        sels = engine.run(payload)["selections"]
        self.assertEqual((sels["s1"]["anchor_node"], sels["s1"]["anchor_offset"]), ("t1", 3))
        self.assertEqual((sels["s1"]["focus_node"], sels["s1"]["focus_offset"]), ("t2", 3))
        self.assertEqual((sels["c1"]["anchor_node"], sels["c1"]["anchor_offset"]), ("t1", 3))

    def test_08_split_text_updates_parent_element_offsets(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "t0", "type": "text", "text": "AA"},
                    {"id": "t1", "type": "text", "text": "BBBB"},
                    {"id": "t2", "type": "text", "text": "CC"},
                ],
            },
            "selections": [
                {"id": "wrap_t1", "anchor_node": "root", "anchor_offset": 1, "focus_node": "root", "focus_offset": 2},
                {"id": "after", "anchor_node": "root", "anchor_offset": 2, "focus_node": "root", "focus_offset": 3},
            ],
            "operations": [{"op": "split_text", "node_id": "t1", "offset": 2, "new_id": "t1b"}],
        }
        sels = engine.run(payload)["selections"]
        self.assertEqual((sels["wrap_t1"]["anchor_offset"], sels["wrap_t1"]["focus_offset"]), (1, 3))
        self.assertEqual(sels["wrap_t1"]["selected_text"], "BBBB")
        self.assertEqual((sels["after"]["anchor_offset"], sels["after"]["focus_offset"]), (3, 4))
        self.assertEqual(sels["after"]["selected_text"], "CC")

    def test_09_split_text_zero_and_full_length(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "t1", "type": "text", "text": "abc"}],
            },
            "selections": [
                {"id": "s0", "anchor_node": "t1", "anchor_offset": 0, "focus_node": "t1", "focus_offset": 3}
            ],
            "operations": [
                {"op": "split_text", "node_id": "t1", "offset": 0, "new_id": "t2"},
                {"op": "split_text", "node_id": "t2", "offset": 3, "new_id": "t3"},
            ],
        }
        out = engine.run(payload)
        sel = out["selections"]["s0"]
        self.assertEqual((sel["anchor_node"], sel["anchor_offset"]), ("t1", 0))
        self.assertEqual((sel["focus_node"], sel["focus_offset"]), ("t2", 3))
        self.assertEqual(sel["selected_text"], "abc")

    def test_10_merge_text_remaps_right_and_parent_between(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "t1", "type": "text", "text": "hello"},
                    {"id": "t2", "type": "text", "text": " world"},
                    {"id": "t3", "type": "text", "text": "!"},
                ],
            },
            "selections": [
                {"id": "left_only", "anchor_node": "root", "anchor_offset": 0, "focus_node": "root", "focus_offset": 1},
                {"id": "right_only", "anchor_node": "root", "anchor_offset": 1, "focus_node": "root", "focus_offset": 2},
                {"id": "bwd", "anchor_node": "t2", "anchor_offset": 4, "focus_node": "t1", "focus_offset": 2},
            ],
            "operations": [{"op": "merge_text", "left_id": "t1", "right_id": "t2"}],
        }
        sels = engine.run(payload)["selections"]
        self.assertEqual((sels["left_only"]["end_node"], sels["left_only"]["end_offset"]), ("t1", 5))
        self.assertEqual(sels["left_only"]["selected_text"], "hello")
        self.assertEqual((sels["right_only"]["start_node"], sels["right_only"]["start_offset"]), ("t1", 5))
        self.assertEqual((sels["right_only"]["end_node"], sels["right_only"]["end_offset"]), ("root", 1))
        self.assertEqual(sels["right_only"]["selected_text"], " world")
        self.assertEqual((sels["bwd"]["anchor_node"], sels["bwd"]["anchor_offset"]), ("t1", 9))
        self.assertEqual(sels["bwd"]["direction"], "backward")
        self.assertEqual(sels["bwd"]["selected_text"], "llo wor")

    def test_11_merge_zero_width_cross_boundary_collapses(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "t1", "type": "text", "text": "ab"},
                    {"id": "t2", "type": "text", "text": "cd"},
                ],
            },
            "selections": [
                {"id": "s1", "anchor_node": "t2", "anchor_offset": 0, "focus_node": "t1", "focus_offset": 2}
            ],
            "operations": [{"op": "merge_text", "left_id": "t1", "right_id": "t2"}],
        }
        sel = engine.run(payload)["selections"]["s1"]
        self.assertEqual(sel["direction"], "none")
        self.assertTrue(sel["is_collapsed"])
        self.assertEqual((sel["anchor_node"], sel["anchor_offset"]), ("t1", 2))

    def test_12_normalize_leading_and_middle_empty_text_nodes(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "e0", "type": "text", "text": ""},
                    {"id": "t1", "type": "text", "text": "ab"},
                    {"id": "e1", "type": "text", "text": ""},
                    {"id": "t2", "type": "text", "text": "cd"},
                ],
            },
            "selections": [
                {"id": "s1", "anchor_node": "t2", "anchor_offset": 1, "focus_node": "e0", "focus_offset": 0}
            ],
            "operations": [{"op": "normalize"}],
        }
        out = engine.run(payload)
        self.assertEqual([c["id"] for c in out["tree"]["children"]], ["t1"])
        sel = out["selections"]["s1"]
        self.assertEqual((sel["anchor_node"], sel["anchor_offset"]), ("t1", 3))
        self.assertEqual((sel["focus_node"], sel["focus_offset"]), ("root", 0))
        self.assertEqual(sel["direction"], "backward")
        self.assertEqual(sel["selected_text"], "abc")

    def test_13_normalize_all_empty_text_nodes(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "e1", "type": "text", "text": ""},
                    {"id": "e2", "type": "text", "text": ""},
                ],
            },
            "selections": [
                {"id": "s1", "anchor_node": "e1", "anchor_offset": 0, "focus_node": "e2", "focus_offset": 0}
            ],
            "operations": [{"op": "normalize"}],
        }
        out = engine.run(payload)
        self.assertEqual(out["tree"]["children"], [])
        sel = out["selections"]["s1"]
        self.assertTrue(sel["is_collapsed"])
        self.assertEqual((sel["anchor_node"], sel["anchor_offset"]), ("root", 0))

    def test_14_normalize_respects_element_barrier(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "t1", "type": "text", "text": "a"},
                    {"id": "sp", "type": "element", "tag": "span", "children": []},
                    {"id": "t2", "type": "text", "text": "b"},
                ],
            },
            "selections": [
                {"id": "s1", "anchor_node": "t1", "anchor_offset": 0, "focus_node": "t2", "focus_offset": 1}
            ],
            "operations": [{"op": "normalize"}],
        }
        out = engine.run(payload)
        self.assertEqual([c["id"] for c in out["tree"]["children"]], ["t1", "sp", "t2"])
        self.assertEqual(out["selections"]["s1"]["selected_text"], "ab")

    def test_15_remove_node_relocates_deep_descendant(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "t0", "type": "text", "text": "pre "},
                    {
                        "id": "wrap",
                        "type": "element",
                        "tag": "span",
                        "children": [
                            {"id": "em", "type": "element", "tag": "em", "children": [{"id": "deep", "type": "text", "text": "mid"}]}
                        ],
                    },
                    {"id": "t2", "type": "text", "text": " post"},
                ],
            },
            "selections": [
                {"id": "bwd", "anchor_node": "t2", "anchor_offset": 3, "focus_node": "deep", "focus_offset": 1},
                {"id": "inside", "anchor_node": "deep", "anchor_offset": 2, "focus_node": "deep", "focus_offset": 0},
                {"id": "after", "anchor_node": "root", "anchor_offset": 2, "focus_node": "root", "focus_offset": 3},
            ],
            "operations": [{"op": "remove_node", "node_id": "wrap"}],
        }
        sels = engine.run(payload)["selections"]
        self.assertEqual((sels["bwd"]["focus_node"], sels["bwd"]["focus_offset"]), ("root", 1))
        self.assertEqual(sels["bwd"]["direction"], "backward")
        self.assertEqual(sels["bwd"]["selected_text"], " po")
        self.assertTrue(sels["inside"]["is_collapsed"])
        self.assertEqual((sels["inside"]["anchor_node"], sels["inside"]["anchor_offset"]), ("root", 1))
        self.assertEqual((sels["after"]["anchor_offset"], sels["after"]["focus_offset"]), (1, 2))

    def test_16_insert_node_element_offset_boundaries(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "t1", "type": "text", "text": "A"},
                    {"id": "t2", "type": "text", "text": "B"},
                ],
            },
            "selections": [
                {"id": "s_at", "anchor_node": "root", "anchor_offset": 1, "focus_node": "root", "focus_offset": 2},
                {"id": "s_before", "anchor_node": "root", "anchor_offset": 0, "focus_node": "root", "focus_offset": 1},
            ],
            "operations": [
                {"op": "insert_node", "parent_id": "root", "index": 1, "node": {"id": "tx", "type": "text", "text": "X"}}
            ],
        }
        sels = engine.run(payload)["selections"]
        self.assertEqual((sels["s_at"]["anchor_offset"], sels["s_at"]["focus_offset"]), (1, 3))
        self.assertEqual(sels["s_at"]["selected_text"], "XB")
        self.assertEqual((sels["s_before"]["anchor_offset"], sels["s_before"]["focus_offset"]), (0, 1))
        self.assertEqual(sels["s_before"]["selected_text"], "A")

    def test_17_ancestor_descendant_comparison_and_direction(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "t0", "type": "text", "text": "abc"},
                    {"id": "t1", "type": "text", "text": "def"},
                ],
            },
            "selections": [
                {"id": "f1", "anchor_node": "root", "anchor_offset": 0, "focus_node": "t0", "focus_offset": 2},
                {"id": "b1", "anchor_node": "root", "anchor_offset": 1, "focus_node": "t0", "focus_offset": 2},
            ],
            "operations": [],
        }
        sels = engine.run(payload)["selections"]
        self.assertEqual((sels["f1"]["direction"], sels["f1"]["selected_text"]), ("forward", "ab"))
        self.assertEqual((sels["b1"]["direction"], sels["b1"]["selected_text"]), ("backward", "c"))

    def test_18_chained_split_edit_normalize_roundtrip(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "t1", "type": "text", "text": "Hello World"}],
            },
            "selections": [
                {"id": "bwd", "anchor_node": "t1", "anchor_offset": 9, "focus_node": "t1", "focus_offset": 2}
            ],
            "operations": [
                {"op": "split_text", "node_id": "t1", "offset": 6, "new_id": "t2"},
                {"op": "insert_data", "node_id": "t2", "offset": 0, "text": "DOM "},
                {"op": "delete_data", "node_id": "t1", "offset": 1, "count": 2},
                {"op": "normalize"},
            ],
        }
        out = engine.run(payload)
        self.assertEqual(out["text_content"], "Hlo DOM World")
        sel = out["selections"]["bwd"]
        self.assertEqual(sel["direction"], "backward")
        self.assertEqual((sel["anchor_node"], sel["anchor_offset"]), ("t1", 11))
        self.assertEqual((sel["focus_node"], sel["focus_offset"]), ("t1", 1))
        self.assertEqual(sel["selected_text"], "lo DOM Wor")

    def test_19_unicode_cjk_emoji_mutations(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "t1", "type": "text", "text": "浏览器🚀选择范围"}],
            },
            "selections": [
                {"id": "s1", "anchor_node": "t1", "anchor_offset": 7, "focus_node": "t1", "focus_offset": 1}
            ],
            "operations": [
                {"op": "split_text", "node_id": "t1", "offset": 4, "new_id": "t2"},
                {"op": "insert_data", "node_id": "t2", "offset": 2, "text": "引擎"},
                {"op": "merge_text", "left_id": "t1", "right_id": "t2"},
            ],
        }
        sel = engine.run(payload)["selections"]["s1"]
        self.assertEqual(sel["direction"], "backward")
        self.assertEqual(sel["selected_text"], "览器🚀选择引擎范")

    def test_20_delete_count_clamping_beyond_end(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "t1", "type": "text", "text": "short"}],
            },
            "selections": [
                {"id": "s1", "anchor_node": "t1", "anchor_offset": 5, "focus_node": "t1", "focus_offset": 1}
            ],
            "operations": [{"op": "delete_data", "node_id": "t1", "offset": 3, "count": 500}],
        }
        sel = engine.run(payload)["selections"]["s1"]
        self.assertEqual(sel["direction"], "backward")
        self.assertEqual((sel["anchor_offset"], sel["focus_offset"]), (3, 1))
        self.assertEqual(sel["selected_text"], "ho")


if __name__ == "__main__":
    unittest.main()
