"""Service contracts for dependency-inverted resume analysis."""

from __future__ import annotations

from typing import Any, Protocol

from app.domain.entities import (
    AiInsights,
    ConfidenceLevel,
    Finding,
    ResumeAnalysisReport,
    StructuredResumeData,
)


class FileStorage(Protocol):
    """Persist uploaded input files."""

    def save(self, file: Any) -> str:
        """Store the uploaded file and return its absolute path."""


class ResumeParser(Protocol):
    """Convert a stored resume file into plain text."""

    def parse(self, file_path: str) -> str:
        """Parse the resume file into normalized text."""


class ResumeExtractor(Protocol):
    """Extract structured candidate data from parsed text."""

    def extract(self, text: str) -> StructuredResumeData:
        """Return structured resume data."""


class FindingsEvaluator(Protocol):
    """Evaluate structured resume data for quality and risk findings."""

    def evaluate(self, data: StructuredResumeData) -> list[Finding]:
        """Return all findings for the extracted resume."""


class ConfidenceScorer(Protocol):
    """Convert findings into a final confidence label."""

    def calculate(self, findings: list[Finding]) -> ConfidenceLevel:
        """Return the confidence label for the current analysis."""


class AiInsightGenerator(Protocol):
    """Generate summary and interview questions from resume data."""

    def generate(self, text: str, structured_data: StructuredResumeData) -> AiInsights:
        """Return AI or fallback insights for the resume."""


class ReportBuilder(Protocol):
    """Build the final recruiter-facing report payload."""

    def build(
        self,
        structured_data: StructuredResumeData,
        findings: list[Finding],
        confidence: ConfidenceLevel,
        ai_output: AiInsights | None = None,
        warnings: list[str] | None = None,
    ) -> ResumeAnalysisReport:
        """Assemble the final report payload."""
