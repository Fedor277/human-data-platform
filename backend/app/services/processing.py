from __future__ import annotations

import io
from dataclasses import dataclass
import fitz
import pytesseract
from PIL import Image
from pypdf import PdfReader


@dataclass(frozen=True)
class ExtractionResult:
    text: str
    page_count: int
    confidence: float | None
    method: str


def _ocr_image_bytes(data: bytes) -> ExtractionResult:
    image = Image.open(io.BytesIO(data)).convert("RGB")
    details = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
    words = [word.strip() for word in details.get("text", []) if word.strip()]
    confidences = [float(c) for c in details.get("conf", []) if str(c) not in {"-1", ""}]
    confidence = (sum(confidences) / len(confidences) / 100) if confidences else None
    return ExtractionResult(text=" ".join(words), page_count=1, confidence=confidence, method="ocr")


def extract_content(data: bytes, content_type: str) -> ExtractionResult:
    if content_type == "text/plain":
        return ExtractionResult(text=data.decode("utf-8", errors="replace"), page_count=1, confidence=1.0, method="text")
    if content_type.startswith("image/"):
        return _ocr_image_bytes(data)
    if content_type != "application/pdf":
        raise ValueError(f"Unsupported content type: {content_type}")

    reader = PdfReader(io.BytesIO(data))
    native_text = "\n\n".join((page.extract_text() or "").strip() for page in reader.pages).strip()
    if len(native_text) >= 80:
        return ExtractionResult(text=native_text, page_count=len(reader.pages), confidence=1.0, method="pdf-text")

    pdf = fitz.open(stream=data, filetype="pdf")
    page_text: list[str] = []
    confidences: list[float] = []
    for page in pdf:
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
        result = _ocr_image_bytes(pix.tobytes("png"))
        page_text.append(result.text)
        if result.confidence is not None:
            confidences.append(result.confidence)
    confidence = sum(confidences) / len(confidences) if confidences else None
    return ExtractionResult(text="\n\n".join(page_text), page_count=len(pdf), confidence=confidence, method="pdf-ocr")
