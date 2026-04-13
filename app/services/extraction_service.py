"""Heuristic extraction of structured fields from parsed resume text."""

import calendar
import re
from datetime import date

from app.domain.entities import StructuredResumeData
from app.services.resume_text_service import (
    BULLET_PREFIX_PATTERN,
    clean_content_line,
    normalize_resume_text,
    split_resume_sections,
)

# Match date ranges such as "10/2022 - Present" or "Jan 2022 - Jun 2023".
DATE_RANGE_PATTERN = re.compile(
    r"(?P<range>"
    r"(?P<start>(?:\d{1,2}/\d{4})|(?:[A-Za-z]{3,9}\s+\d{4}))"
    r"\s*[-–]\s*"
    r"(?P<end>(?:present|current|now|till date|till now)|(?:\d{1,2}/\d{4})|(?:[A-Za-z]{3,9}\s+\d{4}))"
    r")",
    flags=re.IGNORECASE,
)

# Match a single month/year token when we only have one dated event.
SINGLE_DATE_PATTERN = re.compile(
    r"\b(?P<value>(?:\d{1,2}/\d{4})|(?:[A-Za-z]{3,9}\s+\d{4}))\b",
    flags=re.IGNORECASE,
)

# Support common month names while converting free-text dates into sortable values.
MONTH_NAME_MAP = {
    month.lower(): index
    for index, month in enumerate(calendar.month_name)
    if month
}
MONTH_NAME_MAP.update({
    month.lower(): index
    for index, month in enumerate(calendar.month_abbr)
    if month
})
MONTH_NAME_MAP["sept"] = 9


class RegexResumeExtractor:
    """Regex- and heuristic-based extractor implementation."""

    def extract(self, text: str) -> StructuredResumeData:
        """Extract structured candidate data from raw resume text."""

        return StructuredResumeData.from_dict(extract_info(text))


def extract_info(text: str):
    """Extract the core structured fields used by the resume analyzer."""

    # Normalize the raw parser output once so every extractor works on cleaner text.
    normalized_text = normalize_resume_text(text)

    # Split the cleaned text into sections such as SKILLS, EXPERIENCE, and EDUCATION.
    sections = split_resume_sections(normalized_text, _is_new_entry)

    # Convert the experience section into structured entries with parsed dates.
    work_experience_entries = extract_work_experience_entries(sections)
    project_entries = extract_project_entries(sections)

    # Return a single structured object so downstream services do not need to re-parse text.
    return {
        "name": extract_name(normalized_text),
        "email": extract_email(normalized_text),
        "phone": extract_phone(normalized_text),
        "linkedin": extract_linkedin(normalized_text),
        "experience_years": extract_experience(normalized_text),
        "skills": extract_skills(sections),
        "education": extract_education(sections),
        "work_history": extract_work_history(sections),
        "work_experience_entries": work_experience_entries,
        "projects": extract_projects(sections, project_entries),
        "project_entries": project_entries,
    }


def extract_name(text: str):
    """Guess the candidate name from the first few lines of the resume."""

    # Most resumes place the candidate name near the top.
    lines = text.split("\n")

    for line in lines[:5]:
        candidate_line = line.replace("\ufeff", "").strip()
        if not candidate_line:
            continue

        # Skip lines that clearly look like contact info or links.
        if re.search(r"[@0-9]|https?://|linkedin\.com", candidate_line, flags=re.IGNORECASE):
            continue

        words = candidate_line.split()

        # A typical name line is short and title-cased.
        if 2 <= len(words) <= 4 and all(word[:1].isupper() for word in words[:2]):
            return " ".join(words[:3]) if len(words) == 3 else " ".join(words[:2])

    return None


def extract_email(text: str):
    """Extract the first email-like token from resume text."""

    match = re.search(r"\b\S+@\S+\b", text)
    return match.group(0) if match else None


def extract_phone(text: str):
    """Extract a likely phone number from resume text."""

    match = re.search(r"(\+?\d{1,3}[- ]?)?\d{10}\b", text)
    return match.group(0) if match else None


def extract_linkedin(text: str):
    """Extract the candidate's LinkedIn profile URL if present."""

    match = re.search(r"(https?://)?(www\.)?linkedin\.com/[^\s]+", text, flags=re.IGNORECASE)
    return match.group(0) if match else None


def extract_experience(text: str):
    """Extract a simple 'N years' total experience value."""

    match = re.search(r"(\d+(?:\.\d+)?)\+?\s+years?", text.lower())
    if not match:
        return None

    # Keep the API payload integer-based but handle inputs like "3.5+ years" correctly.
    return int(float(match.group(1)))


