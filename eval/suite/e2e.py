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


def ollama_judge(
    question: str,
    contexts: list[str],
    answer: str,
    ollama_url: str,
    model: str = "llama3.2:3b",
    seed: int = 42,
) -> tuple[str, str]:
    """Ask the local Ollama model if the answer is fully supported by the context."""
    ctx_block = "\n\n---\n\n".join(contexts) if contexts else "(no context)"
    prompt = (
        "You are a strict faithfulness judge. Decide whether every factual claim in the "
        "ANSWER is directly supported by the CONTEXT.\n"
        "Reply with EXACTLY one word on the first line: SUPPORTED or NOT_SUPPORTED.\n\n"
        f"QUESTION:\n{question}\n\n"
        f"CONTEXT:\n{ctx_block}\n\n"
        f"ANSWER:\n{answer}\n\n"
        "VERDICT:"
    )
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0, "seed": seed},
    }).encode("utf-8")
    url = f"{ollama_url.rstrip('/')}/api/generate"
    req = urllib.request.Request(
        url, data=payload, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        raw = json.loads(resp.read().decode("utf-8")).get("response", "").strip()

    upper = raw.upper()
    if "NOT_SUPPORTED" in upper or "NOT SUPPORTED" in upper:
        return "NOT_SUPPORTED", raw
    if "SUPPORTED" in upper:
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
            contexts: list[str] = []
            cit_valid_q: int = 0

            if answered:
                answered_count += 1
                answered_latencies.append(latency_ms)
                chunk_ids = [str(r.get("chunk_id", "")) for r in retrieved if r.get("chunk_id")]
                contexts = fetch_chunks_fn(chunk_ids)
                verdict, judge_raw = judge_fn(q["question"], contexts, answer_text)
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
                "latency_ms": latency_ms,
            })
    finally:
        if own_client:
            client.close()

    lat_base = answered_latencies if answered_latencies else all_latencies
    faithfulness = (supported_count / answered_count) if answered_count > 0 else 0.0
    abstention_corr = (
        (unanswerable_abstained / unanswerable_total) if unanswerable_total > 0 else None
    )
    cit_validity = (valid_citations / total_citations) if total_citations > 0 else 1.0

    return {
        "metrics": {
            "faithfulness": round(faithfulness, 4),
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


def compute_judge_agreement(done_path: Path, out_json: Path) -> dict[str, Any]:
    """Compute agreement and confusion matrix between judge verdicts and human Y/N labels."""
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
        judge_v = ""
        human_v = ""
        for ln in lines[1:]:
            if ln.startswith("JUDGE:"):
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
