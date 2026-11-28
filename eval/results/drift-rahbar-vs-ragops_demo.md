# Comparison: `rahbar` (baseline, n_questions=41) vs `ragops_demo` (candidate, n_questions=47)

| Metric | Baseline | Candidate | Abs Diff | Rel Diff | Verdict |
| --- | --- | --- | --- | --- | --- |
| component.recall_at_3 | 0.85 | 0.2353 | -0.6147 | -72.32% | worse |
| component.recall_at_5 | 0.9 | 0.2353 | -0.6647 | -73.86% | worse |
| component.mrr | 0.6972 | 0.1863 | -0.5109 | -73.28% | worse |
| component.ndcg_at_5 | 0.7443 | 0.1989 | -0.5454 | -73.28% | worse |
| e2e.faithfulness | 0.5417 | 0.75 | +0.2083 | +38.45% | better |
| e2e.lexical_support | 0.7547 | 0.8556 | +0.1009 | +13.37% | better |
| e2e.abstention_correctness | 1.0 | 0.9231 | -0.0769 | -7.69% | worse |
| e2e.citation_validity | 0.975 | 1.0 | +0.0250 | +2.56% | better |
| e2e.latency_p50_ms | 53562.75 | 21908.36 | -31654.3900 | -59.10% | better |
| e2e.latency_p95_ms | 102209.91 | 50811.89 | -51398.0200 | -50.29% | better |
