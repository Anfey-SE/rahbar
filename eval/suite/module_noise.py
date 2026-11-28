"""Module-level embedding checks and noise tests (Assignment 03, Part B)."""

from __future__ import annotations

import json
import math
import random
import string
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .metrics import aggregate_component_metrics, score_question


def cosine_similarity(v1: list[float], v2: list[float]) -> float:
    """Compute cosine similarity between two equal-length vectors."""
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    dot = sum(a * b for a, b in zip(v1, v2))
    n1 = math.sqrt(sum(a * a for a in v1))
    n2 = math.sqrt(sum(b * b for b in v2))
    if n1 == 0.0 or n2 == 0.0:
        return 0.0
    return dot / (n1 * n2)


def _percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil((p / 100.0) * len(ordered)) - 1))
    return ordered[idx]


def apply_typos(text: str, rate: float = 0.05, rng: random.Random | None = None) -> str:
    """Apply seeded character-level typos (swap, delete, or insert) at ~rate."""
    if not text or rate <= 0.0:
        return text
    r = rng or random.Random(42)
    chars = list(text)
    n_edits = max(1, round(len(chars) * rate))
    alpha_indices = [i for i, ch in enumerate(chars) if ch.isalpha()]
    if not alpha_indices:
        return text

    for _ in range(n_edits):
        if len(chars) < 2:
            break
        pos = r.choice([i for i, ch in enumerate(chars) if ch.isalpha()] or [0])
        op = r.choice(("swap", "delete", "insert"))
        if op == "swap" and pos + 1 < len(chars):
            chars[pos], chars[pos + 1] = chars[pos + 1], chars[pos]
        elif op == "delete" and len(chars) > 2:
            chars.pop(pos)
        else:
            chars.insert(pos, r.choice(string.ascii_lowercase))
    return "".join(chars)


def run_module_level(
    pairs_path: Path,
    sample_chunks: list[str],
    embed_fn: Callable[[str], list[float]],
) -> dict[str, Any]:
    """Run module-level embedding evaluation:
    1. Paraphrase vs unrelated cosine similarity and gap.
    2. Embedding latency per chunk (mean & p95 ms over >= 50 real chunks).
    3. Determinism (max absolute element difference across 20 texts embedded twice).
    """
    pairs = [
        json.loads(line)
        for line in pairs_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    para_sims: list[float] = []
    unrel_sims: list[float] = []
    cache: dict[str, list[float]] = {}

    def _get_vec(txt: str) -> list[float]:
        if txt not in cache:
            cache[txt] = embed_fn(txt)
        return cache[txt]

    for item in pairs:
        va = _get_vec(item["a"])
        vb = _get_vec(item["b"])
        sim = cosine_similarity(va, vb)
        if item.get("kind") == "paraphrase":
            para_sims.append(sim)
        else:
            unrel_sims.append(sim)

    para_mean = sum(para_sims) / len(para_sims) if para_sims else 0.0
    unrel_mean = sum(unrel_sims) / len(unrel_sims) if unrel_sims else 0.0
    gap = para_mean - unrel_mean

    # Timing over >= 50 real chunks one by one
    latencies_ms: list[float] = []
    timed_texts = sample_chunks[:50]
    for txt in timed_texts:
        t0 = time.perf_counter()
        embed_fn(txt)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)

    mean_ms = sum(latencies_ms) / len(latencies_ms) if latencies_ms else 0.0
    p95_ms = _percentile(latencies_ms, 95.0)

    # Determinism over 20 texts embedded twice
    det_texts = sample_chunks[:20]
    max_diff = 0.0
    for txt in det_texts:
        v1 = embed_fn(txt)
        v2 = embed_fn(txt)
        for a, b in zip(v1, v2):
            diff = abs(a - b)
            if diff > max_diff:
                max_diff = diff

    return {
        "paraphrase_mean_cosine": round(para_mean, 4),
        "unrelated_mean_cosine": round(unrel_mean, 4),
        "paraphrase_gap": round(gap, 4),
        "n_paraphrase_pairs": len(para_sims),
        "n_unrelated_pairs": len(unrel_sims),
        "embed_ms_per_chunk": round(mean_ms, 2),
        "embed_p95_ms_per_chunk": round(p95_ms, 2),
        "n_chunks_timed": len(timed_texts),
        "max_determinism_diff": round(max_diff, 8),
        "n_determinism_texts": len(det_texts),
    }


def run_noise_condition(
    questions: list[dict[str, Any]],
    retrieve_fn: Callable[[str], list[dict[str, Any]]],
    transform_query: Callable[[str], str] | None = None,
) -> dict[str, Any]:
    """Evaluate component-level retrieval under a noise condition."""
    rows: list[dict[str, Any]] = []
    for q in questions:
        query = transform_query(q["question"]) if transform_query else q["question"]
        metas = retrieve_fn(query)
        rows.append(score_question(q.get("relevant") or [], metas))
    return aggregate_component_metrics(rows)
