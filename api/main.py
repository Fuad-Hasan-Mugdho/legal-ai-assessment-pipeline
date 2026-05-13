from __future__ import annotations

import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from src.ai_assessment.pipeline import run_pipeline

app = FastAPI(title="AI Assessment API", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/run")
async def run_assessment(
    task_name: str = Form(...),
    query: str = Form(...),
    files: list[UploadFile] = File(...),
) -> dict[str, object]:
    if not files:
        raise HTTPException(status_code=400, detail="At least one file is required")

    work_dir = Path("outputs/api_run")
    work_dir.mkdir(parents=True, exist_ok=True)

    input_paths: list[str] = []
    for up in files:
        suffix = Path(up.filename or "upload.txt").suffix or ".txt"
        with NamedTemporaryFile(delete=False, suffix=suffix, dir=work_dir) as tmp:
            content = await up.read()
            tmp.write(content)
            input_paths.append(tmp.name)

    task_payload = {"task_name": task_name, "query": query}
    task_path = work_dir / "task.json"
    task_path.write_text(json.dumps(task_payload, indent=2), encoding="utf-8")

    summary = run_pipeline(
        input_paths=input_paths,
        task_path=str(task_path),
        output_dir=str(work_dir),
        memory_path="outputs/api_edit_memory.json",
    )

    draft = (work_dir / "default_draft.md").read_text(encoding="utf-8")
    retrieval = json.loads((work_dir / "retrieval.json").read_text(encoding="utf-8"))

    return {
        "summary": summary,
        "draft": draft,
        "retrieved_passages": retrieval.get("passages", []),
    }


@app.get("/evaluation")
def evaluation_results() -> dict[str, object]:
    path = Path("outputs/evaluation/results.json")
    if not path.exists():
        raise HTTPException(status_code=404, detail="Run evaluate.py first")
    return json.loads(path.read_text(encoding="utf-8"))
