# Evaluation Suite Summary (20261128T164025Z)

- **Collection:** `cand_100_0`
- **Embed Model:** `nomic-embed-text`
- **Seed:** `42` | **Quick:** `False` | **Questions:** `47`
- **Elapsed:** `19.65s`

## Configuration

| Setting | Value |
| --- | --- |
| embed_model | `nomic-embed-text` |
| collection | `cand_100_0` |
| relevance_floor | `0.6` |
| top_k | `5` |
| temperature | `0.2` |
| llm_model | `llama3.2:3b` |
| chunk_size | `100` |
| chunk_overlap | `0` |

## Component Level (Retrieval)

| Metric | Value |
| --- | --- |
| recall@3 | 0.7903 |
| recall@5 | 0.8871 |
| MRR | 0.6500 |
| nDCG@5 | 0.7057 |
| Evaluated | 31 |
| Skipped | 16 |

## Module Level (Embedding)

| Metric | Value |
| --- | --- |
| Paraphrase mean cosine | 0.8033 |
| Unrelated mean cosine | 0.371 |
| Paraphrase gap | 0.4324 |
| Embed mean (ms/chunk) | 147.84 |
| Embed p95 (ms/chunk) | 350.18 |
| Max determinism diff | 0.0 |
