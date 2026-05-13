from __future__ import annotations

import re
import subprocess
from pathlib import Path

from .types import ProcessedDocument


class DocumentProcessor:
    """Extracts text and useful fields from messy legal-style files."""

    UNKNOWN_MARKERS = ("[illegible]", "???", "___", "[unclear]", "[smudged]")

    def process_paths(self, paths: list[str]) -> list[ProcessedDocument]:
        outputs: list[ProcessedDocument] = []
        for path in paths:
            source = Path(path)
            raw_text = self._read_text(source)
            clean_text = self._normalize_text(raw_text)
            structured = self._extract_structured_fields(clean_text)
            quality = self._estimate_quality(raw_text, clean_text)
            outputs.append(
                ProcessedDocument(
                    doc_id=source.stem,
                    source_path=str(source),
                    raw_text=raw_text,
                    clean_text=clean_text,
                    structured_data=structured,
                    extraction_quality=quality,
                )
            )
        return outputs

    def _read_text(self, path: Path) -> str:
        suffix = path.suffix.lower()
        if suffix in {".txt", ".md", ".csv", ".log"}:
            return path.read_text(encoding="utf-8", errors="replace")
        if suffix == ".pdf":
            return self._extract_pdf_text(path)
        if suffix in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}:
            return self._ocr_image(path)
        return path.read_text(encoding="utf-8", errors="replace")

    def _extract_pdf_text(self, path: Path) -> str:
        # Try local pdftotext first because it handles many noisy PDFs robustly.
        try:
            result = subprocess.run(
                ["pdftotext", str(path), "-"],
                check=True,
                capture_output=True,
                text=True,
            )
            text = result.stdout.strip()
            if text:
                return text
        except Exception:
            pass

        try:
            from pypdf import PdfReader  # type: ignore

            reader = PdfReader(str(path))
            text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
            if text:
                return text
        except Exception:
            pass

        return self._ocr_pdf(path)

    def _ocr_pdf(self, path: Path) -> str:
        try:
            from pdf2image import convert_from_path  # type: ignore
            import pytesseract  # type: ignore

            pages = convert_from_path(str(path), dpi=200)
            texts: list[str] = []
            for page in pages:
                page_text = pytesseract.image_to_string(page) or ""
                if page_text.strip():
                    texts.append(page_text)
            return "\n".join(texts).strip()
        except Exception:
            return ""

    def _ocr_image(self, path: Path) -> str:
        try:
            from PIL import Image  # type: ignore
            import pytesseract  # type: ignore

            with Image.open(path) as image:
                return (pytesseract.image_to_string(image) or "").strip()
        except Exception:
            return ""

    def _normalize_text(self, text: str) -> str:
        replacements = {
            "\ufb01": "fi",
            "\ufb02": "fl",
            "\u2019": "'",
            "\u201c": '"',
            "\u201d": '"',
        }
        for bad, good in replacements.items():
            text = text.replace(bad, good)

        text = re.sub(r"(?<=[a-zA-Z])-\n(?=[a-zA-Z])", "", text)
        text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text

    def _extract_structured_fields(self, text: str) -> dict[str, list[str]]:
        fields: dict[str, list[str]] = {
            "dates": re.findall(r"\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|[A-Z][a-z]+\s+\d{1,2},\s+\d{4})\b", text),
            "parcel_ids": re.findall(r"\b(?:Parcel|PIN|APN)\s*[:#-]?\s*([A-Z0-9-]{5,})", text, flags=re.IGNORECASE),
            "case_numbers": re.findall(r"\b(?:Case|Docket)\s*(?:No\.|Number)?\s*[:#-]?\s*([A-Z0-9-]{4,})", text, flags=re.IGNORECASE),
            "money": re.findall(r"\$\s?\d[\d,]*(?:\.\d{2})?", text),
        }

        party_patterns = [
            r"Plaintiff\s*[:\-]\s*([A-Z][A-Za-z\s\.,&'-]{2,})",
            r"Defendant\s*[:\-]\s*([A-Z][A-Za-z\s\.,&'-]{2,})",
            r"Buyer\s*[:\-]\s*([A-Z][A-Za-z\s\.,&'-]{2,})",
            r"Seller\s*[:\-]\s*([A-Z][A-Za-z\s\.,&'-]{2,})",
        ]
        parties: list[str] = []
        for pattern in party_patterns:
            parties.extend(re.findall(pattern, text, flags=re.IGNORECASE))
        fields["parties"] = sorted(set(p.strip() for p in parties if p.strip()))
        return fields

    def _estimate_quality(self, raw_text: str, clean_text: str) -> dict[str, float | int]:
        raw_len = max(len(raw_text), 1)
        unknown_hits = sum(raw_text.lower().count(marker) for marker in self.UNKNOWN_MARKERS)
        symbol_noise = len(re.findall(r"[^\w\s\.,:$%#\-/\[\]\(\)]", raw_text))
        quality_score = max(0.0, 1.0 - ((unknown_hits * 8 + symbol_noise * 0.1) / raw_len))
        return {
            "raw_chars": len(raw_text),
            "clean_chars": len(clean_text),
            "unknown_markers": unknown_hits,
            "symbol_noise": symbol_noise,
            "quality_score": round(quality_score, 3),
        }
