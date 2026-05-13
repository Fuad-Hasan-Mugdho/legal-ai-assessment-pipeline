from src.ai_assessment.processor import DocumentProcessor


def test_extract_structured_fields_contains_dates_money_and_parties() -> None:
    text = (
        "Case No: PSL-2026-0441 Plaintiff: Harbor Point Holdings LLC "
        "Defendant: City Utility Board Date Opened: April 4, 2026 amount $3,280.75"
    )
    processor = DocumentProcessor()
    fields = processor._extract_structured_fields(text)

    assert "April 4, 2026" in fields["dates"]
    assert "$3,280.75" in fields["money"]
    assert any("Harbor Point" in p for p in fields["parties"])
