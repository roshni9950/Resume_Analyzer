"""Shared text-normalization helpers for resume-oriented services."""

from __future__ import annotations

import re
from typing import Callable


SECTION_HEADINGS = {
    "OBJECTIVE",
    "SUMMARY",
    "PROFESSIONAL SUMMARY",
    "PROFILE",
    "SKILLS",
    "EXPERIENCE",
    "WORK EXPERIENCE",
    "EDUCATION",
    "PROJECTS",
    "CERTIFICATIONS",
    "ACHIEVEMENTS",
}

SECTION_HEADING_ALIASES = {
    "CORE SKILLS": "SKILLS",
    "TECHNICAL SKILLS": "SKILLS",
    "KEY SKILLS": "SKILLS",
    "AI SKILLS": "SKILLS",
    "PROJECT": "PROJECTS",
    "PROFESSIONAL EXPERIENCE": "EXPERIENCE",
    "EMPLOYMENT HISTORY": "EXPERIENCE",
    "CAREER HISTORY": "EXPERIENCE",
    "ACADEMIC BACKGROUND": "EDUCATION",
}

BULLET_PREFIX_PATTERN = r"^(?:[-*\u2022\u25AA\u25CF\u25A0\u25C6\u25BA]+)\s*"


def normalize_resume_text(text: str) -> str:
    """Normalize parser output before extraction and AI enrichment."""

    text = text.replace("\ufeff", "").replace("\r", "\n")
    text = re.sub(r"([A-Za-z][A-Za-z &/]{2,})(?:-){4,}", r"\n\1\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()


def clean_content_line(line: str) -> str:
    """Remove bullet symbols and normalize whitespace for one line."""

    cleaned = re.sub(BULLET_PREFIX_PATTERN, "", line).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned


def resolve_section_heading(line: str) -> str | None:
    """Map a raw heading line to a canonical section name when supported."""

    heading = line.upper()
    if heading in SECTION_HEADINGS:
        return heading

    return SECTION_HEADING_ALIASES.get(heading)


def split_resume_sections(
    text: str,
    is_new_entry: Callable[[str, str], bool],
) -> dict[str, list[str]]:
    """Group normalized resume lines under logical section headings."""

    sections = {"HEADER": []}
    current_section = "HEADER"

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        normalized_line = re.sub(r"[:\-]+$", "", line).strip()
        heading = resolve_section_heading(normalized_line)

        if heading:
            current_section = heading
            sections.setdefault(current_section, [])
            continue

        cleaned_line = clean_content_line(normalized_line)
        if not cleaned_line:
            continue

        section_lines = sections.setdefault(current_section, [])
        if section_lines and current_section != "HEADER" and not is_new_entry(
            current_section,
            normalized_line,
        ):
            section_lines[-1] = f"{section_lines[-1]} {cleaned_line}".strip()
            continue

        section_lines.append(cleaned_line)

    return sections
