# Evaluation Suite Summary (20261128T163944Z)

- **Collection:** `rahbar`
- **Embed Model:** `nomic-embed-text`
- **Seed:** `42` | **Quick:** `False` | **Questions:** `47`
- **Elapsed:** `73.16s`

## Configuration

| Setting | Value |
| --- | --- |
| embed_model | `nomic-embed-text` |
| collection | `rahbar` |
| relevance_floor | `0.6` |
| top_k | `5` |
| temperature | `0.2` |
| llm_model | `llama3.2:3b` |
| chunk_size | `600` |
| chunk_overlap | `100` |

## Component Level (Retrieval)

| Metric | Value |
| --- | --- |
| recall@3 | 0.8548 |
| recall@5 | 0.9032 |
| MRR | 0.6909 |
| nDCG@5 | 0.7406 |
| Evaluated | 31 |
| Skipped | 16 |

## Module Level (Embedding)

| Metric | Value |
| --- | --- |
| Paraphrase mean cosine | 0.8033 |
| Unrelated mean cosine | 0.371 |
| Paraphrase gap | 0.4324 |
| Embed mean (ms/chunk) | 509.26 |
| Embed p95 (ms/chunk) | 1759.56 |
| Max determinism diff | 0.0 |

## Noise Test (Component Level)

| Condition | recall@3 | recall@5 | MRR | nDCG@5 |
| --- | --- | --- | --- | --- |
| clean | 0.8548 | 0.9032 | 0.6909 | 0.7406 |
| irrelevant_docs | 0.8548 | 0.9032 | 0.6909 | 0.7406 |
| typos | 0.7581 | 0.7903 | 0.6570 | 0.6824 |
