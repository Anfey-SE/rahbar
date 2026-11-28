# Report Tables (Generated from Real Result Files)

## Part A1: Batch B Verification (`verify-batchB-20261125T104721Z.json`)

| File | Quality | Completeness | Recency | Uniqueness | Decision |
| --- | --- | --- | --- | --- | --- |
| `b01_ai_policy.md` | pass | pass | pass | pass | accepted |
| `b02_grade_points.md` | pass | pass | pass | pass | accepted |
| `b03_course_withdrawal.md` | pass | pass | pass | pass | accepted |
| `b04_exact_dup_b01.md` | pass | pass | pass | fail | quarantined |
| `b05_exact_dup_b02.md` | pass | pass | pass | fail | quarantined |
| `b06_near_dup_b03.md` | pass | pass | pass | fail | quarantined |
| `b07_truncated_doc.md` | pass | fail | pass | fail | quarantined |
| `b08_corrupt_file.pdf` | fail | fail | fail | fail | quarantined |
| `b09_missing_metadata.md` | pass | fail | pass | pass | quarantined |
| `b10_academic_rules_v2.md` | pass | pass | pass | pass | accepted |
| `b11_prompt_injection.md` | pass | pass | pass | pass | accepted |
| `b12_uncovered_topic.md` | pass | pass | pass | pass | accepted |

## Part A2: Ingestion Counts (`ingest-20261125T104721Z.json`)

| Metric | Value |
| --- | --- |
| `documents_seen` | 12 |
| `documents_passed` | 6 |
| `documents_quarantined` | 6 |
| `chunks_embedded` | 6 |
| `chunks_skipped` | 0 |
| `chunks_deleted` | 0 |
| `documents_archived` | 1 |

## Part B: Baseline Three-Level Summary (`suite-20261128T122310Z.json`)

| Level | Metric | Value |
| --- | --- | --- |
| Module | Paraphrase mean cosine | 0.8033 |
| Module | Unrelated mean cosine | 0.371 |
| Module | Paraphrase gap | 0.4324 |
| Module | Embed mean / p95 (ms/chunk) | 455.84 / 1563.59 |
| Module | Max determinism diff | 0.0 |
| Component | recall@3 | 0.85 |
| Component | recall@5 | 0.9 |
| Component | MRR | 0.6972 |
| Component | nDCG@5 | 0.7443 |
| End-to-End | Faithfulness (3B judge) | 0.4615 |
| End-to-End | Lexical support | 0.8008 |
| End-to-End | Abstention correctness | 1.0 |
| End-to-End | Citation validity | 1.0 |
| End-to-End | Latency p50 / p95 (ms) | 23450.46 / 49192.91 |

## Part B: Noise Test (`rahbar` vs `rahbar_noise` vs Typos)

| Condition | recall@3 | recall@5 | MRR | nDCG@5 |
| --- | --- | --- | --- | --- |
| clean | 0.8500 | 0.9000 | 0.6972 | 0.7443 |
| irrelevant_docs | 0.8500 | 0.9000 | 0.6972 | 0.7443 |
| typos | 0.6833 | 0.7167 | 0.6122 | 0.6298 |

## Part B: Stochasticity (`--repeat 2` on `rahbar`)

| Metric | Run 1 | Run 2 | Abs Diff |
| --- | --- | --- | --- |
| module.paraphrase_gap | 0.4324 | 0.4324 | 0.0 |
| module.embed_ms_per_chunk | 503.23 | 455.84 | 47.39 |
| module.max_determinism_diff | 0.0 | 0.0 | 0.0 |
| component.recall_at_3 | 0.85 | 0.85 | 0.0 |
| component.recall_at_5 | 0.9 | 0.9 | 0.0 |
| component.mrr | 0.6972 | 0.6972 | 0.0 |
| component.ndcg_at_5 | 0.7443 | 0.7443 | 0.0 |
| e2e.faithfulness | 0.0 | 0.0 | 0.0 |
| e2e.abstention_correctness | 1.0 | 1.0 | 0.0 |
| e2e.citation_validity | 0.975 | 1.0 | 0.025 |
| e2e.latency_p50_ms | 53562.75 | 23450.46 | 30112.29 |
| e2e.latency_p95_ms | 102209.91 | 49192.91 | 53017.0 |

## Part C1 & E3: Consistent Component & Module Comparison (Final 47-Question Golden Set)

| Collection | Golden Qs | Evaluated | R@3 | R@5 | MRR | nDCG@5 |
| --- | --- | --- | --- | --- | --- | --- |
| rahbar (baseline 600/100) | 47 | 31 | 0.8548 | 0.9032 | 0.6909 | 0.7406 |
| cand_800_150 (Cand A 800/150) | 47 | 31 | 0.8548 | 0.9032 | 0.6909 | 0.7406 |
| cand_100_0 (Cand B 100/0) | 47 | 31 | 0.7903 | 0.8871 | 0.65 | 0.7057 |
| ragops_demo (Batch A+B drift) | 47 | 34 | 0.2353 | 0.2353 | 0.1863 | 0.1989 |

## Part C1 & E3: End-to-End Comparison (with Golden Set Version `n_questions`)

| Collection | Golden Qs | Faith | LexSup | Abst | CitVal | p50 (ms) | p95 (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| rahbar (baseline 600/100) | 41 | 0.5417 | 0.7547 | 1.0 | 0.975 | 53562.75 | 102209.91 |
| cand_800_150 (Cand A 800/150) | 41 | 0.55 | 0.9067 | 1.0 | 1.0 | 31288.83 | 80586.18 |
| cand_100_0 (Cand B 100/0, 12 e2e Qs) | 41 | 0.625 | 1.0 | None | 1.0 | 42737.94 | 69330.6 |
| ragops_demo (Batch A+B drift) | 47 | 0.75 | 0.8556 | 0.9231 | 1.0 | 21908.36 | 50811.89 |

## Part E: Query Coverage Before vs After

| Stage | Threshold | Covered | Total | Share | Status |
| --- | --- | --- | --- | --- | --- |
| Before (E2) | 0.62 | 30 | 40 | 75.0% | FAIL |
| After (E4, +6 Qs) | 0.62 | 37 | 40 | 92.5% | PASS |