def extract_skills(sections: dict):
    """Extract technology and skill keywords from the SKILLS section."""

    skill_items = []

    # Work with the explicit SKILLS section when it exists.
    skill_lines = list(sections.get("SKILLS", []))

    # Simple TXT resumes sometimes keep "Skills:" in the header instead of a separate section.
    for line in sections.get("HEADER", []):
        if line.lower().startswith("skills:"):
            skill_lines.append(line)

    for line in skill_lines:
        skill_items.extend(_extract_skill_values(line))

    return _unique_items(skill_items, limit=20)


def extract_education(sections: dict):
    """Return the education lines as a compact list."""

    # Education entries are already grouped into readable lines by the section splitter.
    return sections.get("EDUCATION", [])[:5]


def extract_work_history(sections: dict):
    """Return the main work-experience lines for the report layer."""

    # Support both EXPERIENCE and WORK EXPERIENCE headings.
    lines = sections.get("EXPERIENCE", []) + sections.get("WORK EXPERIENCE", [])
    return lines[:12]


def extract_work_experience_entries(sections: dict):
    """Parse structured work experience entries from the experience section."""

    # Combine both supported work section headings into one source list.
    lines = sections.get("EXPERIENCE", []) + sections.get("WORK EXPERIENCE", [])
    return _extract_structured_entries(lines, entry_type="work")


def extract_projects(sections: dict, project_entries: list[dict] | None = None):
    """Return the most visible project lines from the PROJECTS section."""

    project_entries = project_entries or []
    if project_entries:
        return [
            entry.get("title") or entry.get("raw_header")
            for entry in project_entries
            if entry.get("title") or entry.get("raw_header")
        ][:10]

    return sections.get("PROJECTS", [])[:10]


def extract_project_entries(sections: dict):
    """Parse project entries so the frontend can render them more cleanly."""

    return _extract_structured_entries(sections.get("PROJECTS", []), entry_type="project")


def _extract_structured_entries(lines: list[str], entry_type: str):
    """Convert dated section lines into structured entries with highlights."""

    entries = []
    current_entry = None

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        date_details = _extract_date_details(line)

        # A line with a date range is treated as the start of a new entry.
        if date_details["raw_date_range"] and _looks_like_entry_heading(line, date_details):
            if current_entry:
                entries.append(current_entry)

            current_entry = _build_entry(line, date_details, entry_type)
            continue

        # Without a current entry, skip loose bullet lines.
        if not current_entry:
            continue

        # Attach the remaining lines as descriptive highlights under the current entry.
        current_entry["highlights"].append(line)

    if current_entry:
        entries.append(current_entry)

    return entries


def _looks_like_entry_heading(line: str, date_details: dict):
    """Return True when a dated line looks like an actual work/project heading."""

    if DATE_RANGE_PATTERN.search(line):
        return True

    lowered = line.strip().lower()
    action_prefixes = (
        "promoted ",
        "led ",
        "designed ",
        "owned ",
        "developed ",
        "implemented ",
        "built ",
        "supported ",
        "gained ",
        "dedicated ",
        "improved ",
        "optimized ",
    )
    if lowered.startswith(action_prefixes):
        return False

    if ";" in line or line.endswith("."):
        return False

    if "|" in line or "/" in line:
        return True

    return len(line.split()) <= 8


def _build_entry(line: str, date_details: dict, entry_type: str):
    """Build a structured work/project entry from a dated heading line."""

    header_without_dates = line.replace(date_details["raw_date_range"], "").strip(" |-–")
    header_parts = [part.strip() for part in re.split(r"\||/", header_without_dates) if part.strip()]

    # Use the first segment as the role/title and the second as company/context when available.
    title = header_parts[0] if header_parts else header_without_dates
    organization = header_parts[1] if len(header_parts) > 1 else None

    return {
        "entry_type": entry_type,
        "title": title,
        "organization": organization,
        "raw_header": line,
        "raw_date_range": date_details["raw_date_range"],
        "start_date": date_details["start_date"],
        "end_date": date_details["end_date"],
        "is_current": date_details["is_current"],
        "sort_start": date_details["sort_start"],
        "sort_end": date_details["sort_end"],
        "duration_months": _calculate_duration_months(
            date_details["sort_start"],
            date_details["sort_end"],
        ),
        "highlights": [],
    }


