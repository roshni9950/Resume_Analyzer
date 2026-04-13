"""Resume parsing helpers for PDF, DOCX, and TXT files."""

from pathlib import Path

import docx
import pdfplumber


class ResumeParseError(ValueError):
    """Raised when a supported file cannot be converted into usable text."""


class DefaultResumeParser:
    """Default parser implementation that delegates by file extension."""

    def parse(self, file_path: str) -> str:
        """Read a stored resume file and return normalized raw text."""

        return parse_resume(file_path)


def parse_resume(file_path: str):
    """Read a resume file and return normalized raw text."""

    # Normalize the path and inspect the extension once.
    path = Path(file_path)
    extension = path.suffix.lower()

    # Route the file to the correct parser based on extension.
    if extension == ".pdf":
        raw_text = parse_pdf(path)
    elif extension == ".docx":
        raw_text = parse_docx(path)
    elif extension == ".txt":
        raw_text = parse_txt(path)
    else:
        raise ResumeParseError(f"Unsupported file format: {extension}")

    # Reject resumes that technically parsed but did not produce useful text.
    cleaned_text = raw_text.strip()
    if not cleaned_text:
        raise ResumeParseError(
            "Text could not be extracted from the uploaded resume. Please upload a clearer PDF, DOCX, or TXT file."
        )

    return cleaned_text


def parse_pdf(file_path: Path):
    """Extract text from every page in a PDF resume."""

    text_chunks = []

    try:
        # Read each PDF page and append any detected text.
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text_chunks.append(page.extract_text() or "")
    except Exception as exc:
        raise ResumeParseError(
            "The PDF resume could not be parsed. Please check whether the file is readable and contains selectable text."
        ) from exc

    return "\n".join(text_chunks)


def parse_docx(file_path: Path):
    """Extract text from paragraph blocks in a DOCX resume."""

    try:
        # DOCX files expose paragraph text directly through python-docx.
        document = docx.Document(file_path)
    except Exception as exc:
        raise ResumeParseError(
            "The DOCX resume could not be parsed. Please check whether the file is valid and not corrupted."
        ) from exc

    return "\n".join(paragraph.text for paragraph in document.paragraphs)


def parse_txt(file_path: Path):
    """Read a plain-text resume file."""

    try:
        # Use UTF-8 first and ignore undecodable characters rather than crashing.
        return file_path.read_text(encoding="utf-8", errors="ignore")
    except Exception as exc:
        raise ResumeParseError(
            "The TXT resume could not be read. Please check whether the file is valid text."
        ) from exc
