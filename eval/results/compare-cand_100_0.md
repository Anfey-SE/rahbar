# Comparison: `rahbar` (baseline, n_questions=47) vs `cand_100_0` (candidate, n_questions=47)

| Metric | Baseline | Candidate | Abs Diff | Rel Diff | Verdict |
| --- | --- | --- | --- | --- | --- |
| module.paraphrase_gap | 0.4324 | 0.4324 | +0.0000 | +0.00% | same |
| module.embed_ms_per_chunk | 509.26 | 147.84 | -361.4200 | -70.97% | better |
| module.max_determinism_diff | 0.0 | 0.0 | +0.0000 | n/a | same |
| component.recall_at_3 | 0.8548 | 0.7903 | -0.0645 | -7.55% | worse |
| component.recall_at_5 | 0.9032 | 0.8871 | -0.0161 | -1.78% | worse |
| component.mrr | 0.6909 | 0.65 | -0.0409 | -5.92% | worse |
| component.ndcg_at_5 | 0.7406 | 0.7057 | -0.0349 | -4.71% | worse |
