from __future__ import annotations

import math
import re
from collections import Counter, defaultdict

from .types import Passage, ProcessedDocument, RetrievalResult


class BM25Retriever:
    def __init__(self, chunk_size: int = 120, overlap: int = 30, k1: float = 1.5, b: float = 0.75):
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.k1 = k1
        self.b = b
        self.passages: list[Passage] = []
        self.doc_freq: dict[str, int] = defaultdict(int)
        self.term_freqs: list[Counter[str]] = []
        self.doc_lengths: list[int] = []
        self.avgdl: float = 0.0

    def build_index(self, documents: list[ProcessedDocument]) -> None:
        self.passages = []
        self.doc_freq = defaultdict(int)
        self.term_freqs = []
        self.doc_lengths = []

        for doc in documents:
            for idx, chunk in enumerate(self._chunk_text(doc.clean_text)):
                passage = Passage(
                    passage_id=f"{doc.doc_id}_p{idx}",
                    doc_id=doc.doc_id,
                    text=chunk["text"],
                    start_word=chunk["start"],
                    end_word=chunk["end"],
                )
                self.passages.append(passage)

        for passage in self.passages:
            terms = self._tokenize(passage.text)
            tf = Counter(terms)
            self.term_freqs.append(tf)
            self.doc_lengths.append(len(terms))
            for term in tf:
                self.doc_freq[term] += 1

        self.avgdl = sum(self.doc_lengths) / max(len(self.doc_lengths), 1)

    def retrieve(self, query: str, top_k: int = 6) -> RetrievalResult:
        query_terms = self._tokenize(query)
        scored: list[Passage] = []

        for idx, passage in enumerate(self.passages):
            score = self._score_passage(idx, query_terms)
            if score <= 0:
                continue
            scored.append(
                Passage(
                    passage_id=passage.passage_id,
                    doc_id=passage.doc_id,
                    text=passage.text,
                    start_word=passage.start_word,
                    end_word=passage.end_word,
                    score=round(score, 4),
                )
            )

        scored.sort(key=lambda p: p.score, reverse=True)
        return RetrievalResult(query=query, passages=scored[:top_k], query_terms=sorted(set(query_terms)))

    def _score_passage(self, idx: int, query_terms: list[str]) -> float:
        score = 0.0
        tf = self.term_freqs[idx]
        dl = self.doc_lengths[idx]
        total_docs = len(self.passages)

        for term in query_terms:
            if term not in tf:
                continue
            df = self.doc_freq.get(term, 0)
            idf = math.log(1 + (total_docs - df + 0.5) / (df + 0.5))
            freq = tf[term]
            denom = freq + self.k1 * (1 - self.b + self.b * dl / max(self.avgdl, 1))
            score += idf * ((freq * (self.k1 + 1)) / max(denom, 1e-9))
        return score

    def _chunk_text(self, text: str) -> list[dict[str, int | str]]:
        words = text.split()
        if not words:
            return []
        chunks: list[dict[str, int | str]] = []
        step = max(1, self.chunk_size - self.overlap)
        for start in range(0, len(words), step):
            end = min(len(words), start + self.chunk_size)
            chunk_text = " ".join(words[start:end])
            chunks.append({"start": start, "end": end, "text": chunk_text})
            if end == len(words):
                break
        return chunks

    def _tokenize(self, text: str) -> list[str]:
        return re.findall(r"[a-zA-Z0-9]{2,}", text.lower())
