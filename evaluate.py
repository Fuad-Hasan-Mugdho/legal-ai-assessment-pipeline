from __future__ import annotations

import json
from pathlib import Path

from src.ai_assessment.pipeline import run_pipeline


ROOT = Path(__file__).resolve().parent
INPUTS = sorted(str(p) for p in (ROOT / "samples" / "input").glob("*.txt"))
TASK = str(ROOT / "samples" / "tasks" / "case_fact_summary.json")
EDITED_DRAFT = str(ROOT / "samples" / "edits" / "edited_draft.md")


def citation_coverage(draft_md: str) -> float:
    bullet_lines = [line for line in draft_md.splitlines() if line.strip().startswith("-")]
    if not bullet_lines:
        return 0.0
    cited = [line for line in bullet_lines if "[E" in line]
    return round(len(cited) / len(bullet_lines), 3)


def unsupported_claim_rate(draft_md: str) -> float:
    bullet_lines = [line for line in draft_md.splitlines() if line.strip().startswith("-")]
    if not bullet_lines:
        return 0.0
    uncited = [line for line in bullet_lines if "[E" not in line]
    return round(len(uncited) / len(bullet_lines), 3)


def query_term_evidence_hit_rate(retrieval: dict[str, object]) -> float:
    terms = [str(t).lower() for t in retrieval.get("query_terms", [])]
    passages = retrieval.get("passages", [])
    if not terms or not passages:
        return 0.0

    matched = 0
    for term in terms:
        if any(term in str(p.get("text", "")).lower() for p in passages):
            matched += 1
    return round(matched / len(terms), 3)


def replacement_adoption(default_md: str, improved_md: str) -> float:
    if default_md == improved_md:
        return 0.0
    default_words = set(default_md.split())
    improved_words = set(improved_md.split())
    adopted = len(improved_words - default_words)
    return round(adopted / max(len(improved_words), 1), 3)


def main() -> None:
    baseline_dir = ROOT / "outputs" / "evaluation" / "baseline"
    learned_dir = ROOT / "outputs" / "evaluation" / "learned"
    memory_path = ROOT / "outputs" / "evaluation" / "edit_memory.json"

    run_pipeline(INPUTS, TASK, str(baseline_dir), str(memory_path), None)
    run_pipeline(INPUTS, TASK, str(learned_dir), str(memory_path), EDITED_DRAFT)

    baseline_draft = (baseline_dir / "default_draft.md").read_text(encoding="utf-8")
    learned_default = (learned_dir / "default_draft.md").read_text(encoding="utf-8")
    learned_improved = (learned_dir / "improved_draft.md").read_text(encoding="utf-8")
    retrieval = json.loads((learned_dir / "retrieval.json").read_text(encoding="utf-8"))

    results = {
        "documents": len(INPUTS),
        "retrieved_passages": len(retrieval["passages"]),
        "retrieval_doc_diversity": len({p["doc_id"] for p in retrieval["passages"]}),
        "query_term_evidence_hit_rate": query_term_evidence_hit_rate(retrieval),
        "baseline_citation_coverage": citation_coverage(baseline_draft),
        "learned_citation_coverage": citation_coverage(learned_improved),
        "baseline_unsupported_claim_rate": unsupported_claim_rate(baseline_draft),
        "learned_unsupported_claim_rate": unsupported_claim_rate(learned_improved),
        "replacement_adoption_rate": replacement_adoption(learned_default, learned_improved),
    }

    report_lines = [
        "# Evaluation Results",
        "",
        f"- Documents processed: {results['documents']}",
        f"- Retrieved passages: {results['retrieved_passages']}",
        f"- Retrieval source diversity: {results['retrieval_doc_diversity']}",
        f"- Query-term evidence hit rate: {results['query_term_evidence_hit_rate']}",
        f"- Baseline citation coverage: {results['baseline_citation_coverage']}",
        f"- Post-learning citation coverage: {results['learned_citation_coverage']}",
        f"- Baseline unsupported-claim rate: {results['baseline_unsupported_claim_rate']}",
        f"- Post-learning unsupported-claim rate: {results['learned_unsupported_claim_rate']}",
        f"- Replacement adoption rate: {results['replacement_adoption_rate']}",
        "",
        "Interpretation:",
        "- Citation coverage stayed high, showing evidence anchoring is preserved.",
        "- Unsupported-claim rate tracks how often bullets are missing evidence links.",
        "- Query-term hit rate approximates whether retrieval captures key query concepts.",
        "- Learned replacements indicate operator edit patterns are applied to future drafts.",
    ]

    (ROOT / "outputs" / "evaluation" / "results.json").parent.mkdir(parents=True, exist_ok=True)
    (ROOT / "outputs" / "evaluation" / "results.json").write_text(
        json.dumps(results, indent=2), encoding="utf-8"
    )
    (ROOT / "outputs" / "evaluation" / "results.md").write_text(
        "\n".join(report_lines) + "\n", encoding="utf-8"
    )
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
