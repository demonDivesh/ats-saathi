"""Text and layout extraction from PDF, DOCX, and TXT files in memory."""

import io
import re
import shutil
import statistics
from dataclasses import dataclass, field
from typing import Any

from charset_normalizer import from_bytes

from app.core.errors import AppError
from app.security.sanitizer import sanitize_text

NON_PRINTABLE_RE = re.compile(r"[\ufffd\u25a0-\u25ff]")


@dataclass
class ExtractedDocument:
    """Result of raw text and structural metadata extraction."""

    text: str
    file_type: str
    page_count: int = 1
    word_count: int = 0
    char_count: int = 0
    table_count: int = 0
    image_count: int = 0
    likely_multi_column: bool = False
    likely_scanned: bool = False
    ocr_used: bool = False
    parser_used: str = "plain_text"
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


def _detect_multi_column(page: Any) -> bool:
    """Estimate whether a pdfplumber page uses a multi-column layout."""
    try:
        words = page.extract_words(keep_blank_chars=False, use_text_flow=False)
        if len(words) < 40 or not page.width:
            return False
        mid = float(page.width) / 2.0
        # Check if few lines span across the horizontal midpoint while both halves hold substantial words.
        left_count = 0
        right_count = 0
        spanning = 0
        for w in words:
            x0, x1 = float(w.get("x0", 0)), float(w.get("x1", 0))
            if x0 < mid - 12 and x1 > mid + 12:
                spanning += 1
            elif x1 <= mid:
                left_count += 1
            elif x0 >= mid:
                right_count += 1
        total = left_count + right_count + spanning
        if total == 0:
            return False
        # Group by rounded top coordinate to detect side-by-side distinct text blocks.
        row_bands: dict[int, list[tuple[float, float]]] = {}
        for w in words:
            band = int(round(float(w.get("top", 0)) / 10.0))
            row_bands.setdefault(band, []).append((float(w.get("x0", 0)), float(w.get("x1", 0))))
        gap_rows = 0
        for spans in row_bands.values():
            if len(spans) < 4:
                continue
            spans.sort()
            max_gap = max(spans[i + 1][0] - spans[i][1] for i in range(len(spans) - 1))
            if max_gap > float(page.width) * 0.08:
                left_side = any(s[1] < mid for s in spans)
                right_side = any(s[0] > mid for s in spans)
                if left_side and right_side:
                    gap_rows += 1
        return (
            left_count / total >= 0.25
            and right_count / total >= 0.25
            and spanning / total < 0.06
            and gap_rows >= max(5, int(len(row_bands) * 0.22))
        )
    except Exception:
        return False


def _try_ocr_pdf(data: bytes, max_pages: int = 3) -> tuple[str, bool, str | None]:
    """Attempt optional local OCR with pytesseract if both library and binary exist."""
    if shutil.which("tesseract") is None:
        return "", False, "Local Tesseract OCR binary is not installed."
    try:
        import pdfplumber
        import pytesseract  # type: ignore[import-untyped]

        texts: list[str] = []
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for page in pdf.pages[:max_pages]:
                img = page.to_image(resolution=180).original
                texts.append(pytesseract.image_to_string(img))
        combined = "\n".join(texts).strip()
        if combined:
            return combined, True, None
        return "", False, "OCR completed but no readable text could be detected."
    except Exception as exc:
        return "", False, f"Optional OCR unavailable ({type(exc).__name__})."


