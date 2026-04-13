"""Rule-based resume quality and chronology checks."""

from datetime import date

from app.domain.entities import Finding, StructuredResumeData


class RuleBasedFindingsEvaluator:
    """Rule-engine adapter that returns typed findings."""

    def evaluate(self, data: StructuredResumeData) -> list[Finding]:
        """Inspect extracted data and return typed findings."""

        return [
            Finding.from_dict(item)
            for item in run_checks(data.to_internal_dict())
        ]


def run_checks(data: dict):
    """Inspect extracted resume data and return a list of findings."""

    # Start with an empty findings list and add issues as we detect them.
    findings = []

    # Rule 1: Email is one of the minimum required contact fields.
    if not data.get("email"):
        findings.append({
            "issue": "Missing email",
            "severity": "HIGH",
            "category": "contact",
        })

    # Rule 2: Phone number is also expected for recruiter contact.
    if not data.get("phone"):
        findings.append({
            "issue": "Missing phone number",
            "severity": "HIGH",
            "category": "contact",
        })

    # Rule 3: LinkedIn is helpful but not always mandatory, so keep it low severity.
    if not data.get("linkedin"):
        findings.append({
            "issue": "Missing LinkedIn profile",
            "severity": "LOW",
            "category": "contact",
        })

    # Rule 4: Experience should be present and should not be unrealistically low.
    exp = data.get("experience_years")
    if exp is None:
        findings.append({
            "issue": "Experience not clearly mentioned",
            "severity": "MEDIUM",
            "category": "experience",
        })
    elif exp < 1:
        findings.append({
            "issue": "Very low experience",
            "severity": "MEDIUM",
            "category": "experience",
        })

    # Rule 5: If an email was extracted, make sure it at least contains '@'.
    email = data.get("email")
    if email and "@" not in email:
        findings.append({
            "issue": "Invalid email format",
            "severity": "HIGH",
            "category": "contact",
        })

    # Rule 6: A resume should usually contain at least some skills.
    if not data.get("skills"):
        findings.append({
            "issue": "Skills section not clearly detected",
            "severity": "MEDIUM",
            "category": "content",
        })

    # Rule 7: Education is expected for first-pass recruiting review.
    if not data.get("education"):
        findings.append({
            "issue": "Education details not clearly detected",
            "severity": "MEDIUM",
            "category": "content",
        })

    # Rule 8: Work history should be present for most experienced candidates.
    work_history = data.get("work_history") or []
    work_entries = data.get("work_experience_entries") or []
    if not work_history and not work_entries:
        findings.append({
            "issue": "Work history not clearly detected",
            "severity": "HIGH",
            "category": "content",
        })

    # Rule 9+: Run chronology checks against structured work entries.
    findings.extend(_run_timeline_checks(work_entries, work_history))
    findings.extend(_run_project_checks(
        data.get("project_entries") or [],
        data.get("projects") or [],
    ))

    # Return every rule violation so downstream services can score and display them.
    return findings


def _run_timeline_checks(entries: list[dict], work_history: list[str] | None = None):
    """Inspect dated work entries for chronology issues."""

    findings = []
    work_history = work_history or []

    # Without structured dated entries, chronology cannot be verified.
    if not entries:
        if work_history:
            findings.append({
                "issue": "Work experience was detected, but timeline dates could not be structured clearly",
                "severity": "LOW",
                "category": "timeline",
            })
            return findings

        findings.append({
            "issue": "Work timeline could not be verified from the extracted experience section",
            "severity": "MEDIUM",
            "category": "timeline",
        })
        return findings

    # Sort entries from newest start date to oldest start date for pairwise comparison.
    sortable_entries = [
        entry for entry in entries
        if entry.get("sort_start") and entry.get("sort_end")
    ]
    sortable_entries.sort(key=lambda item: item["sort_start"], reverse=True)

    today = date.today()
    current_marker = (today.year, today.month)

    for entry in sortable_entries:
        start_value = entry["sort_start"]
        end_value = entry["sort_end"]

        # Flag impossible date ordering such as end before start.
        if end_value < start_value:
            findings.append({
                "issue": f"End date appears earlier than start date for '{entry['title']}'",
                "severity": "HIGH",
                "category": "timeline",
            })

        # Flag future-dated entries because they often indicate parsing or resume errors.
        if start_value > current_marker or end_value > current_marker:
            findings.append({
                "issue": f"Future date detected in '{entry['title']}'",
                "severity": "MEDIUM",
                "category": "timeline",
            })

    # Compare adjacent entries to detect overlaps and large unexplained gaps.
    for newer_entry, older_entry in zip(sortable_entries, sortable_entries[1:]):
        newer_start = newer_entry["sort_start"]
        older_end = older_entry["sort_end"]

        # If the older role ends after the newer role begins, the dates overlap.
        if older_end > newer_start:
            findings.append({
                "issue": f"Possible overlapping employment dates between '{newer_entry['title']}' and '{older_entry['title']}'",
                "severity": "MEDIUM",
                "category": "timeline",
            })
            continue

        # Measure the month gap between adjacent roles.
        month_gap = _month_difference(older_end, newer_start) - 1
        if month_gap >= 6:
            findings.append({
                "issue": f"Possible employment gap of about {month_gap} months before '{newer_entry['title']}'",
                "severity": "LOW",
                "category": "timeline",
            })

    return findings


def _month_difference(start_value, end_value):
    """Return the month distance between two sortable (year, month) tuples."""

    start_year, start_month = start_value
    end_year, end_month = end_value
    return (end_year - start_year) * 12 + (end_month - start_month)


def _run_project_checks(entries: list[dict], projects: list[str] | None = None):
    """Inspect structured project data for clarity gaps."""

    findings = []

    for entry in entries:
        title = entry.get("title") or "Unnamed project"
        if entry.get("raw_date_range") and not entry.get("sort_start"):
            findings.append({
                "issue": f"Project dates are not clearly structured for '{title}'",
                "severity": "LOW",
                "category": "projects",
            })

    return findings
