"""Offline unit tests for eval.report_tables (Assignment 03, Part G)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from eval.report_tables import build_report_tables, main


def test_build_report_tables_offline(tmp_path: Path, monkeypatch: object) -> None:
    res_dir = tmp_path / "results"
    res_dir.mkdir()
    (res_dir / "coverage-before.json").write_text(
        json.dumps({"threshold": 0.62, "covered_count": 30, "total_queries": 40, "coverage_share": 0.75, "passed": False}),
        encoding="utf-8",
    )
    (res_dir / "coverage-after.json").write_text(
        json.dumps({"threshold": 0.62, "covered_count": 37, "total_queries": 40, "coverage_share": 0.925, "passed": True}),
        encoding="utf-8",
    )
    md = build_report_tables(res_dir)
    assert "75.0%" in md
    assert "92.5%" in md

    out_md = tmp_path / "tables.md"
    import pytest
    assert isinstance(monkeypatch, pytest.MonkeyPatch)
    monkeypatch.setattr(sys, "argv", ["eval.report_tables", "--results", str(res_dir), "--out", str(out_md)])
    assert main() == 0
    assert out_md.is_file()
