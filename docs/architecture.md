# Architecture Overview

## Goal
Build a practical legal-style drafting pipeline that is grounded in evidence and improves from operator edits.

## Components
1. Document Processing (`src/ai_assessment/processor.py`)
- Ingests text-like files and PDFs.
- Extracts normalized text and structured fields (dates, parties, parcel ids, case/docket ids, amounts).
- Emits extraction quality signals for noisy/unclear content.

2. Retrieval (`src/ai_assessment/retriever.py`)
- Chunks processed text into overlapping passages.
- Builds a BM25-style lexical index.
- Retrieves top passages for the drafting query.

3. Draft Generation (`src/ai_assessment/drafter.py`)
- Produces a first-pass "case fact summary" memo.
- Anchors each factual bullet with explicit evidence citation ids (e.g., `[E4:doc_p1]`).
- Emits a machine-readable `evidence_map.json` for auditability.

4. Improvement from Operator Edits (`src/ai_assessment/improver.py`)
- Captures replacement patterns from edited drafts.
- Stores learned rewrite rules in `edit_memory.json`.
- Applies learned edits to future drafts to improve wording and structure consistency.

5. Orchestration (`src/ai_assessment/pipeline.py`, `cli.py`, `evaluate.py`)
- Runs end-to-end workflow.
- Writes all intermediates and outputs for review.
- Runs evaluation and reports quantitative metrics.

## Data Flow
1. Inputs -> `processed_documents.json`
2. Processed docs -> retrieval query -> `retrieval.json`
3. Retrieval evidence -> draft -> `default_draft.md` + `evidence_map.json`
4. Optional edited draft -> learned rules -> `learning_summary.json`
5. Learned rules -> future draft rewrite -> `improved_draft.md`

## Grounding and Inspectability
- Every major claim in the draft references explicit evidence passage ids.
- Retrieval output is persisted with passage text and scores.
- Evidence map links claims to exact source passages.

## Practical Scope Choices
- Uses lightweight lexical retrieval for deterministic and inspectable behavior.
- Avoids heavy LLM dependencies to keep setup simple and reproducible.
- Supports OCR-noise handling heuristics and quality scoring, with optional PDF fallback parser.
