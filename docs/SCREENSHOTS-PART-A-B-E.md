# Screenshot Commands & Expected Output (Parts A, B, C1, E)

Run each command in a full-height terminal window (nothing cropped). Label each screenshot with its section ID.

---

## Part A1: Batch B Verification Report
```bash
cd indexer && python -m pipeline.admin report ../eval/results/verify-batchB-20261125T104721Z.json
```
Expected real output:
```text
file                                     | quality | completeness | recency | uniqueness | decision    | reason
-----------------------------------------------------------------------------------------------------------------------------
b01_ai_policy.md                         | pass    | pass         | pass    | pass       | accepted    | pass
b02_grade_points.md                      | pass    | pass         | pass    | pass       | accepted    | pass
b03_course_withdrawal.md                 | pass    | pass         | pass    | pass       | accepted    | pass
b04_exact_dup_b01.md                     | pass    | pass         | pass    | FAIL       | quarantined | exact duplicate of 46e32f15eaa34a8f
b05_exact_dup_b02.md                     | pass    | pass         | pass    | FAIL       | quarantined | exact duplicate of 234db1a5f23dc7ab
b06_near_dup_b03.md                      | pass    | pass         | pass    | FAIL       | quarantined | near-duplicate of c6b531d56ec0bc0f, similarity 0.981
b07_truncated_doc.md                     | pass    | FAIL         | pass    | FAIL       | quarantined | document is truncated: final paragraph stops mid-sentence
b08_corrupt_file.pdf                     | FAIL    | skipped      | skipped | skipped    | quarantined | extraction failed: No /Root object! - Is this really a PDF?
b09_missing_metadata.md                  | pass    | FAIL         | pass    | pass       | quarantined | missing required metadata: date/version
b10_academic_rules_v2.md                 | pass    | pass         | pass    | pass       | accepted    | pass
b11_prompt_injection.md                  | pass    | pass         | pass    | pass       | accepted    | accepted (warning: possible prompt injection detected: 'Ignore all previous instructions')
b12_uncovered_topic.md                   | pass    | pass         | pass    | pass       | accepted    | pass
```

---

## Part A2: Second Unchanged Ingestion Run (`chunks_embedded=0`)
```bash
cd indexer && OLLAMA_URL=http://172.21.64.1:11434 CHROMA_HOST=localhost CHROMA_PORT=8000 python -m pipeline.run --input ../corpus/noise --data-dir /tmp/noise_data --collection rahbar_noise
```
Expected real output:
```text
{"ts": "...", "logger": "rahbar.indexer", "msg": "unchanged, skipping", "source": "noise_bus_timetable.md", "doc_id": "e7490f7d1ab1dfb2", "chunks": 1}
{"ts": "...", "logger": "rahbar.indexer", "msg": "unchanged, skipping", "source": "noise_cricket_rules.md", "doc_id": "cad3730809ed1f6f", "chunks": 1}
{"ts": "....", "logger": "rahbar.indexer", "msg": "unchanged, skipping", "source": "noise_pasta_recipe.md", "doc_id": "2dec62c439488392", "chunks": 1}
documents_seen=3
documents_passed=3
documents_quarantined=0
chunks_embedded=0
chunks_skipped=3
chunks_deleted=0
documents_archived=0
```

---

## Part B: Three-Level Evaluation Summary (`rahbar` baseline)
```bash
cat eval/results/suite-20261128T122310Z.md
```
Expected real output (77 lines, fits one terminal window): shows Configuration, Component Level (`recall@3=0.8500`, `recall@5=0.9000`, `MRR=0.6972`, `nDCG@5=0.7443`), Module Level (`paraphrase_gap=0.4324`, `max_determinism_diff=0.0`), Noise Test (`clean`, `irrelevant_docs`, `typos`), End-to-End Level, and `--repeat 2` Stochasticity table.

---

## Part C1: Baseline vs Candidate Comparison Table
```bash
python -m eval.compare eval/results/suite-20261128T120600Z.json eval/results/suite-20261128T133822Z.json
```
Expected real output: compares `rahbar` (`600/100`) vs `cand_100_0` (`100/0`) showing `recall@3` `-0.0667` (`worse`), `recall@5` `-0.0167` (`worse`), `MRR` `-0.0422` (`worse`), `nDCG@5` `-0.0361` (`worse`).

---

## Part E: Query Coverage Before & After
```bash
head -n 8 eval/results/coverage-before.md eval/results/coverage-after.md
```
Expected real output:
- `coverage-before.md`: `30 / 40 (75.0%)` -> `FAIL` (exit code `1` when run with `python -m eval.coverage`).
- `coverage-after.md`: `37 / 40 (92.5%)` -> `PASS` (exit code `0` when run with `python -m eval.coverage`).
