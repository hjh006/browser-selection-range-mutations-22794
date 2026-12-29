#!/usr/bin/env python3
"""Baseline smoke tests (8 cases) that both starter and reference solutions must pass."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

import engine


class TestBaselineSmoke(unittest.TestCase):
    def test_01_cli_sample_invocation(self) -> None:
        sample = Path(__file__).resolve().parent / "sample.json"
        proc = subprocess.run(
            [sys.executable, str(Path(__file__).resolve().parent / "engine.py"), str(sample)],
            capture_output=True,
            text=True,
            check=True,
        )
        out = json.loads(proc.stdout)
        self.assertEqual(out["status"], "ok")
        self.assertEqual(out["text_content"], "Hello DOM Selection!")
        self.assertEqual(out["selections"]["fwd"]["direction"], "forward")
        self.assertEqual(out["selections"]["fwd"]["selected_text"], "Hello DOM Selection")
        self.assertEqual(out["selections"]["bwd"]["direction"], "none")
        self.assertTrue(out["selections"]["bwd"]["is_collapsed"])

    def test_02_static_forward_selection_single_text(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "t1", "type": "text", "text": "abcdef"}],
            },
            "selections": [
                {"id": "s1", "anchor_node": "t1", "anchor_offset": 1, "focus_node": "t1", "focus_offset": 5}
            ],
            "operations": [],
        }
        sel = engine.run(payload)["selections"]["s1"]
        self.assertEqual(sel["direction"], "forward")
        self.assertFalse(sel["is_collapsed"])
        self.assertEqual((sel["start_node"], sel["start_offset"]), ("t1", 1))
        self.assertEqual((sel["end_node"], sel["end_offset"]), ("t1", 5))
        self.assertEqual(sel["selected_text"], "bcde")

    def test_03_static_backward_selection_single_text(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "t1", "type": "text", "text": "abcdef"}],
            },
            "selections": [
                {"id": "s1", "anchor_node": "t1", "anchor_offset": 5, "focus_node": "t1", "focus_offset": 1}
            ],
            "operations": [],
        }
        sel = engine.run(payload)["selections"]["s1"]
        self.assertEqual(sel["direction"], "backward")
        self.assertFalse(sel["is_collapsed"])
        self.assertEqual((sel["anchor_node"], sel["anchor_offset"]), ("t1", 5))
        self.assertEqual((sel["focus_node"], sel["focus_offset"]), ("t1", 1))
        self.assertEqual((sel["start_node"], sel["start_offset"]), ("t1", 1))
        self.assertEqual((sel["end_node"], sel["end_offset"]), ("t1", 5))
        self.assertEqual(sel["selected_text"], "bcde")

    def test_04_static_collapsed_selection(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "t1", "type": "text", "text": "hello"}],
            },
            "selections": [
                {"id": "caret", "anchor_node": "t1", "anchor_offset": 3, "focus_node": "t1", "focus_offset": 3}
            ],
            "operations": [],
        }
        sel = engine.run(payload)["selections"]["caret"]
        self.assertEqual(sel["direction"], "none")
        self.assertTrue(sel["is_collapsed"])
        self.assertEqual(sel["selected_text"], "")

    def test_05_static_cross_element_backward_selection(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "t1", "type": "text", "text": "foo "},
                    {"id": "em", "type": "element", "tag": "em", "children": [{"id": "t2", "type": "text", "text": "bar"}]},
                    {"id": "t3", "type": "text", "text": " baz"},
                ],
            },
            "selections": [
                {"id": "s1", "anchor_node": "t3", "anchor_offset": 3, "focus_node": "t1", "focus_offset": 2}
            ],
            "operations": [],
        }
        sel = engine.run(payload)["selections"]["s1"]
        self.assertEqual(sel["direction"], "backward")
        self.assertEqual(sel["selected_text"], "o bar ba")

    def test_06_static_element_boundary_offsets(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [
                    {"id": "t1", "type": "text", "text": "AA"},
                    {"id": "t2", "type": "text", "text": "BB"},
                    {"id": "t3", "type": "text", "text": "CC"},
                ],
            },
            "selections": [
                {"id": "s1", "anchor_node": "root", "anchor_offset": 1, "focus_node": "root", "focus_offset": 3}
            ],
            "operations": [],
        }
        sel = engine.run(payload)["selections"]["s1"]
        self.assertEqual(sel["direction"], "forward")
        self.assertEqual(sel["selected_text"], "BBCC")

    def test_07_extend_and_collapse_operations(self) -> None:
        payload = {
            "tree": {
                "id": "root",
                "type": "element",
                "tag": "div",
                "children": [{"id": "t1", "type": "text", "text": "0123456789"}],
            },
            "selections": [
                {"id": "s1", "anchor_node": "t1", "anchor_offset": 5, "focus_node": "t1", "focus_offset": 8}
            ],
            "operations": [
                {"op": "extend_selection", "id": "s1", "focus_node": "t1", "focus_offset": 2},
                {"op": "collapse_selection", "id": "s1", "to": "end"},
            ],
        }
        out = engine.run(payload)
        self.assertEqual(out["steps"][0]["selections"]["s1"]["direction"], "backward")
        self.assertEqual(out["steps"][0]["selections"]["s1"]["selected_text"], "234")
        self.assertEqual(out["selections"]["s1"]["direction"], "none")
        self.assertEqual(out["selections"]["s1"]["anchor_offset"], 5)

    def test_08_empty_document_and_remove_selection(self) -> None:
        payload = {
            "tree": {"id": "root", "type": "element", "tag": "div", "children": []},
            "selections": [
                {"id": "s1", "anchor_node": "root", "anchor_offset": 0, "focus_node": "root", "focus_offset": 0}
            ],
            "operations": [{"op": "remove_selection", "id": "s1"}],
        }
        out = engine.run(payload)
        self.assertEqual(out["text_content"], "")
        self.assertEqual(out["selections"], {})
        self.assertEqual(len(out["steps"]), 1)


if __name__ == "__main__":
    unittest.main()
