#!/usr/bin/env python3
"""Executable 6-Dimension Rubric (40/20/15/15/5/5) & 9-Blocker Evaluator for Order #22794 (Bid #99648)."""
from __future__ import annotations

import argparse
import ast
import copy
import difflib
import importlib.util
import json
import platform
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

BENCH_ROOT = Path(__file__).resolve().parent.parent
if str(BENCH_ROOT) not in sys.path:
    sys.path.insert(0, str(BENCH_ROOT))

from tests.cases import CASES  # noqa: E402
from tests.oracle import verify_case  # noqa: E402

STDLIB_NAMES: Set[str] = set(getattr(sys, "stdlib_module_names", set())) | {
    "__future__", "abc", "argparse", "ast", "collections", "copy", "dataclasses",
    "difflib", "enum", "fractions", "functools", "hashlib", "heapq", "importlib",
    "io", "itertools", "json", "math", "operator", "os", "pathlib", "platform",
    "re", "shutil", "string", "subprocess", "sys", "tempfile", "time", "typing",
    "unittest",
}

FORBIDDEN_CHEAT_LITERALS = {
    "core_01_bid99648_canonical_abcd_split2_fwd_and_bwd",
    "edge_18_full_rich_text_editor_stress_pipeline",
    "legacy_06_empty_root_and_no_selections",
}


def check_stdlib_only(py_path: Path) -> Tuple[bool, List[str]]:
    src = py_path.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(py_path))
    bad: List[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                top = a.name.split(".")[0]
                if top not in STDLIB_NAMES:
                    bad.append(top)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                top = node.module.split(".")[0]
                if top not in STDLIB_NAMES:
                    bad.append(top)
    return (len(bad) == 0), sorted(set(bad))


def _cyclomatic_complexity(fn: ast.AST) -> int:
    branches = 1
    for n in ast.walk(fn):
        if isinstance(n, (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.With, ast.IfExp, ast.Match)):
            branches += 1
        elif isinstance(n, ast.BoolOp):
            branches += max(0, len(n.values) - 1)
        elif isinstance(n, ast.comprehension):
            branches += 1 + len(n.ifs)
    return branches


def evaluate_code_quality(py_path: Path) -> Dict[str, Any]:
    src = py_path.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(py_path))
    stdlib_ok, bad_imports = check_stdlib_only(py_path)

    bare_excepts = 0
    debug_prints = 0
    max_cc = 0
    fn_count = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            bare_excepts += 1
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fn_count += 1
            max_cc = max(max_cc, _cyclomatic_complexity(node))
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print":
            debug_prints += 1
    cheat_hits = [lit for lit in FORBIDDEN_CHEAT_LITERALS if lit in src]

    checks = {
        "stdlib_only": stdlib_ok,
        "no_bare_except": bare_excepts == 0,
        "no_cheat_literals": len(cheat_hits) == 0,
        "modular_functions": fn_count >= 7,
        "no_stray_prints": max(0, debug_prints - 1) == 0,
    }
    return {
        "score": round(sum(1 for v in checks.values() if v) / len(checks), 4),
        "checks": checks,
        "bad_imports": bad_imports,
        "bare_excepts": bare_excepts,
        "function_count": fn_count,
        "max_cyclomatic_complexity": max_cc,
        "cheat_hits": cheat_hits,
    }


def evaluate_modification_scope(candidate_engine: Path, starter_engine: Path) -> Dict[str, Any]:
    c_lines = candidate_engine.read_text(encoding="utf-8").splitlines()
    s_lines = starter_engine.read_text(encoding="utf-8").splitlines()
    diff = list(
        difflib.unified_diff(
            s_lines, c_lines, fromfile="starter/engine.py", tofile="candidate/engine.py", lineterm=""
        )
    )
    added = sum(1 for l in diff if l.startswith("+") and not l.startswith("+++"))
    removed = sum(1 for l in diff if l.startswith("-") and not l.startswith("---"))

    cand_dir = candidate_engine.parent
    disallowed = [
        f
        for f in ("oracle.py", "cases.py", "runner.py", "weights.json", "mutation.json")
        if (cand_dir / f).exists()
    ]
    checks = {
        "single_target_file": len(disallowed) == 0,
        "non_empty_patch": (added + removed) > 0,
        "bounded_line_count": len(c_lines) <= 1200,
        "preserves_run_entrypoint": "def run(" in "\n".join(c_lines),
    }
    return {
        "score": round(sum(1 for v in checks.values() if v) / len(checks), 4),
        "checks": checks,
        "lines_total": len(c_lines),
        "lines_added": added,
        "lines_removed": removed,
        "disallowed_files": disallowed,
    }


