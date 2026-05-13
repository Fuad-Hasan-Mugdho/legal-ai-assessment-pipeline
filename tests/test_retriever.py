from src.ai_assessment.retriever import BM25Retriever
from src.ai_assessment.types import ProcessedDocument


def test_retriever_returns_relevant_passage() -> None:
    docs = [
        ProcessedDocument(
            doc_id="d1",
            source_path="d1.txt",
            raw_text="",
            clean_text="Utility assessment for parcel 77A-9011 is disputed.",
            structured_data={},
            extraction_quality={},
        ),
        ProcessedDocument(
            doc_id="d2",
            source_path="d2.txt",
            raw_text="",
            clean_text="Unrelated memo about office furniture.",
            structured_data={},
            extraction_quality={},
        ),
    ]

    r = BM25Retriever()
    r.build_index(docs)
    out = r.retrieve("utility assessment parcel 77A-9011", top_k=1)

    assert len(out.passages) == 1
    assert out.passages[0].doc_id == "d1"
