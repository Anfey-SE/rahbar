# Comparison: `rahbar` (baseline, n_questions=47) vs `cand_800_150` (candidate, n_questions=47)

| Metric | Baseline | Candidate | Abs Diff | Rel Diff | Verdict |
| --- | --- | --- | --- | --- | --- |
| module.paraphrase_gap | 0.4324 | 0.4324 | +0.0000 | +0.00% | same |
| module.embed_ms_per_chunk | 509.26 | 178.72 | -330.5400 | -64.91% | better |
| module.max_determinism_diff | 0.0 | 0.0 | +0.0000 | n/a | same |
| component.recall_at_3 | 0.8548 | 0.8548 | +0.0000 | +0.00% | same |
| component.recall_at_5 | 0.9032 | 0.9032 | +0.0000 | +0.00% | same |
| component.mrr | 0.6909 | 0.6909 | +0.0000 | +0.00% | same |
| component.ndcg_at_5 | 0.7406 | 0.7406 | +0.0000 | +0.00% | same |
