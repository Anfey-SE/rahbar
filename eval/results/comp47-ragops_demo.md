# Evaluation Suite Summary (20261128T164049Z)

- **Collection:** `ragops_demo`
- **Embed Model:** `nomic-embed-text`
- **Seed:** `42` | **Quick:** `False` | **Questions:** `47`
- **Elapsed:** `23.26s`

## Configuration

| Setting | Value |
| --- | --- |
| embed_model | `nomic-embed-text` |
| collection | `ragops_demo` |
| relevance_floor | `0.6` |
| top_k | `5` |
| temperature | `0.2` |
| llm_model | `llama3.2:3b` |
| chunk_size | `600` |
| chunk_overlap | `100` |

## Component Level (Retrieval)

| Metric | Value |
| --- | --- |
| recall@3 | 0.2353 |
| recall@5 | 0.2353 |
| MRR | 0.1863 |
| nDCG@5 | 0.1989 |
| Evaluated | 34 |
| Skipped | 13 |

## Module Level (Embedding)

| Metric | Value |
| --- | --- |
| Paraphrase mean cosine | 0.8033 |
| Unrelated mean cosine | 0.371 |
| Paraphrase gap | 0.4324 |
| Embed mean (ms/chunk) | 187.67 |
| Embed p95 (ms/chunk) | 460.62 |
| Max determinism diff | 0.0 |
