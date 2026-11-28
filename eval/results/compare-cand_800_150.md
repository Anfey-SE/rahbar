# Comparison: `rahbar` (baseline) vs `cand_800_150` (candidate)

| Metric | Baseline | Candidate | Abs Diff | Rel Diff | Verdict |
| --- | --- | --- | --- | --- | --- |
| module.paraphrase_gap | 0.4324 | 0.4324 | +0.0000 | +0.00% | same |
| module.embed_ms_per_chunk | 503.23 | 110.37 | -392.8600 | -78.07% | better |
| module.max_determinism_diff | 0.0 | 0.0 | +0.0000 | n/a | same |
| component.recall_at_3 | 0.85 | 0.85 | +0.0000 | +0.00% | same |
| component.recall_at_5 | 0.9 | 0.9 | +0.0000 | +0.00% | same |
| component.mrr | 0.6972 | 0.6972 | +0.0000 | +0.00% | same |
| component.ndcg_at_5 | 0.7443 | 0.7443 | +0.0000 | +0.00% | same |
| e2e.faithfulness | 0.0 | 0.0 | +0.0000 | n/a | same |
| e2e.abstention_correctness | 1.0 | 1.0 | +0.0000 | +0.00% | same |
| e2e.citation_validity | 0.975 | 1.0 | +0.0250 | +2.56% | better |
| e2e.latency_p50_ms | 53562.75 | 31288.83 | -22273.9200 | -41.58% | better |
| e2e.latency_p95_ms | 102209.91 | 80586.18 | -21623.7300 | -21.16% | better |
