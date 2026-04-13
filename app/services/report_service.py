"""Helpers for shaping the final API response body."""

from app.domain.entities import (
    AiInsights,
    ConfidenceLevel,
    Finding,
    ResumeAnalysisReport,
    StructuredResumeData,
)


class DefaultReportBuilder:
    """Default report builder for recruiter-facing payloads."""

    def build(
        self,
        structured_data: StructuredResumeData,
        findings: list[Finding],
        confidence: ConfidenceLevel,
        ai_output: AiInsights | None = None,
        warnings: list[str] | None = None,
    ) -> ResumeAnalysisReport:
        """Build the final typed report."""

        merged_warnings = list(warnings or [])
        if ai_output:
            merged_warnings.extend(ai_output.warnings)

        return ResumeAnalysisReport(
            structured_data=structured_data,
            findings=findings,
            confidence=confidence,
            ai_insights=ai_output or AiInsights(),
            warnings=merged_warnings,
        )


def build_report(structured_data, findings, confidence, ai_output=None, warnings=None):
    """Build the final report object returned by the analyze endpoint."""

    report = DefaultReportBuilder().build(
        StructuredResumeData.from_dict(structured_data),
        [Finding.from_dict(item) for item in findings],
        confidence,
        AiInsights.from_dict(ai_output or {}),
        warnings=warnings,
    )
    return report.to_dict()
