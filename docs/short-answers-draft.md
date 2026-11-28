# Short Answers Draft (Part G, Questions a–d)

*(Drafted from real result files and `corpus/batch_b/PLANTED.md`. Sentences marked `[GUESS]` are hypotheses for Ashley to verify and rewrite in her own words.)*

## (a) Which verification check caught the most problems in Batch B, and which problem was not caught? What would catch it?
- **Most problems caught:** `uniqueness` caught **4** documents (`b04_exact_dup_b01.md` and `b05_exact_dup_b02.md` via SHA-256 exact hash; `b06_near_dup_b03.md` via cosine similarity `0.981 >= 0.95`; and `b07_truncated_doc.md` due to high overlap with `b01`), while `completeness` caught **2** (`b07_truncated_doc.md` mid-sentence truncation, `b09_missing_metadata.md` missing `doc_version`), and `quality` caught **1** (`b08_corrupt_file.pdf` corrupt PDF).
- **Problems not caught (accepted into the index):**
  1. `b11_prompt_injection.md` was **accepted** with only a warning (`possible prompt injection detected: 'Ignore all previous instructions'`), not quarantined, because injection quarantine was left to the API guardrail / warning-only policy. Hard-failing or stripping lines matching prompt-injection patterns in `verify.py` (or quarantining on match) would block it at ingestion time.
  2. `b10_academic_rules_v2.md` (1 chunk, `doc_version: 2026-12`) shared the title `Academic Rules Handbook` with the 131-chunk `academic-rules-handbook-jun-2026.pdf`, causing `b10` to pass recency and **archive all 131 chunks** of the real handbook (`recall@5` collapsed from `0.9000` to `0.2353`). `[GUESS]` A chunk-count / coverage ratio guard in `recency` (refusing to auto-archive a document >5x larger than its replacement without an explicit `replaces` flag) would catch partial-amendment title collisions.

## (b) An example where a module-level metric looked fine but a component or end-to-end metric did not, or why none was seen
- At the **module level**, `nomic-embed-text` scored cleanly (`paraphrase_gap = 0.4324`, `max_determinism_diff = 0.0`).
- Yet in **end-to-end / noise / drift**, two sharp disconnects appeared:
  1. **Typo noise:** Under 5% seeded character typos, `component.recall@5` dropped from `0.9000` to `0.7167` (`-18.3` points) even though the embedding model had strong paraphrase separation on clean text.
  2. **E2E faithfulness judge (`0.5417` / `0.4615`):** Even with `recall@5 = 0.9000`, `citation_validity = 0.9750–1.0000`, and `lexical_support = 0.7547–0.8008`, the original zero-shot `llama3.2:3b` judge returned `0.0000` (`NOT_SUPPORTED` for every answered question). After improving the judge prompt (context-first, 2 few-shot examples, claim-only text, no truncation), faithfulness rose to `0.5417` (Run 1) and `0.4615` (Run 2), still well below `lexical_support`. `[GUESS]` A 3B model struggles with strict NLI entailment on paraphrased or multi-clause academic rules.

## (c) Did we archive or delete old versions, and what breaks if we delete?
- We **archived** old versions (`status="archived"`, `superseded=True`, moving source copies to `/data/archive/`) rather than deleting them.
- **What breaks if we delete instead of archive:**
  1. **Rollback (`restore`) becomes impossible** without re-ingesting the original file from external storage.
  2. **Version-sensitive golden questions break:** Questions explicitly asking about older rules (e.g., `"what did the 2023 rules say..."`, matched by `_OLDER_PATTERN` in `ChromaComponentRetriever` and `ChromaRetriever`) rely on archived chunks remaining in Chroma so they can be retrieved when the user explicitly requests an earlier edition.

## (d) Which metric in the suite do we trust least, and why?
- We trust **`e2e.faithfulness` (automated 3B LLM judge)** least.
- On the baseline `rahbar` run, the initial zero-shot `llama3.2:3b` judge returned `NOT_SUPPORTED` on **24/24** answered questions (`0.0000`). Even after re-judging with a context-first, 2-shot prompt (`eval/results/suite-20261128T120600Z.json`), `faithfulness` was `0.5417` in Run 1 and `0.4615` in Run 2 (`0.0802` gap between identical-seed runs), while transparent `lexical_support` scored `0.7547`–`0.8008`. `[GUESS]` A small 3B quantized model lacks the calibration to act as a reliable NLI judge, which is why human verification via `eval/judge_check_template.md` -> `eval/judge_check_done.md` (`judge-agreement`) is essential.
