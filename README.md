# AI Engineer Take-Home Assessment Submission

This repository implements an end-to-end pipeline for:
1. Processing messy legal-style documents.
2. Retrieving grounded evidence for a drafting task.
3. Generating a first-pass grounded draft.
4. Learning reusable improvements from operator edits.

## Project Structure
- `src/ai_assessment/processor.py`: extraction + cleanup + structured fields + quality scoring
- `src/ai_assessment/retriever.py`: BM25 retrieval over chunked passages
- `src/ai_assessment/drafter.py`: grounded case-fact draft generation with evidence citations
- `src/ai_assessment/improver.py`: edit learning and future draft rewriting
- `src/ai_assessment/pipeline.py`: workflow orchestration
- `cli.py`: command-line entrypoint
- `evaluate.py`: evaluation runner and report generator
- `samples/input/`: synthetic messy legal-style source documents
- `samples/tasks/`: drafting task definitions
- `samples/edits/`: simulated operator-edited draft
- `docs/architecture.md`: architecture overview
- `docs/assumptions_tradeoffs.md`: assumptions and tradeoffs

## Setup
Python 3.10+ recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Notes:
- Baseline run has no mandatory third-party package requirement.
- `pdftotext` is used for PDF extraction if available.
- Optional fallback PDF parser can be enabled with `pypdf`.
- Optional OCR fallback for image-only PDFs/images uses `pdf2image` + `pytesseract` + `Pillow`.

OCR system dependency (optional but recommended for scanned docs):

```bash
sudo apt-get update && sudo apt-get install -y tesseract-ocr
```

## Run End-to-End Pipeline
```bash
.venv/bin/python cli.py \
  --inputs samples/input/01_title_report_scan_noise.txt \
           samples/input/02_case_intake_form_ocr.txt \
           samples/input/03_notice_packet_partial.txt \
  --task samples/tasks/case_fact_summary.json \
  --output-dir outputs/run \
  --memory-path outputs/edit_memory.json
```

### Run with Operator Edit Learning
```bash
.venv/bin/python cli.py \
  --inputs samples/input/01_title_report_scan_noise.txt \
           samples/input/02_case_intake_form_ocr.txt \
           samples/input/03_notice_packet_partial.txt \
  --task samples/tasks/case_fact_summary.json \
  --output-dir outputs/run_with_learning \
  --memory-path outputs/edit_memory.json \
  --edited-draft samples/edits/edited_draft.md
```

## Evaluation
```bash
.venv/bin/python evaluate.py
```

Evaluation artifacts:
- `outputs/evaluation/results.json`
- `outputs/evaluation/results.md`

## Optional: API Endpoints
Run API server:

```bash
.venv/bin/uvicorn api.main:app --host 0.0.0.0 --port 8000
```

Available endpoints:
- `GET /health`: health check
- `POST /run`: run pipeline from uploaded files and form fields (`task_name`, `query`, `files`)
- `GET /evaluation`: fetch `outputs/evaluation/results.json`

## Optional: Simple UI
Run Streamlit UI:

```bash
.venv/bin/streamlit run ui/app.py
```

UI supports file upload, running the pipeline, and viewing draft + evidence.

## Optional: Tests
Run test suite:

```bash
.venv/bin/pytest -q
```

Included tests:
- `tests/test_processor.py`
- `tests/test_retriever.py`
- `tests/test_pipeline.py`

## Optional: Docker Setup
Build and run API with Docker:

```bash
docker build -t ai-assessment .
docker run --rm -p 8000:8000 ai-assessment
```

Run both API and UI with Docker Compose:

```bash
docker compose up --build
```

- API: `http://localhost:8000`
- UI: `http://localhost:8501`

## What the System Produces
For each run:
- `processed_documents.json`: cleaned text + structured fields + quality signals
- `retrieval.json`: top passages, ids, and scores
- `default_draft.md`: grounded first-pass draft
- `evidence_map.json`: explicit claim-to-evidence links
- `learning_summary.json`: learned replacement rules from operator edits
- `improved_draft.md`: draft after applying learned improvements

## Grounding Controls
- Draft bullets include evidence IDs (e.g., `[E4:02_case_intake_form_ocr_p0]`).
- Evidence passages are persisted and inspectable.
- Unknown/unclear source markers are explicitly surfaced in the draft.

## Evaluation Approach
The evaluation script measures:
- Passage retrieval volume and source diversity.
- Query-term evidence hit rate (proxy for retrieval relevance to task query).
- Citation coverage across draft bullets.
- Unsupported-claim rate (bullets without evidence citation).
- Edit-improvement adoption rate after learning from operator edits.

## Limitations
- Retrieval is lexical BM25, so semantic matching is weaker than embedding retrieval.
- Draft generation is template/extractive, prioritizing grounding over fluency.
- Edit learning is line-level replacement, so deeper structural style transfer is limited.
- OCR quality depends on document image quality and local Tesseract availability.

## Notes on Scope
- This is intentionally lightweight and deterministic to prioritize inspectability.
- It can be extended with OCR engines, embedding retrieval, and richer edit-learning models.
