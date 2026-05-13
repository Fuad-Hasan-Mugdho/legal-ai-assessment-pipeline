from __future__ import annotations

import re
from collections import defaultdict

from .types import DraftOutput, ProcessedDocument, RetrievalResult


class GroundedDrafter:
    """Creates a first-pass internal memo grounded with explicit evidence ids."""

    def generate_case_fact_summary(
        self,
        task_name: str,
        retrieval: RetrievalResult,
        documents: list[ProcessedDocument],
    ) -> DraftOutput:
        by_doc = defaultdict(list)
        for passage in retrieval.passages:
            by_doc[passage.doc_id].append(passage)

        evidence_map: list[dict[str, object]] = []
        lines: list[str] = [f"# {task_name}", "", "## Matter Snapshot"]

        for idx, passage in enumerate(retrieval.passages[:3], start=1):
            claim = self._summarize_sentence(passage.text)
            lines.append(f"- {claim} [E{idx}:{passage.passage_id}]")
            evidence_map.append(
                {
                    "claim_id": f"snapshot_{idx}",
                    "claim_text": claim,
                    "evidence": [self._passage_to_dict(passage)],
                }
            )

        lines.append("")
        lines.append("## Key Evidence by Source")
        citation_idx = 4
        for doc in documents:
            passages = by_doc.get(doc.doc_id, [])[:2]
            if not passages:
                continue
            lines.append(f"### Source: {doc.doc_id}")
            for passage in passages:
                claim = self._summarize_sentence(passage.text)
                lines.append(f"- {claim} [E{citation_idx}:{passage.passage_id}]")
                evidence_map.append(
                    {
                        "claim_id": f"source_{doc.doc_id}_{citation_idx}",
                        "claim_text": claim,
                        "evidence": [self._passage_to_dict(passage)],
                    }
                )
                citation_idx += 1
            lines.append("")

        lines.append("## Missing or Unclear Information")
        unknowns = self._find_unknowns(documents)
        if unknowns:
            for idx, item in enumerate(unknowns, start=1):
                lines.append(f"- {item} [E?]")
        else:
            lines.append("- No explicit unknown markers were detected in the source set.")

        return DraftOutput(
            task_name=task_name,
            draft_markdown="\n".join(lines).strip() + "\n",
            evidence_map=evidence_map,
        )

    def _summarize_sentence(self, text: str, max_words: int = 26) -> str:
        sentence = re.split(r"(?<=[.!?])\s+", text.strip())[0]
        words = sentence.split()
        if len(words) <= max_words:
            return sentence
        return " ".join(words[:max_words]).rstrip(" ,.;:") + "..."

    def _find_unknowns(self, documents: list[ProcessedDocument]) -> list[str]:
        markers = ["[illegible]", "[unclear]", "???", "___", "[smudged]"]
        unknowns: list[str] = []
        for doc in documents:
            lower = doc.raw_text.lower()
            for marker in markers:
                count = lower.count(marker)
                if count:
                    unknowns.append(f"{doc.doc_id} contains '{marker}' {count} time(s).")
        return unknowns

    def _passage_to_dict(self, passage) -> dict[str, object]:
        return {
            "passage_id": passage.passage_id,
            "doc_id": passage.doc_id,
            "score": passage.score,
            "text": passage.text,
        }