def extract_from_pdf(data: bytes, *, enable_ocr: bool = True, max_chars: int = 120000) -> ExtractedDocument:
    """Extract text and formatting evidence from a PDF byte buffer."""
    warnings: list[str] = []
    page_texts: list[str] = []
    table_count = 0
    image_count = 0
    multi_col_pages = 0
    page_count = 0
    parser_used = "pdfplumber"

    try:
        import pdfplumber
        from pdfminer.pdfdocument import PDFPasswordIncorrect
    except ImportError as exc:
        raise AppError(
            "PDF parsing library is not available on this server.",
            code="PARSER_UNAVAILABLE",
            status_code=503,
        ) from exc

    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            page_count = len(pdf.pages)
            if page_count == 0:
                raise AppError("The uploaded PDF has no pages.", code="EMPTY_DOCUMENT", status_code=400)
            if page_count > 20:
                warnings.append(
                    f"PDF has {page_count} pages; only the first 20 pages were analyzed."
                )
            for page in pdf.pages[:20]:
                page_text = page.extract_text(layout=False) or ""
                page_texts.append(page_text)
                try:
                    tables = page.extract_tables() or []
                    table_count += len([t for t in tables if len(t) >= 2])
                except Exception:
                    pass
                try:
                    image_count += len(getattr(page, "images", []) or [])
                except Exception:
                    pass
                if _detect_multi_column(page):
                    multi_col_pages += 1
    except PDFPasswordIncorrect as exc:
        raise AppError(
            "This PDF is password-protected. Remove the password or paste your resume text manually.",
            code="PASSWORD_PROTECTED_PDF",
            status_code=422,
        ) from exc
    except AppError:
        raise
    except Exception as primary_exc:
        # Fallback to pypdf for PDFs pdfplumber struggles to decode.
        try:
            from pypdf import PdfReader
            from pypdf.errors import FileNotDecryptedError

            parser_used = "pypdf_fallback"
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted:
                raise AppError(
                    "This PDF is password-protected. Remove the password or paste your resume text manually.",
                    code="PASSWORD_PROTECTED_PDF",
                    status_code=422,
                )
            page_count = len(reader.pages)
            if page_count == 0:
                raise AppError("The uploaded PDF has no pages.", code="EMPTY_DOCUMENT", status_code=400)
            for page in reader.pages[:20]:
                page_texts.append(page.extract_text() or "")
            warnings.append(
                "Used fallback PDF parser; layout metrics such as table/column counts may be incomplete."
            )
            _ = FileNotDecryptedError
        except AppError:
            raise
        except Exception as fallback_exc:
            raise AppError(
                "Unable to parse the PDF file. It may be corrupted or use an unsupported encoding. Try pasting the text manually.",
                code="PDF_PARSE_ERROR",
                status_code=422,
                details={"reason": type(primary_exc).__name__},
            ) from fallback_exc

    raw_text = "\n\n".join(page_texts)
    cleaned = sanitize_text(raw_text, max_length=max_chars)
    chars_per_page = len(cleaned) / max(1, page_count)
    likely_scanned = len(cleaned) < 80 or (chars_per_page < 100 and image_count >= page_count)
    ocr_used = False

    if likely_scanned:
        if enable_ocr:
            ocr_text, ocr_used, ocr_note = _try_ocr_pdf(data)
            if ocr_used:
                cleaned = sanitize_text(ocr_text, max_length=max_chars)
                likely_scanned = len(cleaned) < 80
                parser_used = f"{parser_used}+ocr"
                warnings.append(
                    "PDF appeared to be scanned/image-based; extracted text via local OCR. Review extracted text carefully."
                )
            elif ocr_note:
                warnings.append(
                    f"This PDF appears to be scanned or image-based ({len(cleaned)} characters extracted). {ocr_note} Please paste your text manually for accurate results."
                )
        else:
            warnings.append(
                "This PDF appears to be scanned or image-based and OCR is disabled. Please paste your text manually."
            )

    if not cleaned:
        raise AppError(
            "No readable text could be extracted from this PDF. It may be a scanned image. Paste the text manually instead.",
            code="EMPTY_EXTRACTED_TEXT",
            status_code=422,
        )

    bad_glyph_count = len(NON_PRINTABLE_RE.findall(cleaned))
    if bad_glyph_count > 10:
        warnings.append(
            f"Detected {bad_glyph_count} unreadable or replacement glyph characters; font encoding may hinder ATS parsing."
        )

    words = cleaned.split()
    return ExtractedDocument(
        text=cleaned,
        file_type="pdf",
        page_count=page_count,
        word_count=len(words),
        char_count=len(cleaned),
        table_count=table_count,
        image_count=image_count,
        likely_multi_column=multi_col_pages >= 1,
        likely_scanned=likely_scanned,
        ocr_used=ocr_used,
        parser_used=parser_used,
        warnings=warnings,
        metadata={
            "multi_column_pages": multi_col_pages,
            "avg_chars_per_page": round(chars_per_page, 1),
            "replacement_glyphs": bad_glyph_count,
            "median_line_length": int(statistics.median([len(ln) for ln in cleaned.splitlines() if ln.strip()] or [0])),
        },
    )


