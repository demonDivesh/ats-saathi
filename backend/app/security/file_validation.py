"""Secure uploaded file validation with extension, size, magic-byte, and zip-bomb checks."""

import io
import zipfile
from pathlib import Path

from fastapi import UploadFile

from app.core.errors import AppError
from app.security.sanitizer import sanitize_filename

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_DOCX_UNCOMPRESSED_BYTES = 25 * 1024 * 1024
MAX_DOCX_ENTRIES = 250


def validate_upload_metadata(filename: str | None) -> tuple[str, str]:
    """Return sanitized filename and lowercased allowed extension."""
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise AppError(
            f"Unsupported file type '{ext or 'unknown'}'. Upload a PDF, DOCX, or TXT file.",
            code="UNSUPPORTED_FILE_TYPE",
            status_code=415,
            details={"allowed_extensions": sorted(ALLOWED_EXTENSIONS)},
        )
    return safe_name, ext


def validate_file_content(data: bytes, extension: str, max_bytes: int) -> None:
    """Validate file size, emptiness, magic bytes, and archive safety."""
    if not data:
        raise AppError(
            "The uploaded file is empty.",
            code="EMPTY_FILE",
            status_code=400,
        )
    if len(data) > max_bytes:
        raise AppError(
            f"File exceeds the maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
            code="FILE_TOO_LARGE",
            status_code=413,
        )

    if extension == ".pdf":
        # PDF header can appear within the first 1024 bytes per spec.
        if b"%PDF-" not in data[:1024]:
            raise AppError(
                "The file has a .pdf extension but does not appear to be a valid PDF document.",
                code="INVALID_PDF",
                status_code=400,
            )
    elif extension == ".docx":
        if not data[:4] == b"PK\x03\x04":
            raise AppError(
                "The file has a .docx extension but does not appear to be a valid DOCX document.",
                code="INVALID_DOCX",
                status_code=400,
            )
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                infos = archive.infolist()
                if len(infos) > MAX_DOCX_ENTRIES:
                    raise AppError(
                        "DOCX archive contains too many entries and was rejected for safety.",
                        code="UNSAFE_DOCX",
                        status_code=400,
                    )
                total_uncompressed = sum(info.file_size for info in infos)
                if total_uncompressed > MAX_DOCX_UNCOMPRESSED_BYTES:
                    raise AppError(
                        "DOCX uncompressed content exceeds safety limits.",
                        code="UNSAFE_DOCX",
                        status_code=400,
                    )
                names = {info.filename for info in infos}
                if "word/document.xml" not in names:
                    raise AppError(
                        "Archive is not a standard Word (.docx) document.",
                        code="INVALID_DOCX",
                        status_code=400,
                    )
        except zipfile.BadZipFile as exc:
            raise AppError(
                "The DOCX file is corrupted or unreadable.",
                code="INVALID_DOCX",
                status_code=400,
            ) from exc
    elif extension == ".txt":
        # Reject obvious binary payloads masquerading as TXT.
        if b"\x00" in data[:4096]:
            raise AppError(
                "The TXT file appears to contain binary data rather than plain text.",
                code="INVALID_TXT",
                status_code=400,
            )


async def read_validated_upload(upload: UploadFile, max_bytes: int) -> tuple[str, str, bytes]:
    """Read uploaded bytes safely up to max_bytes + 1 and validate type/content."""
    safe_name, ext = validate_upload_metadata(upload.filename)
    chunks: list[bytes] = []
    total = 0
    chunk_size = 64 * 1024
    while True:
        chunk = await upload.read(chunk_size)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise AppError(
                f"File exceeds the maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
                code="FILE_TOO_LARGE",
                status_code=413,
            )
        chunks.append(chunk)
    data = b"".join(chunks)
    validate_file_content(data, ext, max_bytes)
    return safe_name, ext, data
