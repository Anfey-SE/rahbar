"""End-to-end evaluation, LLM faithfulness judge, and judge-agreement CLI (Assignment 03, Part B)."""

from __future__ import annotations

import json
import math
import re
import time
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx


def _percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil((p / 100.0) * len(ordered)) - 1))
    return ordered[idx]


_STOPWORDS = {
    "that", "this", "with", "from", "they", "them", "their", "there", "these",
    "those", "have", "has", "had", "will", "would", "could", "should", "must",
    "only", "also", "such", "when", "where", "which", "what", "while", "into",
    "over", "under", "than", "then", "each", "every", "both", "more", "most",
    "some", "none", "been", "being", "were", "does", "did", "done", "make",
    "made", "course", "courses", "student", "students", "university",
}


def extract_claim_text(answer: str) -> str:
    """Strip any JSON wrapper or trailing citation list, leaving only claim text."""
    text = answer.strip()
    if text.startswith("{") and text.endswith("}"):
        try:
            obj = json.loads(text)
            if isinstance(obj, dict) and "answer" in obj:
                text = str(obj["answer"]).strip()
        except Exception:
            pass
    # Strip trailing citation block like '[Sources: ...]' or '(Source: ...)'
    text = re.sub(r"\s*\[(?:Sources?|Citations?):[^\]]*\]\s*$", "", text, flags=re.IGNORECASE)
    return text.strip()


