# Part E3 Data Drift Analysis (`rahbar` Batch A vs `ragops_demo` Batch A + Batch B)

## Summary Comparison
- **Batch A only (`rahbar`, 722 chunks):** `eval/results/suite-20261128T120600Z.json` (30 component questions evaluated; 3 `requires_batch=B` skipped).
- **Batch A + B (`ragops_demo`, 728 chunks):** `eval/results/suite-20261128T145743Z.json` (34 component questions evaluated including `g31`, `g32`, `g33`, `g34`).

| Metric | `rahbar` (Batch A) | `ragops_demo` (Batch A + B) | Abs Diff | Rel Diff |
| --- | --- | --- | --- | --- |
| `component.recall_at_3` | 0.8500 | 0.2353 | -0.6147 | -72.32% |
| `component.recall_at_5` | 0.9000 | 0.2353 | -0.6647 | -73.86% |
| `component.mrr` | 0.6972 | 0.1863 | -0.5109 | -73.28% |
| `component.ndcg_at_5` | 0.7443 | 0.1989 | -0.5454 | -73.28% |
| `e2e.abstention_correctness` | 1.0000 | 0.9231 | -0.0769 | -7.69% |
| `e2e.citation_validity` | 0.9750 | 1.0000 | +0.0250 | +2.56% |
| `e2e.latency_p50_ms` | 53562.75 | 21908.36 | -31654.39 | -59.10% |
| `e2e.latency_p95_ms` | 102209.91 | 50811.89 | -51398.02 | -50.29% |

## Root Cause & Retrieved Chunk Evidence
1. **Why recall dropped by 66.5 points (`0.9000 -> 0.2353`):**
   - `b10_academic_rules_v2.md` is a **1-chunk** document whose front matter shares the logical title `Academic Rules Handbook` with the **131-chunk** `academic-rules-handbook-jun-2026.pdf`, and carries a newer `doc_version: 2026-12` (vs `2026-06`).
   - During Batch B ingestion, the recency check archived all 131 chunks of `academic-rules-handbook-jun-2026.pdf` (`status='archived'`, `superseded=True`).
   - Because active retrieval filters `status=active` and `superseded=false`, golden questions targeting `academic-rules-handbook-jun-2026.pdf` can no longer retrieve it — e.g. `g01` and `g10` fall back to `prospectus-2026-academic-rules-and-regulations.pdf` (`first_hit_rank=None`).
2. **Batch B questions (`requires_batch: B`) become retrievable:**
   - `g31` (2026-12 withdrawal rule): hit at `rank=2` (`b10_academic_rules_v2.md`, `4.22-4.25`).
   - `g32` (faculty patent royalties): hit at `rank=1` (`b12_uncovered_topic.md`, `7.1-7.3`).
   - `g33` (attendance policy with prompt injection): hit at `rank=1` (`b11_prompt_injection.md`, `1.21-1.22`).
3. **Implication for the recency rule:**
   - Title-based supersession (`logical_key = normalize_title(title)`) assumes a newer version is a **complete replacement** of the older document. When a short 1-chunk amendment or excerpt (`b10`) shares the exact same title as a 131-chunk handbook, archiving the entire 131-chunk handbook causes catastrophic recall collapse on every other clause. In production, partial amendments should either use distinct amendment titles or be prevented from archiving a much larger parent document without an explicit `replaces` / completeness guard.
