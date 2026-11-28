"""Generate docs/report-tables.md strictly from real JSON result files (Assignment 03, Part G)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def _load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def build_report_tables(results_dir: Path) -> str:
    """Build Markdown tables from real result JSON files under results_dir."""
    lines: list[str] = ["# Report Tables (Generated from Real Result Files)", ""]

    # 1. Part A: Verification & Incremental Update
    verify_files = sorted(results_dir.glob("verify-batchB-*.json"))
    ingest_files = sorted(results_dir.glob("ingest-*.json"))
    if verify_files:
        vdata = _load(verify_files[-1])
        lines.extend([
            f"## Part A1: Batch B Verification (`{verify_files[-1].name}`)",
            "",
            "| File | Quality | Completeness | Recency | Uniqueness | Decision |",
            "| --- | --- | --- | --- | --- | --- |",
        ])
        for r in vdata.get("results", []):
            raw_ch = r.get("checks", {})
            ch = (
                {item.get("check", item.get("name", "")): item for item in raw_ch}
                if isinstance(raw_ch, list)
                else raw_ch
            )

            def _st(k: str, checks_map: dict[str, Any] = ch) -> str:
                c = checks_map.get(k, {})
                if c.get("skipped"):
                    return "skipped"
                return "pass" if c.get("pass") else "fail"
            lines.append(
                f"| `{r.get('file')}` | {_st('quality')} | {_st('completeness')} | "
                f"{_st('recency')} | {_st('uniqueness')} | {r.get('decision')} |"
            )
        lines.append("")

    if ingest_files:
        idata = _load(ingest_files[-1])
        cnt = idata.get("counts", idata)
        lines.extend([
            f"## Part A2: Ingestion Counts (`{ingest_files[-1].name}`)",
            "",
            "| Metric | Value |",
            "| --- | --- |",
        ])
        for k in (
            "documents_seen",
            "documents_passed",
            "documents_quarantined",
            "chunks_embedded",
            "chunks_skipped",
            "chunks_deleted",
            "documents_archived",
        ):
            if k in cnt:
                lines.append(f"| `{k}` | {cnt[k]} |")
        lines.append("")

    # Collect suite runs by collection
    suites_by_col: dict[str, list[tuple[Path, dict[str, Any]]]] = {}
    for p in sorted(results_dir.glob("suite-*.json")):
        d = _load(p)
        suites_by_col.setdefault(str(d.get("collection", "")), []).append((p, d))

    # 2. Part B: Baseline rahbar (Three Levels + Noise + Stochasticity)
    rahbar_runs = [
        (p, d) for p, d in suites_by_col.get("rahbar", [])
        if (d.get("levels", {}).get("e2e") or {}).get("faithfulness") is not None
    ]
    if rahbar_runs:
        b_path, b_data = rahbar_runs[-1]
        lvl = b_data["levels"]
        mod = lvl.get("module") or {}
        comp = lvl.get("component") or {}
        e2e = lvl.get("e2e") or {}
        lines.extend([
            f"## Part B: Baseline Three-Level Summary (`{b_path.name}`)",
            "",
            "| Level | Metric | Value |",
            "| --- | --- | --- |",
            f"| Module | Paraphrase mean cosine | {mod.get('paraphrase_mean_cosine')} |",
            f"| Module | Unrelated mean cosine | {mod.get('unrelated_mean_cosine')} |",
            f"| Module | Paraphrase gap | {mod.get('paraphrase_gap')} |",
            f"| Module | Embed mean / p95 (ms/chunk) | {mod.get('embed_ms_per_chunk')} / {mod.get('embed_p95_ms_per_chunk')} |",
            f"| Module | Max determinism diff | {mod.get('max_determinism_diff')} |",
            f"| Component | recall@3 | {comp.get('recall_at_3')} |",
            f"| Component | recall@5 | {comp.get('recall_at_5')} |",
            f"| Component | MRR | {comp.get('mrr')} |",
            f"| Component | nDCG@5 | {comp.get('ndcg_at_5')} |",
            f"| End-to-End | Faithfulness (3B judge) | {e2e.get('faithfulness')} |",
            f"| End-to-End | Lexical support | {e2e.get('lexical_support')} |",
            f"| End-to-End | Abstention correctness | {e2e.get('abstention_correctness')} |",
            f"| End-to-End | Citation validity | {e2e.get('citation_validity')} |",
            f"| End-to-End | Latency p50 / p95 (ms) | {e2e.get('latency_p50_ms')} / {e2e.get('latency_p95_ms')} |",
            "",
        ])

        noise = lvl.get("noise") or {}
        if noise:
            lines.extend([
                "## Part B: Noise Test (`rahbar` vs `rahbar_noise` vs Typos)",
                "",
                "| Condition | recall@3 | recall@5 | MRR | nDCG@5 |",
                "| --- | --- | --- | --- | --- |",
            ])
            for cond in ("clean", "irrelevant_docs", "typos"):
                if cond in noise:
                    c = noise[cond]
                    lines.append(
                        f"| {cond} | {c['recall_at_3']:.4f} | {c['recall_at_5']:.4f} | "
                        f"{c['mrr']:.4f} | {c['ndcg_at_5']:.4f} |"
                    )
            lines.append("")

        rep = b_data.get("repeat_diff") or {}
        if rep:
            lines.extend([
                "## Part B: Stochasticity (`--repeat 2` on `rahbar`)",
                "",
                "| Metric | Run 1 | Run 2 | Abs Diff |",
                "| --- | --- | --- | --- |",
            ])
            for k, v in rep.items():
                lines.append(f"| {k} | {v['run_1']} | {v['run_2']} | {v['abs_diff']} |")
            lines.append("")

    # 3. Part C1 & E3: Cross-collection comparison (consistent 47-Q component + E2E with n_questions noted)
    comp47_rows: list[tuple[str, dict[str, Any]]] = []
    for cname, label in (
        ("rahbar", "rahbar (baseline 600/100)"),
        ("cand_800_150", "cand_800_150 (Cand A 800/150)"),
        ("cand_100_0", "cand_100_0 (Cand B 100/0)"),
        ("ragops_demo", "ragops_demo (Batch A+B drift)"),
    ):
        p47 = results_dir / f"comp47-{cname}.json"
        if p47.is_file():
            comp47_rows.append((label, _load(p47)))

    if comp47_rows:
        lines.extend([
            "## Part C1 & E3: Consistent Component & Module Comparison (Final 47-Question Golden Set)",
            "",
            "| Collection | Golden Qs | Evaluated | R@3 | R@5 | MRR | nDCG@5 |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ])
        for label, d in comp47_rows:
            c = d["levels"]["component"]
            lines.append(
                f"| {label} | {d.get('n_questions')} | {c.get('n_evaluated')} | {c.get('recall_at_3')} | "
                f"{c.get('recall_at_5')} | {c.get('mrr')} | {c.get('ndcg_at_5')} |"
            )
        lines.append("")

    comp_rows: list[tuple[str, dict[str, Any]]] = []
    if rahbar_runs:
        comp_rows.append(("rahbar (baseline 600/100)", rahbar_runs[0][1]))
    for cname, label in (
        ("cand_800_150", "cand_800_150 (Cand A 800/150)"),
        ("cand_100_0", "cand_100_0 (Cand B 100/0, 12 e2e Qs)"),
        ("ragops_demo", "ragops_demo (Batch A+B drift)"),
    ):
        runs = suites_by_col.get(cname, [])
        if runs:
            comp_rows.append((label, runs[-1][1]))

    if comp_rows:
        lines.extend([
            "## Part C1 & E3: End-to-End Comparison (with Golden Set Version `n_questions`)",
            "",
            "| Collection | Golden Qs | Faith | LexSup | Abst | CitVal | p50 (ms) | p95 (ms) |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ])
        for label, d in comp_rows:
            e = d["levels"]["e2e"]
            lines.append(
                f"| {label} | {d.get('n_questions')} | {e.get('faithfulness')} | {e.get('lexical_support')} | "
                f"{e.get('abstention_correctness')} | {e.get('citation_validity')} | "
                f"{e.get('latency_p50_ms')} | {e.get('latency_p95_ms')} |"
            )
        lines.append("")

    # 4. Part E2 & E4: Coverage Before and After
    cov_before = results_dir / "coverage-before.json"
    cov_after = results_dir / "coverage-after.json"
    if cov_before.is_file() or cov_after.is_file():
        lines.extend([
            "## Part E: Query Coverage Before vs After",
            "",
            "| Stage | Threshold | Covered | Total | Share | Status |",
            "| --- | --- | --- | --- | --- | --- |",
        ])
        for stage, p in (("Before (E2)", cov_before), ("After (E4, +6 Qs)", cov_after)):
            if p.is_file():
                cd = _load(p)
                st = "PASS" if cd.get("passed") else "FAIL"
                lines.append(
                    f"| {stage} | {cd.get('threshold')} | {cd.get('covered_count')} | "
                    f"{cd.get('total_queries')} | {cd.get('coverage_share', 0)*100:.1f}% | {st} |"
                )
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build report Markdown tables from real JSONs.")
    parser.add_argument("--results", default="eval/results", help="Results directory")
    parser.add_argument("--out", default="docs/report-tables.md", help="Output Markdown path")
    args = parser.parse_args()

    md = build_report_tables(Path(args.results))
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(md, encoding="utf-8")
    print(f"wrote={out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