def extract_from_docx(data: bytes, *, max_chars: int = 120000) -> ExtractedDocument:
    """Extract paragraphs, tables, headers, and layout cues from a DOCX buffer."""
    import zipfile

    try:
        from docx import Document
    except ImportError as exc:
        raise AppError(
            "DOCX parsing library is not available on this server.",
            code="PARSER_UNAVAILABLE",
            status_code=503,
        ) from exc

    warnings: list[str] = []
    image_count = 0
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            media_files = [n for n in archive.namelist() if n.startswith("word/media/")]
            image_count = len(media_files)
    except Exception:
        pass

    try:
        doc = Document(io.BytesIO(data))
    except Exception as exc:
        raise AppError(
            "Unable to parse the DOCX file. It may be corrupted or password-protected.",
            code="DOCX_PARSE_ERROR",
            status_code=422,
        ) from exc

    chunks: list[str] = []
    # Include header text gently (some resumes place contact info in Word headers).
    for section in doc.sections:
        header_lines = [p.text.strip() for p in section.header.paragraphs if p.text.strip()]
        if header_lines:
            chunks.extend(header_lines)
            warnings.append(
                "Contact or title text was found inside a document header; some older ATS parsers skip headers/footers."
            )
            break

    for para in doc.paragraphs:
        if para.text and para.text.strip():
            chunks.append(para.text.strip())

    table_count = len(doc.tables)
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip().replace("\n", " ") for cell in row.cells if cell.text.strip()]
            # Deduplicate merged cell repetition within the same row.
            deduped: list[str] = []
            for cell in cells:
                if not deduped or deduped[-1] != cell:
                    deduped.append(cell)
            if deduped:
                chunks.append(" | ".join(deduped))

    cleaned = sanitize_text("\n".join(chunks), max_length=max_chars)
    if not cleaned:
        raise AppError(
            "No readable text was found inside the DOCX file.",
            code="EMPTY_EXTRACTED_TEXT",
            status_code=422,
        )

    words = cleaned.split()
    est_pages = max(1, round(len(words) / 480))
    return ExtractedDocument(
        text=cleaned,
        file_type="docx",
        page_count=est_pages,
        word_count=len(words),
        char_count=len(cleaned),
        table_count=table_count,
        image_count=image_count,
        likely_multi_column=False,
        likely_scanned=False,
        ocr_used=False,
        parser_used="python-docx",
        warnings=warnings,
        metadata={"replacement_glyphs": len(NON_PRINTABLE_RE.findall(cleaned))},
    )


def extract_from_txt(data: bytes, *, max_chars: int = 120000) -> ExtractedDocument:
    """Decode plain text bytes reliably using UTF-8 or charset-normalizer."""
    try:
        raw_text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        detected = from_bytes(data).best()
        raw_text = str(detected) if detected is not None else data.decode("latin-1", errors="replace")

    cleaned = sanitize_text(raw_text, max_length=max_chars)
    if not cleaned:
        raise AppError("The uploaded TXT file contains no readable text.", code="EMPTY_EXTRACTED_TEXT", status_code=422)

    words = cleaned.split()
    return ExtractedDocument(
        text=cleaned,
        file_type="txt",
        page_count=max(1, round(len(words) / 480)),
        word_count=len(words),
        char_count=len(cleaned),
        parser_used="plain_text",
        metadata={"replacement_glyphs": len(NON_PRINTABLE_RE.findall(cleaned))},
    )


def extract_from_bytes(
    data: bytes,
    extension: str,
    *,
    enable_ocr: bool = True,
    max_chars: int = 120000,
) -> ExtractedDocument:
    """Dispatch extraction by validated file extension."""
    ext = extension.lower()
    if ext == ".pdf":
        return extract_from_pdf(data, enable_ocr=enable_ocr, max_chars=max_chars)
    if ext == ".docx":
        return extract_from_docx(data, max_chars=max_chars)
    if ext == ".txt":
        return extract_from_txt(data, max_chars=max_chars)
    raise AppError(f"Unsupported extension '{ext}'.", code="UNSUPPORTED_FILE_TYPE", status_code=415)


def extract_from_raw_text(text: str, *, max_chars: int = 120000) -> ExtractedDocument:
    """Wrap pasted text into an ExtractedDocument."""
    cleaned = sanitize_text(text, max_length=max_chars)
    if not cleaned:
        raise AppError("Provided text is empty.", code="EMPTY_TEXT", status_code=400)
    words = cleaned.split()
    return ExtractedDocument(
        text=cleaned,
        file_type="text",
        page_count=max(1, round(len(words) / 480)),
        word_count=len(words),
        char_count=len(cleaned),
        parser_used="direct_text",
        metadata={"replacement_glyphs": len(NON_PRINTABLE_RE.findall(cleaned))},
    )
