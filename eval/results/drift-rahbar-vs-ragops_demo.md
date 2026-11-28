# Comparison: `rahbar` (baseline, n_questions=47) vs `ragops_demo` (candidate, n_questions=47)

| Metric | Baseline | Candidate | Abs Diff | Rel Diff | Verdict |
| --- | --- | --- | --- | --- | --- |
| module.paraphrase_gap | 0.4324 | 0.4324 | +0.0000 | +0.00% | same |
| module.embed_ms_per_chunk | 509.26 | 187.67 | -321.5900 | -63.15% | better |
| module.max_determinism_diff | 0.0 | 0.0 | +0.0000 | n/a | same |
| component.recall_at_3 | 0.8548 | 0.2353 | -0.6195 | -72.47% | worse |
| component.recall_at_5 | 0.9032 | 0.2353 | -0.6679 | -73.95% | worse |
| component.mrr | 0.6909 | 0.1863 | -0.5046 | -73.04% | worse |
| component.ndcg_at_5 | 0.7406 | 0.1989 | -0.5417 | -73.14% | worse |
