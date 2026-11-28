"""Part E query coverage checker: python -m eval.coverage."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import urllib.request
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path
from typing import Any


def _cosine(v1: list[float], v2: list[float]) -> float:
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    dot = sum(a * b for a, b in zip(v1, v2))
    n1 = math.sqrt(sum(a * a for a in v1))
    n2 = math.sqrt(sum(b * b for b in v2))
    return (dot / (n1 * n2)) if (n1 > 0.0 and n2 > 0.0) else 0.0


def ollama_embed_batch(
    texts: list[str],
    ollama_url: str,
    model: str = "nomic-embed-text",
) -> list[list[float]]:
    """Embed texts via Ollama /api/embed in batches."""
    url = f"{ollama_url.rstrip('/')}/api/embed"
    vecs: list[list[float]] = []
    for i in range(0, len(texts), 32):
        batch = texts[i : i + 32]
        payload = json.dumps({"model": model, "input": batch}).encode("utf-8")
        req = urllib.request.Request(
            url, data=payload, headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        vecs.extend(data.get("embeddings") or [])
    return vecs


def compute_coverage(
    golden_path: Path,
    queries_path: Path,
    threshold: float,
    min_coverage: float = 0.85,
    embed_batch_fn: Callable[[list[str]], list[list[float]]] | None = None,
) -> dict[str, Any]:
    """Compute max cosine similarity of each live query to the golden set."""
    golden = [
        json.loads(ln)
        for ln in golden_path.read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    queries = [
        json.loads(ln)
        for ln in queries_path.read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]

    if embed_batch_fn is None:
        ollama_url = os.environ.get("OLLAMA_URL", "http://172.21.64.1:11434")
        model = os.environ.get("EMBED_MODEL", "nomic-embed-text")
        embed_batch_fn = lambda ts: ollama_embed_batch(ts, ollama_url=ollama_url, model=model)  # noqa: E731

    g_texts = [q["question"] for q in golden]
    q_texts = [q["query"] for q in queries]
    g_vecs = embed_batch_fn(g_texts)
    q_vecs = embed_batch_fn(q_texts)

    rows: list[dict[str, Any]] = []
    uncovered: list[dict[str, Any]] = []
    topics: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for q, qv in zip(queries, q_vecs):
        best_sim = -1.0
        best_id = ""
        best_q = ""
        for g, gv in zip(golden, g_vecs):
            sim = _cosine(qv, gv)
            if sim > best_sim:
                best_sim = sim
                best_id = g["id"]
                best_q = g["question"]

        covered = best_sim >= threshold
        row = {
            "id": q["id"],
            "query": q["query"],
            "kind": q.get("kind", "unknown"),
            "topic": q.get("topic", "in_domain"),
            "best_golden_id": best_id,
            "best_golden_question": best_q,
            "max_similarity": round(best_sim, 4),
            "covered": covered,
        }
        rows.append(row)
        if not covered:
            uncovered.append(row)
            topics[row["topic"]].append(row)

    total = len(rows)
    n_covered = total - len(uncovered)
    coverage_share = round(n_covered / total, 4) if total > 0 else 0.0

    return {
        "threshold": threshold,
        "min_coverage": min_coverage,
        "total_queries": total,
        "covered_count": n_covered,
        "uncovered_count": len(uncovered),
        "coverage_share": coverage_share,
        "passed": coverage_share >= min_coverage,
        "uncovered_topics": {k: [r["query"] for r in v] for k, v in topics.items()},
        "rows": rows,
    }


def _format_coverage_md(rep: dict[str, Any]) -> str:
    lines = [
        "# Query Coverage Report",
        "",
        f"- **Similarity threshold:** `{rep['threshold']}`",
        f"- **Required coverage:** `{rep['min_coverage'] * 100:.1f}%`",
        f"- **Covered:** `{rep['covered_count']} / {rep['total_queries']}` (`{rep['coverage_share'] * 100:.1f}%`)",
        f"- **Status:** `{'PASS' if rep['passed'] else 'FAIL'}`",
        "",
        "## Uncovered Topics",
        "",
    ]
    if not rep["uncovered_topics"]:
        lines.append("None (all queries covered).")
    else:
        for topic, qs in rep["uncovered_topics"].items():
            lines.append(f"- **{topic}** ({len(qs)}):")
            for q in qs:
                lines.append(f"  - {q}")
    lines.extend([
        "",
        "## Per-Query Similarities",
        "",
        "| ID | Kind | Best Golden | Max Sim | Covered |",
        "| --- | --- | --- | --- | --- |",
    ])
    for r in rep["rows"]:
        lines.append(
            f"| {r['id']} | {r['kind']} | {r['best_golden_id']} | {r['max_similarity']:.4f} | {r['covered']} |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Check live query coverage against golden set.")
    parser.add_argument("--golden", required=True, help="Path to eval/golden.jsonl")
    parser.add_argument("--queries", required=True, help="Path to eval/live_queries.jsonl")
    parser.add_argument("--threshold", type=float, required=True, help="Cosine similarity threshold")
    parser.add_argument("--min-coverage", type=float, default=0.85, help="Minimum covered fraction (default 0.85)")
    parser.add_argument("--out", required=True, help="Output directory")
    parser.add_argument("--tag", default="coverage", help="Output filename prefix")
    args = parser.parse_args()

    rep = compute_coverage(
        golden_path=Path(args.golden),
        queries_path=Path(args.queries),
        threshold=args.threshold,
        min_coverage=args.min_coverage,
    )

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / f"{args.tag}.json"
    md_path = out_dir / f"{args.tag}.md"
    json_path.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    md_path.write_text(_format_coverage_md(rep), encoding="utf-8")

    print(
        f"covered={rep['covered_count']}/{rep['total_queries']} "
        f"({rep['coverage_share'] * 100:.1f}%) threshold={rep['threshold']} "
        f"min={rep['min_coverage'] * 100:.1f}% status={'PASS' if rep['passed'] else 'FAIL'}"
    )
    print(f"uncovered_topics={list(rep['uncovered_topics'].keys())}")
    print(f"saved={json_path}")
    return 0 if rep["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())

