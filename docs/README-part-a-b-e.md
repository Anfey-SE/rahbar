# Member 2 Commands Reference (Parts A, B, C1, E)

All commands below were verified by real execution against Chroma (`localhost:8000`) and Ollama (`$OLLAMA_URL`).

## Part A: Ingestion, Verification, Archive, Restore, Delete
```bash
# Ingest with verification and incremental updates
cd indexer && python -m pipeline.run --input ../corpus/raw --data-dir /tmp/data_a --collection ragops_demo

# Print verification report table
cd indexer && python -m pipeline.admin report ../eval/results/verify-batchB-20261125T104721Z.json

# List documents in collection, archive/restore a logical doc, or delete with no orphans
cd indexer && python -m pipeline.admin list --collection ragops_demo
cd indexer && python -m pipeline.admin archive --collection ragops_demo --doc-id <doc_id>
cd indexer && python -m pipeline.admin restore --collection ragops_demo --doc-id <doc_id>
cd indexer && python -m pipeline.admin delete --collection ragops_demo --doc-id <doc_id> --yes
```

## Part B: Golden Set & One-Command Three-Level Suite
```bash
# Build and validate eval/golden.jsonl
python -m eval.golden build && python -m eval.golden validate

# Run full suite (module + component + noise + e2e + --repeat 2)
python -m eval.suite \
  --golden eval/golden.jsonl \
  --api http://127.0.0.1:8002 \
  --collection rahbar \
  --out eval/results \
  --pairs eval/pairs.jsonl \
  --noise-collection rahbar_noise \
  --e2e \
  --repeat 2

# Compute human vs judge agreement after filling eval/judge_check_done.md
python -m eval.suite judge-agreement --done eval/judge_check_done.md --out eval/results/judge-agreement.json
```

## Part C1: Baseline vs Candidate Comparison
```bash
python -m eval.compare eval/results/suite-20261128T120600Z.json eval/results/suite-20261128T131554Z.json --out eval/results/compare-cand_800_150.md
python -m eval.compare eval/results/suite-20261128T120600Z.json eval/results/suite-20261128T133822Z.json --out eval/results/compare-cand_100_0.md
```

## Part E: Live Query Coverage
```bash
python -m eval.coverage \
  --golden eval/golden.jsonl \
  --queries eval/live_queries.jsonl \
  --threshold 0.62 \
  --out eval/results
```
