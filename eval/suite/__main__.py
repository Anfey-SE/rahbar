"""CLI entry point: python -m eval.suite."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from .e2e import compute_judge_agreement, rejudge_results
from .runner import (
    ChromaComponentRetriever,
    _format_markdown_summary,
    compute_repeat_diff,
    run_suite,
)


def _run_judge_agreement(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Compute judge vs human agreement.")
    parser.add_argument("--done", default="eval/judge_check_done.md")
    parser.add_argument("--results", default=None, help="Optional suite JSON with verdicts_by_id")
    parser.add_argument("--out", default="eval/results/judge-agreement.json")
    args = parser.parse_args(argv)
    done_path = Path(args.done)
    if not done_path.is_file():
        print(f"ERROR: file not found: {done_path}", file=sys.stderr)
        return 1
    res_path = Path(args.results) if args.results else None
    rep = compute_judge_agreement(done_path, Path(args.out), results_path=res_path)
    print(f"n_labeled={rep['n_labeled']} agreed={rep['agreed']} agreement_rate={rep['agreement_rate']}")
    print(f"confusion_matrix={rep['confusion_matrix']}")
    return 0


def _run_rejudge(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Re-run judge only on stored E2E results.")
    parser.add_argument("--results", required=True, help="Path to suite-*.json file")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)
    res_path = Path(args.results)
    if not res_path.is_file():
        print(f"ERROR: results file not found: {res_path}", file=sys.stderr)
        return 1
    ollama_url = os.environ.get("OLLAMA_URL", "http://172.21.64.1:11434")
    data = rejudge_results(res_path, ollama_url=ollama_url, seed=args.seed)
    md_path = res_path.with_suffix(".md")
    if md_path.exists():
        md_path.write_text(_format_markdown_summary(data), encoding="utf-8")
    e2e = data["levels"]["e2e"]
    print(
        f"rejudged={res_path.name} answered={len(data.get('verdicts_by_id', {}))} "
        f"faithfulness={e2e['faithfulness']:.4f} lexical_support={e2e['lexical_support']:.4f}"
    )
    return 0


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "judge-agreement":
        return _run_judge_agreement(sys.argv[2:])
    if len(sys.argv) > 1 and sys.argv[1] == "rejudge":
        return _run_rejudge(sys.argv[2:])

    parser = argparse.ArgumentParser(description="RAHBAR RAGOps evaluation suite.")
    parser.add_argument("--golden", required=True, help="Path to eval/golden.jsonl")
    parser.add_argument("--api", required=True, help="Base URL of running RAHBAR API")
    parser.add_argument("--collection", required=True, help="Expected Chroma collection name")
    parser.add_argument("--out", required=True, help="Output directory for JSON/MD results")
    parser.add_argument("--quick", action="store_true", help="Run fixed 6-question quick subset")
    parser.add_argument("--seed", type=int, default=42, help="Random seed (default: 42)")
    parser.add_argument(
        "--pairs",
        default="eval/pairs.jsonl",
        help="Path to paraphrase/unrelated pairs JSONL (default: eval/pairs.jsonl)",
    )
    parser.add_argument(
        "--noise-collection",
        default=None,
        help="Optional Chroma collection with +3 irrelevant docs for noise test",
    )
    parser.add_argument(
        "--no-noise",
        action="store_true",
        help="Skip typo and irrelevant-doc noise tests",
    )
    parser.add_argument("--e2e", action="store_true", help="Run end-to-end API + faithfulness judge")
    parser.add_argument("--e2e-limit", type=int, default=None, help="Cap e2e questions (for bad candidates)")
    parser.add_argument("--repeat", type=int, default=1, help="Run the full suite N times (e.g. 2)")
    parser.add_argument(
        "--judge-template",
        default="eval/judge_check_template.md",
        help="Where to write judge check template during --e2e",
    )
    args = parser.parse_args()

    golden_path = Path(args.golden)
    if not golden_path.is_file():
        print(f"ERROR: golden file not found: {golden_path}", file=sys.stderr)
        return 1

    pairs_path = Path(args.pairs) if args.pairs else None
    noise_ret = None
    if args.noise_collection and not args.no_noise and not args.quick:
        embed_model = os.environ.get("EMBED_MODEL", "nomic-embed-text")
        embed_provider = os.environ.get(
            "EMBED_PROVIDER", "hash" if embed_model == "hash-768" else "ollama"
        )
        noise_ret = ChromaComponentRetriever(
            collection_name=args.noise_collection,
            embed_model=embed_model,
            embed_provider=embed_provider,
            chroma_host=os.environ.get("CHROMA_HOST", "localhost"),
            chroma_port=int(os.environ.get("CHROMA_PORT", 8000)),
            ollama_url=os.environ.get("OLLAMA_URL", "http://172.21.64.1:11434"),
        )

    runs: list[tuple[dict[str, object], Path, Path]] = []
    try:
        for run_idx in range(args.repeat):
            if run_idx > 0:
                time.sleep(1.1)
            result, json_path, md_path = run_suite(
                golden_path=golden_path,
                api_url=args.api,
                collection_name=args.collection,
                out_dir=Path(args.out),
                quick=args.quick,
                seed=args.seed,
                pairs_path=pairs_path,
                noise_retriever=noise_ret,
                run_noise=not args.no_noise,
                run_e2e=args.e2e,
                e2e_limit=args.e2e_limit,
                judge_template_path=Path(args.judge_template) if (args.e2e and run_idx == 0) else None,
            )
            runs.append((result, json_path, md_path))
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    result, json_path, md_path = runs[-1]
    if len(runs) >= 2:
        r1 = runs[0][0]
        r2 = runs[-1][0]
        r2["repeat_diff"] = compute_repeat_diff(r1, r2)  # type: ignore[arg-type]
        json_text = json.dumps(r2, indent=2)
        json_path.write_text(json_text, encoding="utf-8")
        (Path(args.out) / "latest.json").write_text(json_text, encoding="utf-8")
        md_path.write_text(_format_markdown_summary(r2), encoding="utf-8")  # type: ignore[arg-type]

    comp = result["levels"]["component"]  # type: ignore[index]
    print(f"collection={result['collection']}")
    print(f"quick={result['quick']} n_questions={result['n_questions']}")
    print(f"evaluated={comp['n_evaluated']} skipped={len(result['skipped'])}")  # type: ignore[arg-type]
    print(
        f"recall@3={comp['recall_at_3']:.4f} "
        f"recall@5={comp['recall_at_5']:.4f} "
        f"mrr={comp['mrr']:.4f} "
        f"ndcg@5={comp['ndcg_at_5']:.4f}"
    )
    e2e = result["levels"]["e2e"]  # type: ignore[index]
    if e2e.get("faithfulness") is not None:
        print(
            f"faithfulness={e2e['faithfulness']:.4f} "
            f"abstention={e2e.get('abstention_correctness')} "
            f"citation_validity={e2e['citation_validity']:.4f} "
            f"p50={e2e['latency_p50_ms']}ms p95={e2e['latency_p95_ms']}ms"
        )
    print(f"result_json={json_path}")
    print(f"result_md={md_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
