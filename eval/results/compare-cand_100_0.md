# Comparison: `rahbar` (baseline, n_questions=41) vs `cand_100_0` (candidate, n_questions=41)

| Metric | Baseline | Candidate | Abs Diff | Rel Diff | Verdict |
| --- | --- | --- | --- | --- | --- |
| component.recall_at_3 | 0.85 | 0.7833 | -0.0667 | -7.85% | worse |
| component.recall_at_5 | 0.9 | 0.8833 | -0.0167 | -1.86% | worse |
| component.mrr | 0.6972 | 0.655 | -0.0422 | -6.05% | worse |
| component.ndcg_at_5 | 0.7443 | 0.7082 | -0.0361 | -4.85% | worse |
| e2e.faithfulness | 0.5417 | 0.625 | +0.0833 | +15.38% | better |
| e2e.lexical_support | 0.7547 | 1.0 | +0.2453 | +32.50% | better |
| e2e.citation_validity | 0.975 | 1.0 | +0.0250 | +2.56% | better |
| e2e.latency_p50_ms | 53562.75 | 42737.94 | -10824.8100 | -20.21% | better |
| e2e.latency_p95_ms | 102209.91 | 69330.6 | -32879.3100 | -32.17% | better |
