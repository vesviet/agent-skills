#!/usr/bin/env python3
"""Tier-1 Skill Routing Collision Auditor & Deterministic Trigger Benchmark.

Reads `adapters/antigravity/INDEX_TIER1.json`, loads full frontmatter (`name`,
`description`, `tags`) from each referenced SKILL.md, checks pairwise TF-IDF cosine
similarity against collision threshold (< 0.72), and evaluates Top-3 recall across
`tune` and `holdout` near-miss splits in `tests/evals/routing-triggers.json`.
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
TIER1_MANIFEST = REPO_ROOT / "adapters" / "antigravity" / "INDEX_TIER1.json"
DEFAULT_TRIGGERS = REPO_ROOT / "tests" / "evals" / "routing-triggers.json"

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "before", "after", "by", "for",
    "from", "in", "into", "is", "it", "of", "on", "or", "should", "skill",
    "that", "the", "this", "to", "use", "using", "when", "with", "you", "your",
    "across", "all", "any", "between", "based", "ensuring", "require", "requires",
}


def _stem(tok: str) -> str:
    if len(tok) > 4 and tok.endswith("ies"):
        return tok[:-3] + "y"
    if len(tok) > 4 and tok.endswith("s") and not tok.endswith("ss"):
        return tok[:-1]
    return tok


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [_stem(w) for w in words if len(w) >= 2 and w not in STOPWORDS]


def parse_skill_frontmatter(skill_md: Path) -> dict[str, str]:
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    name = skill_md.parent.name
    description = ""
    tags = ""
    if lines and lines[0].strip() == "---":
        in_desc_block = False
        desc_parts: list[str] = []
        for ln in lines[1:35]:
            if ln.strip() == "---":
                break
            if in_desc_block:
                if ln.startswith(" ") or ln.startswith("\t"):
                    desc_parts.append(ln.strip())
                    continue
                in_desc_block = False
            m_name = re.match(r"^name:\s*(.+)$", ln)
            if m_name:
                name = m_name.group(1).strip().strip("\"'")
            m_desc = re.match(r"^description:\s*(.*)$", ln)
            if m_desc:
                val = m_desc.group(1).strip()
                if val in {">-", ">", "|", "|-"}:
                    in_desc_block = True
                else:
                    description = val.strip("\"'")
            m_tags = re.match(r"^tags:\s*(.+)$", ln)
            if m_tags:
                tags = m_tags.group(1).strip()
        if desc_parts and not description:
            description = " ".join(desc_parts)
    return {"name": name, "description": description, "tags": tags}


def load_tier1_skills(manifest_path: Path = TIER1_MANIFEST, repo_root: Path = REPO_ROOT) -> list[dict[str, str]]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    skills: list[dict[str, str]] = []
    for entry in manifest.get("skills", []):
        rel_url = entry.get("url", "")
        full_path = repo_root / rel_url
        if full_path.is_file():
            meta = parse_skill_frontmatter(full_path)
            if not meta["description"]:
                meta["description"] = entry.get("description", "")
            skills.append(meta)
        else:
            skills.append({
                "name": entry.get("name", ""),
                "description": entry.get("description", ""),
                "tags": "",
            })
    return skills


def build_tfidf_vectors(docs: list[list[str]]) -> tuple[list[dict[str, float]], dict[str, float]]:
    n_docs = max(len(docs), 1)
    df: Counter[str] = Counter()
    for toks in docs:
        for t in set(toks):
            df[t] += 1
    idf = {tok: math.log((n_docs + 1.0) / (freq + 1.0)) + 1.0 for tok, freq in df.items()}

    vectors: list[dict[str, float]] = []
    for toks in docs:
        tf = Counter(toks)
        total = max(len(toks), 1)
        vec = {t: (cnt / total) * idf[t] for t, cnt in tf.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        vectors.append({t: v / norm for t, v in vec.items()})
    return vectors, idf


def cosine_sim(v1: dict[str, float], v2: dict[str, float]) -> float:
    if len(v1) > len(v2):
        v1, v2 = v2, v1
    return sum(val * v2.get(k, 0.0) for k, val in v1.items())


def audit_collisions(
    skills: list[dict[str, str]],
    threshold: float = 0.72,
    top_k: int = 5,
) -> dict[str, Any]:
    """Compute pairwise description TF-IDF cosine similarity and fail >= threshold."""
    docs = [tokenize(s["description"]) for s in skills]
    vecs, _ = build_tfidf_vectors(docs)
    pairs: list[tuple[float, str, str]] = []
    for i in range(len(skills)):
        for j in range(i + 1, len(skills)):
            sim = cosine_sim(vecs[i], vecs[j])
            pairs.append((round(sim, 4), skills[i]["name"], skills[j]["name"]))
    pairs.sort(reverse=True, key=lambda x: x[0])
    violations = [{"similarity": sim, "a": a, "b": b} for sim, a, b in pairs if sim >= threshold]
    top_pairs = [{"similarity": sim, "a": a, "b": b} for sim, a, b in pairs[:top_k]]
    return {
        "passed": len(violations) == 0,
        "skills_checked": len(skills),
        "threshold": threshold,
        "violations": violations,
        "top_pairs": top_pairs,
    }


def evaluate_trigger_routing(
    skills: list[dict[str, str]],
    triggers_data: dict[str, Any],
    min_recall: float = 0.85,
) -> dict[str, Any]:
    """Score deterministic BM25/TF-IDF Top-3 recall over tune and holdout splits."""
    distractors = [
        {"name": d["name"], "description": d.get("description", ""), "tags": ""}
        for d in triggers_data.get("distractors", [])
    ]
    candidates = skills + distractors
    docs = [
        tokenize(f"{c['name'].replace('-', ' ')} {c['name'].replace('-', ' ')} {c['description']} {c['tags']}")
        for c in candidates
    ]
    vecs, idf = build_tfidf_vectors(docs)

    split_stats: dict[str, dict[str, Any]] = {}
    for split_name in ("tune", "holdout"):
        cases = [p for p in triggers_data.get("prompts", []) if p.get("set") == split_name]
        hits = 0
        misses: list[dict[str, Any]] = []
        for case in cases:
            q_toks = tokenize(case["text"])
            q_tf = Counter(q_toks)
            q_vec_raw = {t: (cnt / max(len(q_toks), 1)) * idf.get(t, 1.0) for t, cnt in q_tf.items()}
            q_norm = math.sqrt(sum(v * v for v in q_vec_raw.values())) or 1.0
            q_vec = {t: v / q_norm for t, v in q_vec_raw.items()}

            scored = []
            for idx, cand in enumerate(candidates):
                score = cosine_sim(q_vec, vecs[idx])
                # Slight exact slug phrase boost mirroring router lexical cue
                if cand["name"] in case["text"].lower():
                    score += 0.35
                scored.append((score, cand["name"]))
            scored.sort(reverse=True, key=lambda x: x[0])
            top3 = [name for _, name in scored[:3]]
            if case["expect"] in top3:
                hits += 1
            else:
                misses.append({"id": case["id"], "expect": case["expect"], "top3": top3})
        recall = round(hits / max(len(cases), 1), 4)
        split_stats[split_name] = {
            "total": len(cases),
            "hits_top3": hits,
            "recall_at_3": recall,
            "misses": misses,
        }

    passed = (
        split_stats["tune"]["recall_at_3"] >= min_recall
        and split_stats["holdout"]["recall_at_3"] >= min_recall
    )
    return {"passed": passed, "min_recall": min_recall, "splits": split_stats}


def run_self_test() -> int:
    synth_skills = [
        {"name": "alpha-security", "description": "Use when auditing authentication tokens and zero trust", "tags": ""},
        {"name": "beta-docs", "description": "Use when auditing authentication tokens and zero trust", "tags": ""},
        {"name": "gamma-ui", "description": "Use when testing mobile UI responsive layout at 320px", "tags": ""},
    ]
    col = audit_collisions(synth_skills, threshold=0.72)
    assert col["passed"] is False and col["violations"][0]["a"] in {"alpha-security", "beta-docs"}, col

    clean_skills = [
        {"name": "alpha-security", "description": "Use when auditing OAuth2 PKCE tokens and zero trust policies", "tags": ""},
        {"name": "gamma-ui", "description": "Use when checking responsive mobile viewports and APCA focus rings", "tags": ""},
    ]
    col_ok = audit_collisions(clean_skills, threshold=0.72)
    assert col_ok["passed"] is True, col_ok

    rt = evaluate_trigger_routing(
        clean_skills,
        {
            "distractors": [{"name": "unused-bot", "description": "Unrelated astronomy calculator"}],
            "prompts": [
                {"id": "t1", "set": "tune", "text": "audit OAuth2 PKCE zero trust tokens", "expect": "alpha-security"},
                {"id": "h1", "set": "holdout", "text": "check APCA focus rings on mobile viewports", "expect": "gamma-ui"},
            ],
        },
        min_recall=0.85,
    )
    assert rt["passed"] is True, rt
    print("validate-routing-collisions.py --self-test PASSED (collision threshold + tune/holdout Top-3 routing)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Tier-1 skill routing collision & trigger eval.")
    parser.add_argument("--manifest", type=Path, default=TIER1_MANIFEST)
    parser.add_argument("--triggers", type=Path, default=DEFAULT_TRIGGERS)
    parser.add_argument("--threshold", type=float, default=0.72)
    parser.add_argument("--min-recall", type=float, default=0.85)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    skills = load_tier1_skills(args.manifest, REPO_ROOT)
    col_res = audit_collisions(skills, threshold=args.threshold)
    triggers_data = json.loads(args.triggers.read_text(encoding="utf-8"))
    route_res = evaluate_trigger_routing(skills, triggers_data, min_recall=args.min_recall)

    passed = col_res["passed"] and route_res["passed"]
    if not passed:
        print(json.dumps({"collision_audit": col_res, "routing_eval": route_res}, indent=2))
        return 1

    print(
        f"Routing collision & trigger validation passed: {col_res['skills_checked']} skills checked "
        f"(max cosine {col_res['top_pairs'][0]['similarity']} < {args.threshold}; "
        f"tune Top-3={route_res['splits']['tune']['recall_at_3']}, "
        f"holdout Top-3={route_res['splits']['holdout']['recall_at_3']})."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
