"""Pydantic response models for the resume analyzer API."""

from typing import Literal

from pydantic import BaseModel, Field


class CandidateSummaryModel(BaseModel):
    """Primary candidate details shown at the top of the report."""

    name: str | None = None
    experience_years: int | None = None
    email: str | None = None
    phone: str | None = None
    linkedin: str | None = None


class WorkEntryModel(BaseModel):
    """Structured dated work/project entry extracted from the resume."""

    entry_type: str
    title: str | None = None
    organization: str | None = None
    raw_header: str | None = None
    raw_date_range: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    is_current: bool = False
    duration_months: int | None = None
    highlights: list[str] = Field(default_factory=list)


class StructuredDetailsModel(BaseModel):
    """Richer extracted resume sections used by the frontend report view."""

    skills: list[str] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    work_history: list[str] = Field(default_factory=list)
    work_experience_entries: list[WorkEntryModel] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    project_entries: list[WorkEntryModel] = Field(default_factory=list)


class FindingModel(BaseModel):
    """One rule-engine finding shown to the recruiter."""

    issue: str
    severity: Literal["HIGH", "MEDIUM", "LOW"]
    category: str | None = None


class ProcessingMetadataModel(BaseModel):
    """Execution metadata useful for UI labeling and debugging."""

    ai_source: str | None = None
    partial_report: bool = False


class ReportModel(BaseModel):
    """Complete recruiter-facing report payload."""

    candidate_summary: CandidateSummaryModel
    structured_details: StructuredDetailsModel
    findings: list[FindingModel] = Field(default_factory=list)
    confidence: Literal["HIGH", "MEDIUM", "LOW"]
    ai_summary: str | None = None
    ai_questions: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    processing_metadata: ProcessingMetadataModel


class AnalyzeResponseModel(BaseModel):
    """Response returned after running the full resume-analysis pipeline."""

    message: str
    file_path: str
    report: ReportModel
