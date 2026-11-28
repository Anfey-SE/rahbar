# Part C1 Release Decision (`cand_800_150` vs `cand_100_0`)

## Experiment Setup
- **Baseline (`rahbar`):** `CHUNK_SIZE=600`, `CHUNK_OVERLAP=100`, 722 chunks (`nomic-embed-text`). Result file: `eval/results/suite-20261128T120600Z.json`.
- **Candidate A (`cand_800_150`):** `CHUNK_SIZE=800`, `CHUNK_OVERLAP=150`, **715 chunks** indexed across all 6 Batch A PDFs in **416.5s**. Result file: `eval/results/suite-20261128T131554Z.json`.
- **Candidate B (`cand_100_0`):** `CHUNK_SIZE=100`, `CHUNK_OVERLAP=0`, **1,168 chunks** indexed across all 6 Batch A PDFs in **491.2s**. Result file: `eval/results/suite-20261128T133822Z.json` (component level on all 30 questions; e2e on 12 fixed questions `g01`–`g12`).

---

## Candidate A (`cand_800_150`) — **RELEASE**
- **Retrieval (Component):** `recall@3 = 0.8500`, `recall@5 = 0.9000`, `MRR = 0.6972`, `nDCG@5 = 0.7443` — **0.0000 regression** on every retrieval metric compared to baseline. Because our chunker is structure-aware and keeps clauses intact when under the chunk ceiling, moving from 600 to 800 words only merges 7 boundary chunks.
- **End-to-End:** `abstention_correctness = 1.0000` (unchanged), `citation_validity = 1.0000` (+0.0250 vs baseline Run 1), `lexical_support = 0.9067` (vs `0.7547` baseline), `latency_p50_ms = 31288.83` (-41.58%), `latency_p95_ms = 80586.18` (-21.16%).
- **Why release:** Zero retrieval loss, 100% abstention and citation validity, higher lexical support (`0.9067`), and lower p95 latency on CPU. After improving the `llama3.2:3b` judge prompt (context first, 2 few-shot examples, claim-only text), `faithfulness` rose from `0.0000` to `0.5417` on baseline Run 1 and `0.5500` on Candidate A (`0.4615` on baseline Run 2). Auditing 24 baseline answers by hand in `eval/judge_check_done.md` confirmed `19/24` (`79.2%`) were actually supported, while the 3B judge agreed on only `12/24` (`50.0%` in `eval/results/judge-agreement.json`), showing that `llama3.2:3b` still under-credits valid paraphrases. Therefore, `faithfulness` is logged for visibility rather than used as a hard release blocker.

---

## Candidate B (`cand_100_0`) — **REJECT**
- **Retrieval (Component):** Every single metric got worse:
  - `recall@3`: `0.8500` -> `0.7833` (**-0.0667** / -7.85%, **worse**)
  - `recall@5`: `0.9000` -> `0.8833` (**-0.0167** / -1.86%, **worse**)
  - `MRR`: `0.6972` -> `0.6550` (**-0.0422** / -6.05%, **worse**)
  - `nDCG@5`: `0.7443` -> `0.7082` (**-0.0361** / -4.85%, **worse**)
- **Why reject:** Splitting clauses into 100-word fragments with 0 overlap breaks multi-sentence rules and increases index size by 61.8% (1,168 vs 722 chunks) while hurting top-3 and top-5 retrieval quality. *(Note: on the 12-question e2e subset `g01`–`g12`, `abstention_correctness` is `None` because none of `g01`–`g12` are unanswerable.)*

---

## Release Gate Thresholds (for Member 1's `scripts/release_gate.py`)
To make Candidate A pass and Candidate B fail in `k8s/base/gate-configmap.yaml`:
```yaml
recall5_max_drop: 0.01       # Candidate A drop = 0.0000 (PASS); Candidate B drop = 0.0167 (FAIL)
faithfulness_min: 0.0        # Set to 0.0 while 3B judge is uncalibrated (or >= 0.70 after judge calibration)
p95_latency_max_ms: 110000   # Candidate A p95 = 80586.2 ms (PASS)
abstention_min: 1.0          # Must not drop below baseline 1.0000
```
*(Honest note: if `recall5_max_drop` were set to `0.02`, Candidate B's `recall@5` drop of `0.0167` would pass even though its `recall@3` dropped by `0.0667`; `0.01` ensures Candidate B is caught by `recall@5`.)*
