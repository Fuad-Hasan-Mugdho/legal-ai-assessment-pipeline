from __future__ import annotations

import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import streamlit as st

from src.ai_assessment.pipeline import run_pipeline

st.set_page_config(page_title="AI Assessment UI", layout="wide")
st.title("AI Engineer Assessment Demo")

st.write("Upload messy legal-style files, run grounded drafting, and inspect evidence.")

col1, col2 = st.columns(2)
with col1:
    task_name = st.text_input("Task name", "Case Fact Summary - Uploaded Set")
with col2:
    query = st.text_input(
        "Draft query",
        "Summarize parties, timeline, disputed amounts, and missing evidence.",
    )

uploads = st.file_uploader("Upload source files", accept_multiple_files=True)

if st.button("Run Pipeline", type="primary"):
    if not uploads:
        st.error("Please upload at least one file.")
    else:
        run_dir = Path("outputs/ui_run")
        run_dir.mkdir(parents=True, exist_ok=True)

        input_paths: list[str] = []
        for up in uploads:
            suffix = Path(up.name).suffix or ".txt"
            with NamedTemporaryFile(delete=False, suffix=suffix, dir=run_dir) as tmp:
                tmp.write(up.getvalue())
                input_paths.append(tmp.name)

        task_path = run_dir / "task.json"
        task_path.write_text(
            json.dumps({"task_name": task_name, "query": query}, indent=2),
            encoding="utf-8",
        )

        summary = run_pipeline(
            input_paths=input_paths,
            task_path=str(task_path),
            output_dir=str(run_dir),
            memory_path="outputs/ui_edit_memory.json",
        )

        st.success("Pipeline completed")
        st.json(summary)

        draft = (run_dir / "default_draft.md").read_text(encoding="utf-8")
        retrieval = json.loads((run_dir / "retrieval.json").read_text(encoding="utf-8"))
        evidence_map = json.loads((run_dir / "evidence_map.json").read_text(encoding="utf-8"))

        st.subheader("Draft")
        st.markdown(draft)

        st.subheader("Retrieved Evidence")
        for p in retrieval.get("passages", []):
            st.markdown(f"**{p['passage_id']}** (score={p['score']})")
            st.caption(p["text"])

        st.subheader("Evidence Map")
        st.json(evidence_map)