def compute_lexical_support(answer: str, contexts: list[str]) -> float:
    """Share of numbers and rare/content words (>=4 chars) in answer that appear in contexts."""
    claim = extract_claim_text(answer).lower()
    if not claim:
        return 0.0
    ctx_blob = " ".join(contexts).lower()
    ctx_tokens = set(re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", ctx_blob))

    nums = re.findall(r"\d+(?:\.\d+)?", claim)
    words = [
        w for w in re.findall(r"[a-z]{4,}", claim)
        if w not in _STOPWORDS
    ]
    targets = nums + words
    if not targets:
        return 1.0 if claim in ctx_blob else 0.0
    hits = sum(1 for t in targets if t in ctx_tokens or t in ctx_blob)
    return round(hits / len(targets), 4)


def ollama_judge(
    question: str,
    contexts: list[str],
    answer: str,
    ollama_url: str,
    model: str = "llama3.2:3b",
    seed: int = 42,
) -> tuple[str, str]:
    """Ask the local Ollama model if the answer is supported by the context.

    Context is placed first, followed by 2 short few-shot examples, and the
    claim-only answer last. Nothing is truncated. Output is one word.
    """
    ctx_block = "\n\n---\n\n".join(contexts) if contexts else "(no context)"
    claim = extract_claim_text(answer)
    prompt = (
        "Task: Decide if the ANSWER is supported by the CONTEXT above it.\n"
        "Output EXACTLY one word: SUPPORTED or NOT_SUPPORTED.\n\n"
        "Example 1:\n"
        "CONTEXT: 5.4 Minimum CGPA required to avoid academic warning is 2.00.\n"
        "QUESTION: What CGPA avoids academic warning?\n"
        "ANSWER: 2.00\n"
        "VERDICT: SUPPORTED\n\n"
        "Example 2:\n"
        "CONTEXT: 1.21 Students must attend 100% of lectures; 20% may be condoned.\n"
        "QUESTION: What is the library opening time?\n"
        "ANSWER: The library opens at 8:00 AM.\n"
        "VERDICT: NOT_SUPPORTED\n\n"
        "Now judge this case:\n"
        f"CONTEXT:\n{ctx_block}\n\n"
        f"QUESTION:\n{question}\n\n"
        f"ANSWER:\n{claim}\n\n"
        "VERDICT:"
    )
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0, "seed": seed, "num_predict": 12},
    }).encode("utf-8")
    url = f"{ollama_url.rstrip('/')}/api/generate"
    req = urllib.request.Request(
        url, data=payload, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        raw = json.loads(resp.read().decode("utf-8")).get("response", "").strip()

    first_tok = (raw.split() or [""])[0].upper().strip(".:,")
    if first_tok == "SUPPORTED":
        return "SUPPORTED", raw
    if "NOT_SUPPORTED" in raw.upper() or "NOT SUPPORTED" in raw.upper():
        return "NOT_SUPPORTED", raw
    if "SUPPORTED" in raw.upper():
        return "SUPPORTED", raw
    return "NOT_SUPPORTED", raw


def _is_citation_valid(cit: dict[str, Any], retrieved: list[dict[str, Any]]) -> bool:
    c_src = str(cit.get("source", "")).strip()
    c_page = cit.get("page")
    for r in retrieved:
        if c_src and c_src == str(r.get("source", "")).strip():
            r_page = r.get("page")
            if c_page is None or r_page is None or str(c_page) == str(r_page):
                return True
    return False


def run_e2e_level(
    questions: list[dict[str, Any]],
    api_url: str,
    fetch_chunks_fn: Callable[[list[str]], list[str]],
    judge_fn: Callable[[str, list[str], str], tuple[str, str]],
    http_client: httpx.Client | None = None,
    max_questions: int | None = None,
) -> dict[str, Any]:
    """Run end-to-end API evaluation across selected golden questions."""
    base = api_url.rstrip("/")
    own_client = http_client is None
    client = http_client or httpx.Client(timeout=180.0)

    target_qs = questions[:max_questions] if max_questions is not None else questions
    details: list[dict[str, Any]] = []
    answered_latencies: list[float] = []
    all_latencies: list[float] = []
    supported_count = 0
    answered_count = 0
    lex_scores: list[float] = []
    unanswerable_total = 0
    unanswerable_abstained = 0
    valid_citations = 0
    total_citations = 0

    try:
        for q in target_qs:
            t0 = time.perf_counter()
            resp = client.post(
                f"{base}/api/ask",
                json={"question": q["question"]},
                headers={"X-Eval-Run": "1"},
            )
            latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            resp.raise_for_status()
            data = resp.json()

            answered = bool(data.get("answered_from_context"))
            abstained = not answered
            retrieved = data.get("retrieved") or []
            citations = data.get("citations") or []
            answer_text = str(data.get("answer", ""))
            all_latencies.append(latency_ms)

            must_abstain = bool(q.get("must_abstain"))
            if must_abstain:
                unanswerable_total += 1
                if abstained:
                    unanswerable_abstained += 1

            verdict: str | None = None
            judge_raw: str | None = None
            lex_support: float | None = None
            contexts: list[str] = []
            cit_valid_q: int = 0

            if answered:
                answered_count += 1
                answered_latencies.append(latency_ms)
                chunk_ids = [str(r.get("chunk_id", "")) for r in retrieved if r.get("chunk_id")]
                contexts = fetch_chunks_fn(chunk_ids)
                verdict, judge_raw = judge_fn(q["question"], contexts, answer_text)
                lex_support = compute_lexical_support(answer_text, contexts)
                lex_scores.append(lex_support)
                if verdict == "SUPPORTED":
                    supported_count += 1

                for c in citations:
                    total_citations += 1
                    if _is_citation_valid(c, retrieved):
                        valid_citations += 1
                        cit_valid_q += 1

            details.append({
                "id": q["id"],
                "type": q.get("type", ""),
                "must_abstain": must_abstain,
                "question": q["question"],
                "request_id": data.get("request_id"),
                "answered_from_context": answered,
                "abstained": abstained,
                "answer": answer_text,
                "citations": citations,
                "citations_valid": cit_valid_q,
                "citations_total": len(citations),
                "retrieved": retrieved,
                "contexts": contexts,
                "judge_verdict": verdict,
                "judge_raw": judge_raw,
                "lexical_support": lex_support,
                "latency_ms": latency_ms,
            })
    finally:
        if own_client:
            client.close()

    lat_base = answered_latencies if answered_latencies else all_latencies
    faithfulness = (supported_count / answered_count) if answered_count > 0 else 0.0
    mean_lex = (sum(lex_scores) / len(lex_scores)) if lex_scores else 0.0
    abstention_corr = (
        (unanswerable_abstained / unanswerable_total) if unanswerable_total > 0 else None
    )
    cit_validity = (valid_citations / total_citations) if total_citations > 0 else 1.0

    return {
        "metrics": {
            "faithfulness": round(faithfulness, 4),
            "lexical_support": round(mean_lex, 4),
            "abstention_correctness": (
                round(abstention_corr, 4) if abstention_corr is not None else None
            ),
            "citation_validity": round(cit_validity, 4),
            "latency_p50_ms": round(_percentile(lat_base, 50.0), 2),
            "latency_p95_ms": round(_percentile(lat_base, 95.0), 2),
            "n_evaluated": len(target_qs),
            "n_answered": answered_count,
            "n_unanswerable": unanswerable_total,
        },
        "details": details,
    }


def write_judge_template(details: list[dict[str, Any]], out_path: Path) -> int:
    """Write eval/judge_check_template.md for every answered question."""
    answered_rows = [d for d in details if d.get("answered_from_context")]
    lines = [
        "# Faithfulness Judge Human Check Template",
        "",
        "Instructions: Save a copy as `eval/judge_check_done.md` and fill each `HUMAN: Y or N` line with `HUMAN: Y` (supported) or `HUMAN: N` (not supported).",
        "",
    ]
    for row in answered_rows:
        lines.append(f"## ID: {row['id']}")
        lines.append(f"QUESTION: {row['question']}")
        lines.append(f"JUDGE: {row.get('judge_verdict')}")
        lines.append("CONTEXT:")
        for idx, ctx in enumerate(row.get("contexts") or [], start=1):
            snippet = " ".join(ctx.split())[:500]
            lines.append(f"  [{idx}] {snippet}")
        lines.append(f"ANSWER: {row['answer']}")
        lines.append("HUMAN: Y or N")
        lines.append("")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return len(answered_rows)


def compute_judge_agreement(
    done_path: Path,
    out_json: Path,
    results_path: Path | None = None,
) -> dict[str, Any]:
    """Compute agreement and confusion matrix between judge verdicts and human Y/N labels.

    If results_path is provided, judge verdicts are looked up by question id in
    verdicts_by_id (or details.e2e), so rejudged verdicts can be compared against
    an already-labeled eval/judge_check_done.md.
    """
    verdicts_by_id: dict[str, str] = {}
    if results_path is not None and results_path.is_file():
        rdata = json.loads(results_path.read_text(encoding="utf-8"))
        verdicts_by_id = dict(rdata.get("verdicts_by_id") or {})
        if not verdicts_by_id:
            for row in (rdata.get("details") or {}).get("e2e") or []:
                if row.get("judge_verdict"):
                    verdicts_by_id[str(row["id"])] = str(row["judge_verdict"])

    text = done_path.read_text(encoding="utf-8")
    blocks = re.split(r"^##\s+ID:\s*", text, flags=re.MULTILINE)[1:]

    both_yes = 0
    judge_yes_human_no = 0
    judge_no_human_yes = 0
    both_no = 0
    rows: list[dict[str, str]] = []

    for blk in blocks:
        lines = blk.splitlines()
        qid = lines[0].strip()
        judge_v = verdicts_by_id.get(qid, "")
        human_v = ""
        for ln in lines[1:]:
            if not judge_v and ln.startswith("JUDGE:"):
                judge_v = ln.split(":", 1)[1].strip().upper()
            elif ln.startswith("HUMAN:"):
                human_v = ln.split(":", 1)[1].strip().upper()

        if human_v not in ("Y", "N"):
            continue
        j_yes = judge_v == "SUPPORTED"
        h_yes = human_v == "Y"
        if j_yes and h_yes:
            both_yes += 1
        elif j_yes and not h_yes:
            judge_yes_human_no += 1
        elif not j_yes and h_yes:
            judge_no_human_yes += 1
        else:
            both_no += 1
        rows.append({"id": qid, "judge": judge_v, "human": human_v})

    total = len(rows)
    agreed = both_yes + both_no
    agreement = round(agreed / total, 4) if total > 0 else 0.0

    report = {
        "n_labeled": total,
        "agreed": agreed,
        "agreement_rate": agreement,
        "confusion_matrix": {
            "judge_supported_human_yes": both_yes,
            "judge_supported_human_no": judge_yes_human_no,
            "judge_not_supported_human_yes": judge_no_human_yes,
            "judge_not_supported_human_no": both_no,
        },
        "rows": rows,
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def rejudge_results(
    results_path: Path,
    judge_fn: Callable[[str, list[str], str], tuple[str, str]] | None = None,
    ollama_url: str = "http://172.21.64.1:11434",
    seed: int = 42,
) -> dict[str, Any]:
    """Re-run only the judge + lexical_support on stored answers/contexts in results_path."""
    data = json.loads(results_path.read_text(encoding="utf-8"))
    e2e_rows = (data.get("details") or {}).get("e2e") or []
    model = str((data.get("config") or {}).get("llm_model") or "llama3.2:3b")
    active_judge = judge_fn or (
        lambda q_txt, ctxs, ans: ollama_judge(
            q_txt, ctxs, ans, ollama_url=ollama_url, model=model, seed=seed
        )
    )

    verdicts_by_id: dict[str, str] = {}
    supported_count = 0
    answered_count = 0
    lex_scores: list[float] = []

    for row in e2e_rows:
        if not row.get("answered_from_context"):
            continue
        answered_count += 1
        ctxs = row.get("contexts") or []
        ans = str(row.get("answer", ""))
        verdict, raw = active_judge(str(row.get("question", "")), ctxs, ans)
        lex = compute_lexical_support(ans, ctxs)
        row["judge_verdict"] = verdict
        row["judge_raw"] = raw
        row["lexical_support"] = lex
        verdicts_by_id[str(row["id"])] = verdict
        lex_scores.append(lex)
        if verdict == "SUPPORTED":
            supported_count += 1

    faithfulness = round(supported_count / answered_count, 4) if answered_count > 0 else 0.0
    mean_lex = round(sum(lex_scores) / len(lex_scores), 4) if lex_scores else 0.0

    data["verdicts_by_id"] = verdicts_by_id
    data.setdefault("levels", {}).setdefault("e2e", {})["faithfulness"] = faithfulness
    data["levels"]["e2e"]["lexical_support"] = mean_lex
    results_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data