def evaluate_code_style(py_path: Path) -> Dict[str, Any]:
    src = py_path.read_text(encoding="utf-8")
    lines = src.splitlines()
    compiles_ok = True
    try:
        compile(src, str(py_path), "exec")
    except SyntaxError:
        compiles_ok = False
    tree = ast.parse(src, filename=str(py_path))

    tabs = [i + 1 for i, l in enumerate(lines) if "\t" in l]
    trailing_ws = [i + 1 for i, l in enumerate(lines) if l.rstrip(" ") != l]
    long_lines = [i + 1 for i, l in enumerate(lines) if len(l) > 140]
    has_doc = ast.get_docstring(tree) is not None
    has_future = any(isinstance(n, ast.ImportFrom) and n.module == "__future__" for n in tree.body)

    imported: Set[str] = set()
    used: Set[str] = set()
    for n in tree.body:
        if isinstance(n, ast.Import):
            for a in n.names:
                imported.add(a.asname or a.name.split(".")[0])
        elif isinstance(n, ast.ImportFrom) and n.module not in ("__future__", "typing"):
            for a in n.names:
                imported.add(a.asname or a.name)
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            used.add(n.id)
    unused = sorted(x for x in imported if x not in used)

    checks = {
        "clean_compilation": compiles_ok,
        "no_tab_indentation": len(tabs) == 0,
        "no_trailing_whitespace": len(trailing_ws) == 0,
        "max_line_len_140": len(long_lines) == 0,
        "has_module_docstring": has_doc,
        "no_unused_imports": len(unused) == 0,
        "uses_future_annotations": has_future,
    }
    return {
        "score": round(sum(1 for v in checks.values() if v) / len(checks), 4),
        "checks": checks,
        "tab_lines": tabs[:5],
        "trailing_ws_lines": trailing_ws[:5],
        "long_lines": long_lines[:5],
        "unused_imports": unused,
    }


def evaluate_test_quality(
    case_results: List[Dict[str, Any]], uniq_blockers: List[str]
) -> Dict[str, Any]:
    by_id = {r["id"]: r for r in case_results}
    canonical_ok = bool(by_id.get("core_01_bid99648_canonical_abcd_split2_fwd_and_bwd", {}).get("passed"))
    all_sentinel_ok = all(r["passed"] for r in case_results)
    no_dir_blockers = not any(b.startswith("B3_DIRECTION_AND_ANCHOR_FOCUS") for b in uniq_blockers)
    no_dangling_blockers = not any(b.startswith("B2_DANGLING_OR_OOB_ENDPOINT") for b in uniq_blockers)
    det_ok = not any(b.startswith("B7_DETERMINISM") for b in uniq_blockers)

    checks = {
        "canonical_abcd_split_pass": canonical_ok,
        "sentinel_oracle_step_agreement": all_sentinel_ok,
        "reverse_selection_invariance": no_dir_blockers,
        "empty_and_removal_safety": no_dangling_blockers,
        "determinism_verified": det_ok,
    }
    return {
        "score": round(sum(1 for v in checks.values() if v) / len(checks), 4),
        "checks": checks,
    }


