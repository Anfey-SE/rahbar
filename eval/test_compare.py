"""Offline unit tests for eval.compare (Assignment 03, Part C1)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from eval.compare import compare_results, format_compare_markdown, main


def test_compare_results_and_cli(tmp_path: Path, monkeypatch: object) -> None:
    baseline = {
        "collection": "rahbar",
        "levels": {
            "component": {"recall_at_5": 0.90, "mrr": 0.70},
            "e2e": {"faithfulness": 0.80, "latency_p95_ms": 5000.0},
        },
    }
    candidate = {
        "collection": "cand_800_150",
        "levels": {
            "component": {"recall_at_5": 0.92, "mrr": 0.70},
            "e2e": {"faithfulness": 0.75, "latency_p95_ms": 4000.0},
        },
    }
    rows = compare_results(baseline, candidate)
    by_metric = {r["metric"]: r for r in rows}
    assert by_metric["component.recall_at_5"]["verdict"] == "better"
    assert by_metric["component.mrr"]["verdict"] == "same"
    assert by_metric["e2e.faithfulness"]["verdict"] == "worse"
    assert by_metric["e2e.latency_p95_ms"]["verdict"] == "better"

    md = format_compare_markdown(baseline, candidate, rows)
    assert "cand_800_150" in md

    b_file = tmp_path / "b.json"
    c_file = tmp_path / "c.json"
    out_md = tmp_path / "cmp.md"
    b_file.write_text(json.dumps(baseline), encoding="utf-8")
    c_file.write_text(json.dumps(candidate), encoding="utf-8")

    import pytest
    assert isinstance(monkeypatch, pytest.MonkeyPatch)
    monkeypatch.setattr(sys, "argv", ["eval.compare", str(b_file), str(c_file), "--out", str(out_md)])
    assert main() == 0
    assert out_md.is_file()

