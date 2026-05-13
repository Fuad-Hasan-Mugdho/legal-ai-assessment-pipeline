from __future__ import annotations

import json
from pathlib import Path

from .drafter import GroundedDrafter
from .improver import EditImprover
from .processor import DocumentProcessor
from .retriever import BM25Retriever


def run_pipeline(
    input_paths: list[str],
    task_path: str,
    output_dir: str,
    memory_path: str,
    edited_draft_path: str | None = None,
) -> dict[str, object]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    task = json.loads(Path(task_path).read_text(encoding="utf-8"))
    task_name = task["task_name"]
    query = task["query"]

    processor = DocumentProcessor()
    processed_docs = processor.process_paths(input_paths)

    retriever = BM25Retriever()
    retriever.build_index(processed_docs)
    retrieval = retriever.retrieve(query=query, top_k=8)

    drafter = GroundedDrafter()
    draft = drafter.generate_case_fact_summary(task_name, retrieval, processed_docs)

    improver = EditImprover(memory_path)

    processed_payload = [
        {
            "doc_id": d.doc_id,
            "source_path": d.source_path,
            "structured_data": d.structured_data,
            "extraction_quality": d.extraction_quality,
            "clean_text": d.clean_text,
        }
        for d in processed_docs
    ]

    retrieval_payload = {
        "query": retrieval.query,
        "query_terms": retrieval.query_terms,
        "passages": [
            {
                "passage_id": p.passage_id,
                "doc_id": p.doc_id,
                "score": p.score,
                "text": p.text,
            }
            for p in retrieval.passages
        ],
    }

    (out / "processed_documents.json").write_text(
        json.dumps(processed_payload, indent=2), encoding="utf-8"
    )
    (out / "retrieval.json").write_text(json.dumps(retrieval_payload, indent=2), encoding="utf-8")
    (out / "default_draft.md").write_text(draft.draft_markdown, encoding="utf-8")
    (out / "evidence_map.json").write_text(json.dumps(draft.evidence_map, indent=2), encoding="utf-8")

    learning_summary: dict[str, object] = {"learned_rules": [], "total_rules": len(improver.get_rules())}
    if edited_draft_path:
        edited_draft = Path(edited_draft_path).read_text(encoding="utf-8")
        learning_summary = improver.capture_edits(draft.draft_markdown, edited_draft)

    improved_draft = improver.apply_improvements(draft.draft_markdown)
    (out / "improved_draft.md").write_text(improved_draft, encoding="utf-8")
    (out / "learning_summary.json").write_text(
        json.dumps(learning_summary, indent=2), encoding="utf-8"
    )

    return {
        "task_name": task_name,
        "output_dir": str(out),
        "processed_count": len(processed_docs),
        "retrieved_count": len(retrieval.passages),
        "learned_rules": learning_summary.get("total_rules", 0),
    }
