"""Extract plain text from uploaded contract files (.pdf or .txt)."""

import io

from pypdf import PdfReader

SUPPORTED_EXTENSIONS = {".pdf", ".txt"}


class UnsupportedFileType(ValueError):
    pass


def extract_text(filename: str, data: bytes) -> str:
    name = filename.lower()
    if name.endswith(".txt"):
        return data.decode("utf-8", errors="replace")
    if name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(pages)
    raise UnsupportedFileType(
        f"Unsupported file type for {filename!r}; expected .pdf or .txt"
    )