def _extract_date_details(line: str):
    """Extract normalized date information from an entry heading line."""

    range_match = DATE_RANGE_PATTERN.search(line)
    if range_match:
        start_raw = range_match.group("start")
        end_raw = range_match.group("end")
        start_sort = _parse_sortable_date(start_raw)
        end_sort = _parse_sortable_date(end_raw)

        return {
            "raw_date_range": range_match.group("range"),
            "start_date": _format_sortable_date(start_sort),
            "end_date": _format_sortable_date(end_sort) if end_sort else None,
            "is_current": _is_present_token(end_raw),
            "sort_start": start_sort,
            "sort_end": end_sort,
        }

    # Some one-off dated items only contain one month/year token.
    single_match = SINGLE_DATE_PATTERN.search(line)
    if single_match:
        single_sort = _parse_sortable_date(single_match.group("value"))
        return {
            "raw_date_range": single_match.group("value"),
            "start_date": _format_sortable_date(single_sort),
            "end_date": _format_sortable_date(single_sort),
            "is_current": False,
            "sort_start": single_sort,
            "sort_end": single_sort,
        }

    return {
        "raw_date_range": None,
        "start_date": None,
        "end_date": None,
        "is_current": False,
        "sort_start": None,
        "sort_end": None,
    }


def _parse_sortable_date(value: str | None):
    """Convert a month/year token into a sortable integer tuple."""

    if not value:
        return None

    normalized_value = value.strip().lower()

    # Treat "present/current" as the current month so timeline checks still work.
    if _is_present_token(normalized_value):
        today = date.today()
        return (today.year, today.month)

    if "/" in normalized_value:
        month_text, year_text = normalized_value.split("/", 1)
        return (int(year_text), int(month_text))

    parts = normalized_value.split()
    if len(parts) == 2 and parts[0] in MONTH_NAME_MAP:
        return (int(parts[1]), MONTH_NAME_MAP[parts[0]])

    return None


def _format_sortable_date(value):
    """Convert an internal sortable date tuple into YYYY-MM text."""

    if not value:
        return None

    year, month = value
    return f"{year:04d}-{month:02d}"


def _calculate_duration_months(start_value, end_value):
    """Calculate an approximate duration in months for one entry."""

    if not start_value or not end_value:
        return None

    start_year, start_month = start_value
    end_year, end_month = end_value
    return (end_year - start_year) * 12 + (end_month - start_month) + 1


def _is_present_token(value: str | None):
    """Return True when the date token means the role is still current."""

    if not value:
        return False

    return value.strip().lower() in {"present", "current", "now", "till date", "till now"}


def _normalize_text(text: str):
    """Normalize parser output before section detection and extraction."""

    return normalize_resume_text(text)


def _split_sections(text: str):
    """Group normalized resume lines under logical section headings."""

    return split_resume_sections(text, _is_new_entry)


def _clean_content_line(line: str):
    """Remove bullet symbols and normalize whitespace for one line."""

    return clean_content_line(line)


def _is_new_entry(section: str, line: str):
    """Decide whether a line starts a new section item."""

    # Bullet-prefixed lines usually represent new list entries.
    if re.match(BULLET_PREFIX_PATTERN, line):
        return True

    # Skills lines with a category label should remain independent entries.
    if section == "SKILLS" and ":" in line:
        return True

    # Experience/project headers usually contain dates or pipe separators.
    if section in {"EXPERIENCE", "WORK EXPERIENCE", "PROJECTS"} and DATE_RANGE_PATTERN.search(line):
        return True

    if section in {"EXPERIENCE", "WORK EXPERIENCE", "PROJECTS"} and "|" in line:
        return True

    return False


def _split_list_items(value: str):
    """Split comma-separated skill values into clean tokens."""

    normalized_value = value.replace(" and ", ", ")
    items = [item.strip(" .") for item in normalized_value.split(",")]
    return [item for item in items if len(item) > 1]


def _extract_skill_values(line: str):
    """Expand one skills line into normalized individual skills."""

    items = []
    for segment in line.split("|"):
        normalized_segment = segment.strip()
        if not normalized_segment:
            continue

        if ":" in normalized_segment:
            _, value = normalized_segment.split(":", 1)
        else:
            value = normalized_segment

        items.extend(_split_list_items(value))

    return items


def _unique_items(items: list[str], limit: int):
    """Return the first unique non-empty items up to the requested limit."""

    unique = []
    seen = set()

    for item in items:
        normalized_item = item.strip()
        if not normalized_item:
            continue

        key = normalized_item.lower()
        if key in seen:
            continue

        seen.add(key)
        unique.append(normalized_item)

        if len(unique) == limit:
            break

    return unique
