"""Offline unit tests for eval.coverage (Assignment 03, Part E)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from eval.coverage import compute_coverage, main


def test_coverage_fail_and_pass_offline(tmp_path: Path, monkeypatch: object) -> None:
    golden = tmp_path / "golden.jsonl"
    queries = tmp_path / "live.jsonl"

    golden.write_text(
        json.dumps({"id": "g01", "question": "attendance rule"}) + "\n",
        encoding="utf-8",
    )
    queries.write_text(
        json.dumps({"id": "lq01", "query": "attendance rule", "kind": "in_domain"})
        + "\n"
        + json.dumps({"id": "lq02", "query": "bus shuttle route", "kind": "off_topic", "topic": "transport"})
        + "\n",
        encoding="utf-8",
    )

    def fake_embed_batch(texts: list[str]) -> list[list[float]]:
        out = []
        for t in texts:
            if "attendance" in t:
                out.append([1.0, 0.0])
            else:
                out.append([0.0, 1.0])
        return out

    rep = compute_coverage(
        golden_path=golden,
        queries_path=queries,
        threshold=0.60,
        min_coverage=0.85,
        embed_batch_fn=fake_embed_batch,
    )
    assert rep["coverage_share"] == 0.5
    assert rep["passed"] is False
    assert "transport" in rep["uncovered_topics"]

    import pytest
    assert isinstance(monkeypatch, pytest.MonkeyPatch)
    monkeypatch.setattr("eval.coverage.ollama_embed_batch", lambda ts, **kw: fake_embed_batch(ts))
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "eval.coverage",
            "--golden",
            str(golden),
            "--queries",
            str(queries),
            "--threshold",
            "0.60",
            "--out",
            str(tmp_path / "out"),
        ],
    )
    assert main() == 1

