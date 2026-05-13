from pathlib import Path

from src.ai_assessment.pipeline import run_pipeline


def test_pipeline_generates_expected_outputs(tmp_path: Path) -> None:
    input_file = tmp_path / "doc.txt"
    input_file.write_text(
        "Case No: PSL-1 Plaintiff: A Corp Defendant: B Board Parcel: 77A-9011 $100.00",
        encoding="utf-8",
    )

    task = tmp_path / "task.json"
    task.write_text(
        '{"task_name": "Test Task", "query": "summarize parcel dispute"}',
        encoding="utf-8",
    )

    out_dir = tmp_path / "out"
    summary = run_pipeline(
        input_paths=[str(input_file)],
        task_path=str(task),
        output_dir=str(out_dir),
        memory_path=str(tmp_path / "memory.json"),
    )

    assert summary["processed_count"] == 1
    assert (out_dir / "processed_documents.json").exists()
    assert (out_dir / "retrieval.json").exists()
    assert (out_dir / "default_draft.md").exists()


def test_pipeline_learning_loop_learns_and_rewrites(tmp_path: Path) -> None:
    input_file = tmp_path / "doc.txt"
    input_file.write_text(
        "Case No: PSL-2 Plaintiff: Harbor Corp Defendant: City Board Parcel: 77A-9011 $150.00",
        encoding="utf-8",
    )

    task = tmp_path / "task.json"
    task.write_text(
        '{"task_name": "Learning Test", "query": "summarize plaintiff and defendant"}',
        encoding="utf-8",
    )

    baseline_dir = tmp_path / "baseline"
    memory_path = tmp_path / "memory.json"
    run_pipeline(
        input_paths=[str(input_file)],
        task_path=str(task),
        output_dir=str(baseline_dir),
        memory_path=str(memory_path),
    )

    default_draft = (baseline_dir / "default_draft.md").read_text(encoding="utf-8")
    edited_draft = default_draft.replace("Matter Snapshot", "Executive Snapshot")
    edited_path = tmp_path / "edited.md"
    edited_path.write_text(edited_draft, encoding="utf-8")

    learned_dir = tmp_path / "learned"
    run_pipeline(
        input_paths=[str(input_file)],
        task_path=str(task),
        output_dir=str(learned_dir),
        memory_path=str(memory_path),
        edited_draft_path=str(edited_path),
    )

    learning_summary = (learned_dir / "learning_summary.json").read_text(encoding="utf-8")
    improved_draft = (learned_dir / "improved_draft.md").read_text(encoding="utf-8")
    learned_default = (learned_dir / "default_draft.md").read_text(encoding="utf-8")

    assert '"total_rules":' in learning_summary
    assert "Executive Snapshot" in improved_draft
    assert improved_draft != learned_default
