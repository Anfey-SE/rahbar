"""Compare baseline vs candidate evaluation suite JSON files (Assignment 03, Part C1)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# Tuple: (display_name, level_key, metric_key, higher_is_better)
_METRICS: list[tuple[str, str, str, bool]] = [
    ("module.paraphrase_gap", "module", "paraphrase_gap", True),
    ("module.embed_ms_per_chunk", "module", "embed_ms_per_chunk", False),
    ("module.max_determinism_diff", "module", "max_determinism_diff", False),
    ("component.recall_at_3", "component", "recall_at_3", True),
    ("component.recall_at_5", "component", "recall_at_5", True),
    ("component.mrr", "component", "mrr", True),
    ("component.ndcg_at_5", "component", "ndcg_at_5", True),
    ("e2e.faithfulness", "e2e", "faithfulness", True),
    ("e2e.lexical_support", "e2e", "lexical_support", True),
    ("e2e.abstention_correctness", "e2e", "abstention_correctness", True),
    ("e2e.citation_validity", "e2e", "citation_validity", True),
    ("e2e.latency_p50_ms", "e2e", "latency_p50_ms", False),
    ("e2e.latency_p95_ms", "e2e", "latency_p95_ms", False),
]


def compare_results(baseline: dict[str, Any], candidate: dict[str, Any]) -> list[dict[str, Any]]:
    """Compute absolute diff, relative diff, and better/same/worse verdict per metric."""
    rows: list[dict[str, Any]] = []
    b_levels = baseline.get("levels") or {}
    c_levels = candidate.get("levels") or {}

    for label, lvl, key, higher_better in _METRICS:
        b_val = (b_levels.get(lvl) or {}).get(key)
        c_val = (c_levels.get(lvl) or {}).get(key)
        if b_val is None or c_val is None:
            continue
        bf = float(b_val)
        cf = float(c_val)
        abs_diff = cf - bf
        rel_pct = ((abs_diff / bf) * 100.0) if bf != 0.0 else None

        if abs(abs_diff) < 1e-6:
            verdict = "same"
        elif (abs_diff > 0 and higher_better) or (abs_diff < 0 and not higher_better):
            verdict = "better"
        else:
            verdict = "worse"

        rows.append({
            "metric": label,
            "baseline": round(bf, 4),
            "candidate": round(cf, 4),
            "abs_diff": round(abs_diff, 4),
            "rel_diff_pct": round(rel_pct, 2) if rel_pct is not None else None,
            "verdict": verdict,
        })
    return rows


def format_compare_markdown(
    baseline: dict[str, Any],
    candidate: dict[str, Any],
    rows: list[dict[str, Any]],
) -> str:
    """Render comparison table in Markdown."""
    b_col = baseline.get("collection", "baseline")
    c_col = candidate.get("collection", "candidate")
    b_nq = baseline.get("n_questions", "?")
    c_nq = candidate.get("n_questions", "?")
    lines = [
        f"# Comparison: `{b_col}` (baseline, n_questions={b_nq}) vs `{c_col}` (candidate, n_questions={c_nq})",
        "",
        "| Metric | Baseline | Candidate | Abs Diff | Rel Diff | Verdict |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        rel_str = f"{r['rel_diff_pct']:+.2f}%" if r["rel_diff_pct"] is not None else "n/a"
        lines.append(
            f"| {r['metric']} | {r['baseline']} | {r['candidate']} | "
            f"{r['abs_diff']:+.4f} | {rel_str} | {r['verdict']} |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare baseline vs candidate suite results.")
    parser.add_argument("baseline", help="Path to baseline suite JSON")
    parser.add_argument("candidate", help="Path to candidate suite JSON")
    parser.add_argument(
        "--out",
        default=None,
        help="Output Markdown path (default: eval/results/compare-<cand>.md)",
    )
    args = parser.parse_args()

    b_path = Path(args.baseline)
    c_path = Path(args.candidate)
    if not b_path.is_file() or not c_path.is_file():
        print("ERROR: baseline or candidate file not found", file=sys.stderr)
        return 1

    b_data = json.loads(b_path.read_text(encoding="utf-8"))
    c_data = json.loads(c_path.read_text(encoding="utf-8"))
    rows = compare_results(b_data, c_data)
    md = format_compare_markdown(b_data, c_data, rows)

    c_col = str(c_data.get("collection", "candidate")).replace("/", "_")
    out_path = Path(args.out) if args.out else Path("eval/results") / f"compare-{c_col}.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(md, encoding="utf-8")

    print(md)
    print(f"saved={out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

