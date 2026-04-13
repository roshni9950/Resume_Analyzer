"""Typed domain models for the resume-analysis workflow."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


Severity = Literal["HIGH", "MEDIUM", "LOW"]
ConfidenceLevel = Literal["HIGH", "MEDIUM", "LOW"]
SortableDate = tuple[int, int]


@dataclass(slots=True)
class ResumeEntry:
    """Structured work or project entry extracted from a resume."""

    entry_type: str
    title: str | None = None
    organization: str | None = None
    raw_header: str | None = None
    raw_date_range: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    is_current: bool = False
    duration_months: int | None = None
    highlights: list[str] = field(default_factory=list)
    sort_start: SortableDate | None = None
    sort_end: SortableDate | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ResumeEntry":
        """Create a domain entry from the legacy service dictionary shape."""

        return cls(
            entry_type=data.get("entry_type", ""),
            title=data.get("title"),
            organization=data.get("organization"),
            raw_header=data.get("raw_header"),
            raw_date_range=data.get("raw_date_range"),
            start_date=data.get("start_date"),
            end_date=data.get("end_date"),
            is_current=bool(data.get("is_current", False)),
            duration_months=data.get("duration_months"),
            highlights=list(data.get("highlights", [])),
            sort_start=data.get("sort_start"),
            sort_end=data.get("sort_end"),
        )

    def to_internal_dict(self) -> dict[str, Any]:
        """Return the full shape needed by internal rule and AI services."""

        return {
            "entry_type": self.entry_type,
            "title": self.title,
            "organization": self.organization,
            "raw_header": self.raw_header,
            "raw_date_range": self.raw_date_range,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "is_current": self.is_current,
            "duration_months": self.duration_months,
            "highlights": list(self.highlights),
            "sort_start": self.sort_start,
            "sort_end": self.sort_end,
        }

    def to_report_dict(self) -> dict[str, Any]:
        """Return the public payload shape exposed by the API."""

        return {
            "entry_type": self.entry_type,
            "title": self.title,
            "organization": self.organization,
            "raw_header": self.raw_header,
            "raw_date_range": self.raw_date_range,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "is_current": self.is_current,
            "duration_months": self.duration_months,
            "highlights": list(self.highlights),
        }


@dataclass(slots=True)
class StructuredResumeData:
    """Normalized resume data shared across downstream pipeline stages."""

    name: str | None = None
    email: str | None = None
    phone: str | None = None
    linkedin: str | None = None
    experience_years: int | None = None
    skills: list[str] = field(default_factory=list)
    education: list[str] = field(default_factory=list)
    work_history: list[str] = field(default_factory=list)
    work_experience_entries: list[ResumeEntry] = field(default_factory=list)
    projects: list[str] = field(default_factory=list)
    project_entries: list[ResumeEntry] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "StructuredResumeData":
        """Create the typed model from the existing extractor output."""

        return cls(
            name=data.get("name"),
            email=data.get("email"),
            phone=data.get("phone"),
            linkedin=data.get("linkedin"),
            experience_years=data.get("experience_years"),
            skills=list(data.get("skills", [])),
            education=list(data.get("education", [])),
            work_history=list(data.get("work_history", [])),
            work_experience_entries=[
                ResumeEntry.from_dict(entry)
                for entry in data.get("work_experience_entries", [])
            ],
            projects=list(data.get("projects", [])),
            project_entries=[
                ResumeEntry.from_dict(entry)
                for entry in data.get("project_entries", [])
            ],
        )

    def to_internal_dict(self) -> dict[str, Any]:
        """Return the legacy dictionary shape for existing implementations."""

        return {
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "linkedin": self.linkedin,
            "experience_years": self.experience_years,
            "skills": list(self.skills),
            "education": list(self.education),
            "work_history": list(self.work_history),
            "work_experience_entries": [
                entry.to_internal_dict() for entry in self.work_experience_entries
            ],
            "projects": list(self.projects),
            "project_entries": [
                entry.to_internal_dict() for entry in self.project_entries
            ],
        }

    def to_candidate_summary_dict(self) -> dict[str, Any]:
        """Return the summary section for the API report."""

        return {
            "name": self.name,
            "experience_years": self.experience_years,
            "email": self.email,
            "phone": self.phone,
            "linkedin": self.linkedin,
        }

    def to_structured_details_dict(self) -> dict[str, Any]:
        """Return the detail section for the API report."""

        return {
            "skills": list(self.skills),
            "education": list(self.education),
            "work_history": list(self.work_history),
            "work_experience_entries": [
                entry.to_report_dict() for entry in self.work_experience_entries
            ],
            "projects": list(self.projects),
            "project_entries": [
                entry.to_report_dict() for entry in self.project_entries
            ],
        }


@dataclass(slots=True)
class Finding:
    """One issue found during rule-based validation."""

    issue: str
    severity: Severity
    category: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Finding":
        """Create a typed finding from the legacy rule-engine output."""

        return cls(
            issue=data.get("issue", ""),
            severity=data.get("severity", "LOW"),
            category=data.get("category"),
        )

    def to_dict(self) -> dict[str, Any]:
        """Return the public payload for the API report."""

        return {
            "issue": self.issue,
            "severity": self.severity,
            "category": self.category,
        }


@dataclass(slots=True)
class AiInsights:
    """AI-generated or rule-based enrichment returned by the pipeline."""

    summary: str | None = None
    questions: list[str] = field(default_factory=list)
    source: str | None = None
    warnings: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AiInsights":
        """Create the typed AI payload from the existing service shape."""

        return cls(
            summary=data.get("summary"),
            questions=list(data.get("questions", [])),
            source=data.get("source"),
            warnings=list(data.get("warnings", [])),
        )


@dataclass(slots=True)
class ResumeAnalysisReport:
    """Final recruiter-facing report payload."""

    structured_data: StructuredResumeData
    findings: list[Finding]
    confidence: ConfidenceLevel
    ai_insights: AiInsights = field(default_factory=AiInsights)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert the report into the API response shape."""

        return {
            "candidate_summary": self.structured_data.to_candidate_summary_dict(),
            "structured_details": self.structured_data.to_structured_details_dict(),
            "findings": [finding.to_dict() for finding in self.findings],
            "confidence": self.confidence,
            "ai_summary": self.ai_insights.summary,
            "ai_questions": list(self.ai_insights.questions),
            "warnings": list(self.warnings),
            "processing_metadata": {
                "ai_source": self.ai_insights.source,
                "partial_report": bool(self.warnings),
            },
        }


@dataclass(slots=True)
class ResumeAnalysisResponse:
    """Application-service response returned to the API layer."""

    message: str
    file_path: str
    report: ResumeAnalysisReport

    def to_dict(self) -> dict[str, Any]:
        """Convert the response into the API response shape."""

        return {
            "message": self.message,
            "file_path": self.file_path,
            "report": self.report.to_dict(),
        }