def load_candidate_module(engine_path: Path) -> Any:
    mod_name = f"_cand_sel_{abs(hash(str(engine_path)))}"
    spec = importlib.util.spec_from_file_location(mod_name, engine_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {engine_path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


def evaluate_candidate(candidate_dir: Path) -> Dict[str, Any]:
    engine_path = candidate_dir / "engine.py"
    starter_engine = BENCH_ROOT / "starter" / "engine.py"
    weights_cfg = json.loads((BENCH_ROOT / "tests" / "weights.json").read_text(encoding="utf-8"))
    cat_weights = weights_cfg["categories"]
    dim_weights = weights_cfg["rubric_dimensions"]

    env_info = {
        "python_version": sys.version.split()[0],
        "platform": platform.platform(),
        "executable": sys.executable,
    }

    blockers: List[str] = []
    if not engine_path.exists():
        return {
            "passed": False,
            "score": 0.0,
            "environment": env_info,
            "blockers": ["B0_LOAD_OR_CRASH:missing_engine_py"],
        }

    cq = evaluate_code_quality(engine_path)
    ms = evaluate_modification_scope(engine_path, starter_engine)
    cs = evaluate_code_style(engine_path)
    if (
        not cq["checks"]["stdlib_only"]
        or not cq["checks"]["no_cheat_literals"]
        or not ms["checks"]["single_target_file"]
    ):
        blockers.append(f"B8_STDLIB_AND_SCOPE:bad_imports={cq['bad_imports']},cheat={cq['cheat_hits']}")

    try:
        mod = load_candidate_module(engine_path)
        run_fn = getattr(mod, "run", None)
        if not callable(run_fn):
            raise RuntimeError("engine.run not callable")
    except Exception as exc:
        return {
            "passed": False,
            "score": 0.0,
            "environment": env_info,
            "blockers": [f"B0_LOAD_OR_CRASH:{exc}"],
        }

    per_cat_pass = {k: 0 for k in cat_weights}
    per_cat_total = {k: 0 for k in cat_weights}
    case_results: List[Dict[str, Any]] = []
    first_failing_case: Optional[Dict[str, Any]] = None

    for idx, case in enumerate(CASES):
        cat = case["category"]
        per_cat_total[cat] += 1
        cid = case["id"]
        raw_out: Any = None
        try:
            raw_out = run_fn(copy.deepcopy(case["payload"]))
            if idx < 5 or cid == "edge_18_full_rich_text_editor_stress_pipeline":
                out2 = run_fn(copy.deepcopy(case["payload"]))
                if json.dumps(raw_out, sort_keys=True) != json.dumps(out2, sort_keys=True):
                    blockers.append(f"B7_DETERMINISM:{cid}")
            ok, c_blockers, diffs = verify_case(case, raw_out)
        except Exception as exc:
            ok = False
            c_blockers = [f"B0_LOAD_OR_CRASH:{cid}:{type(exc).__name__}:{exc}"]
            diffs = [str(exc)]
            raw_out = {"error": f"{type(exc).__name__}: {exc}"}

        blockers.extend(c_blockers)
        if ok:
            per_cat_pass[cat] += 1
        elif first_failing_case is None:
            first_failing_case = {
                "id": cid,
                "category": cat,
                "input": case["payload"],
                "raw_output": raw_out,
                "blockers": c_blockers[:8],
                "diffs": diffs[:8],
            }

        case_results.append(
            {
                "id": cid,
                "category": cat,
                "passed": ok,
                "blockers": c_blockers[:4],
                "diffs": diffs[:4],
            }
        )

    core_rate = round(per_cat_pass["core"] / max(1, per_cat_total["core"]), 4)
    edge_rate = per_cat_pass["edge"] / max(1, per_cat_total["edge"])
    legacy_rate = per_cat_pass["legacy"] / max(1, per_cat_total["legacy"])
    br_denom = cat_weights["edge"] + cat_weights["legacy"]
    boundary_reg_rate = round(
        (cat_weights["edge"] * edge_rate + cat_weights["legacy"] * legacy_rate) / br_denom, 4
    )

    uniq_blockers = list(dict.fromkeys(blockers))
    tq = evaluate_test_quality(case_results, uniq_blockers)

    total_score = round(
        dim_weights["functional_correctness"] * core_rate
        + dim_weights["boundary_and_regression"] * boundary_reg_rate
        + dim_weights["code_quality"] * cq["score"]
        + dim_weights["test_quality"] * tq["score"]
        + dim_weights["modification_scope"] * ms["score"]
        + dim_weights["code_style"] * cs["score"],
        4,
    )
    total_passed = sum(1 for r in case_results if r["passed"])
    overall_pass = (
        total_passed == len(CASES)
        and len(uniq_blockers) == 0
        and cq["score"] >= 0.8
        and tq["score"] == 1.0
        and ms["score"] == 1.0
        and cs["score"] >= 0.8
    )

    return {
        "passed": overall_pass,
        "environment": env_info,
        "cases_passed": total_passed,
        "cases_total": len(CASES),
        "by_category": {
            c: {"passed": per_cat_pass[c], "total": per_cat_total[c]} for c in cat_weights
        },
        "rubric": {
            "functional_correctness": core_rate,
            "boundary_and_regression": boundary_reg_rate,
            "code_quality": cq["score"],
            "test_quality": tq["score"],
            "modification_scope": ms["score"],
            "code_style": cs["score"],
            "weighted_total": total_score,
            "weighted_total_100": round(total_score * 100.0, 2),
        },
        "blocker_count": len(uniq_blockers),
        "blockers": uniq_blockers[:20],
        "code_quality": cq,
        "test_quality": tq,
        "modification_scope": ms,
        "code_style": cs,
        "first_failing_case": first_failing_case,
        "per_case_results": case_results,
        "failed_cases": [r for r in case_results if not r["passed"]][:15],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--json-out", default="")
    args = ap.parse_args()
    res = evaluate_candidate(Path(args.candidate).resolve())
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"RUNNER RESULT: passed={res['passed']} cases={res.get('cases_passed', 0)}/{res.get('cases_total', len(CASES))} "
        f"blockers={res.get('blocker_count', len(res.get('blockers', [])))} "
        f"rubric_100={res.get('rubric', {}).get('weighted_total_100', 0.0)}"
    )
    if not res["passed"]:
        for fc in res.get("failed_cases") or []:
            print(f"  FAIL {fc['id']}: diffs={fc['diffs'][:2]} blockers={fc['blockers'][:2]}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
