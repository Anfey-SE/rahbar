"""CLI entry point: python -m eval.suite."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from .runner import ChromaComponentRetriever, run_suite


def main() -> int:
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
            ollama_url=os.environ.get("OLLAMA_URL", "http://172.17.0.1:11434"),
        )

    try:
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
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    comp = result["levels"]["component"]
    print(f"collection={result['collection']}")
    print(f"quick={result['quick']} n_questions={result['n_questions']}")
    print(f"evaluated={comp['n_evaluated']} skipped={len(result['skipped'])}")
    print(
        f"recall@3={comp['recall_at_3']:.4f} "
        f"recall@5={comp['recall_at_5']:.4f} "
        f"mrr={comp['mrr']:.4f} "
        f"ndcg@5={comp['ndcg_at_5']:.4f}"
    )
    print(f"result_json={json_path}")
    print(f"result_md={md_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
