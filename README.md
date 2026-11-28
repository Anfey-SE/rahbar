# RAHBAR

[![CI](https://github.com/Anfey-SE/rahbar/actions/workflows/ci.yml/badge.svg)](https://github.com/Anfey-SE/rahbar/actions/workflows/ci.yml)

RAHBAR is a grounded Retrieval-Augmented Generation (RAG) service for FAST-NUCES students. It answers questions about university policies, academic rules, and fee structures using a verified corpus of official documents — and explicitly declines to answer when the corpus does not contain the information.

## Architecture

```mermaid
graph LR
    UI["UI<br/>(nginx, port 8080)"] -->|/api| API["API<br/>(FastAPI × 3)"]
    API -->|query| CHROMA["Chroma<br/>(StatefulSet)"]
    API -->|cache| REDIS["Redis<br/>(Deployment)"]
    API -->|generate| OLLAMA["Ollama<br/>(host)"]
    INDEXER["Indexer Job<br/>(one-shot)"] -->|write| CHROMA
    INGRESS["Ingress (nginx)"] --> UI
    INGRESS --> API
```

## Quick Start (from a clean clone)

```bash
# 1. Start minikube
minikube start --driver=docker --cni=calico --memory=4096 --cpus=4

# 2. Enable ingress
minikube addons enable ingress

# 3. Build and load images
make images

# 4. Apply manifests (dev overlay)
kubectl apply -k k8s/overlays/dev

# 5. Run the dummy indexer (week 1 / CI)
kubectl wait --for=condition=complete job/indexer -n rahbar --timeout=120s

# 6. Add local DNS entry
echo "$(minikube ip) rahbar.local" | sudo tee -a /etc/hosts

# 7. Ask a question
make ask Q="What is the minimum attendance to sit the final exam?"
```

## Apply Order

```bash
kubectl apply -k k8s/overlays/dev        # namespace, configmap, services, deployments, ingress, hpa
kubectl rollout status deployment/api -n rahbar
```

## API Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/healthz` | Liveness — returns `{"status":"alive"}` instantly |
| GET | `/readyz` | Readiness — checks Chroma, Redis, embed-model pin |
| GET | `/metrics` | Prometheus metrics (request count, latency) |
| POST | `/api/ask` | Answer a question from the corpus |

### Example request

```bash
curl -s http://rahbar.local/api/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What CGPA is needed to avoid academic warning?"}' | jq .
```

```json
{
  "request_id": "b66f4d64-...",
  "answer": "A student must maintain a CGPA of at least 2.00 to avoid academic warning.",
  "citations": [{"source": "academic-rules-handbook-jun-2026.pdf", "section": "5.4", "page": 12}],
  "answered_from_context": true,
  "confidence": "high",
  "retrieved": [...],
  "provider": "ollama"
}
```

## Running the Indexer

```bash
# Dummy index (no model needed — for dev/CI)
kubectl create job reindex-$(date +%s) --from=cronjob/reindex -n rahbar

# Or directly in WSL
wsl -d Ubuntu-22.04 -e bash -lc "cd /mnt/c/Users/DELL/rahbar && python -m pipeline.run --dummy"
```

The indexer is a one-shot Kubernetes Job (`k8s/base/indexer-job.yaml`). A weekly CronJob (`reindex`) re-indexes automatically.

## Cluster Start Instructions

```bash
# minikube (Windows/WSL)
minikube start --driver=docker --cni=calico --memory=4096 --cpus=4
minikube addons enable ingress
minikube tunnel   # in a separate terminal (for Ingress on port 80)
```

## Configuration

All settings come from the ConfigMap `rahbar-config` in namespace `rahbar`. Key variables:

| Variable | Default | Purpose |
|----------|---------|---------|
| `EMBED_MODEL` | `nomic-embed-text` | Embedding model (must match what indexer used; `hash-768` for offline CI) |
| `EMBED_PROVIDER` | `ollama` | Embedding provider: `ollama` (default) or `hash` (offline deterministic) |
| `RETRIEVER` | `chroma` | `stub` or `chroma` |
| `LLM_PROVIDER` | `ollama-host` | `stub`, `ollama-host`, or `hosted` |
| `RELEVANCE_FLOOR` | `0.60` | Cosine similarity threshold for abstention (0.20 for CI fixtures) |
| `CHUNK_SIZE` | `600` | Shipped chunk size in words (measured optimal on golden set) |
| `CHUNK_OVERLAP` | `100` | Chunk overlap in words |
| `CACHE_THRESHOLD` | `0.92` | Semantic cache hit cosine similarity threshold in Redis |
| `CHROMA_HOST` | `chroma` | Chroma service name |
| `REDIS_HOST` | `redis` | Redis service name |

## Team

- **Member 1 (Humna Attique)** — Platform & DevOps (Dockerfiles, Kubernetes manifests, CI/CD, /readyz, embedding pin, infra docs)
- **Member 2 (Amna Hafeez / Ashley)** — RAG pipeline (Corpus selection & fetch, 5 indexer stages, ChromaRetriever, LLM providers, evaluation engine, semantic cache, chunk tuning)

## Deploy: exact apply order (from a clean clone)

1. Start the cluster (Calico is required for NetworkPolicy):
   minikube start --driver=docker --cni=calico --memory=4096 --cpus=4
   minikube addons enable metrics-server
   minikube addons enable ingress
2. Build the images and load them into minikube:
   docker build -t rahbar-api:dev api
   docker build -t rahbar-indexer:dev indexer
   docker build -t rahbar-ui:dev ui
   for i in rahbar-api rahbar-indexer rahbar-ui; do minikube image load $i:dev; done
3. Apply everything:
   kubectl apply -k k8s/overlays/dev
4. Wait for the indexer Job and the API:
   kubectl wait --for=condition=complete job/indexer -n rahbar --timeout=300s
   kubectl rollout status deployment/api -n rahbar
5. Ask a question:
   kubectl port-forward -n rahbar svc/api 8000:8000
   curl -X POST localhost:8000/api/ask -H 'Content-Type: application/json' -d '{"question":"What is the attendance policy?"}'
6. Re-index without a redeploy:
   kubectl create job --from=cronjob/reindex manual-reindex-1 -n rahbar
7. Hosted LLM only: export LLM_API_KEY=... && kubectl create secret generic rahbar-secret -n rahbar --from-literal=LLM_API_KEY="$LLM_API_KEY"

The committed ConfigMap runs the stub retriever and dummy index so the stack comes up with no model.

## Parts A, B, C1 and E (Member 2)

All commands below were verified by real execution against Chroma (`localhost:8000`) and Ollama (`$OLLAMA_URL`).

### Part A: Ingestion, Verification, Archive, Restore, Delete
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

### Part B: Golden Set & One-Command Three-Level Suite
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

# Re-run judge only on stored E2E results, and compute human vs judge agreement
python -m eval.suite rejudge --results eval/results/suite-20261128T120600Z.json
python -m eval.suite judge-agreement --done eval/judge_check_done.md --results eval/results/suite-20261128T120600Z.json --out eval/results/judge-agreement.json
```

### Part C1: Baseline vs Candidate Comparison
```bash
python -m eval.compare eval/results/comp47-rahbar.json eval/results/comp47-cand_800_150.json --out eval/results/compare-cand_800_150.md
python -m eval.compare eval/results/comp47-rahbar.json eval/results/comp47-cand_100_0.json --out eval/results/compare-cand_100_0.md
```

### Part E: Live Query Coverage
```bash
python -m eval.coverage \
  --golden eval/golden.jsonl \
  --queries eval/live_queries.jsonl \
  --threshold 0.62 \
  --out eval/results
```
