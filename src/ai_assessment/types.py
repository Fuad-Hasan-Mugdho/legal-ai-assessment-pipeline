from dataclasses import dataclass, field
from typing import Any


@dataclass
class ProcessedDocument:
    doc_id: str
    source_path: str
    raw_text: str
    clean_text: str
    structured_data: dict[str, Any]
    extraction_quality: dict[str, Any]


@dataclass
class Passage:
    passage_id: str
    doc_id: str
    text: str
    start_word: int
    end_word: int
    score: float = 0.0


@dataclass
class RetrievalResult:
    query: str
    passages: list[Passage] = field(default_factory=list)
    query_terms: list[str] = field(default_factory=list)


@dataclass
class DraftOutput:
    task_name: str
    draft_markdown: str
    evidence_map: list[dict[str, Any]]
