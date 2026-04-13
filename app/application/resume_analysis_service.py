"""Application-level orchestration for the resume analysis flow."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.domain.contracts import (
    AiInsightGenerator,
    ConfidenceScorer,
    FileStorage,
    FindingsEvaluator,
    ReportBuilder,
    ResumeExtractor,
    ResumeParser,
)
from app.domain.entities import AiInsights, ResumeAnalysisResponse


@dataclass(slots=True)
class ResumeAnalysisService:
    """Coordinate the resume-analysis pipeline through injected abstractions."""

    file_storage: FileStorage
    resume_parser: ResumeParser
    resume_extractor: ResumeExtractor
    findings_evaluator: FindingsEvaluator
    confidence_scorer: ConfidenceScorer
    ai_insight_generator: AiInsightGenerator
    report_builder: ReportBuilder

    def analyze(self, file: Any) -> ResumeAnalysisResponse:
        """Run the full analysis pipeline for one uploaded resume."""

        file_path = self.file_storage.save(file)
        raw_text = self.resume_parser.parse(file_path)
        structured_data = self.resume_extractor.extract(raw_text)
        findings = self.findings_evaluator.evaluate(structured_data)
        confidence = self.confidence_scorer.calculate(findings)
        warnings: list[str] = []

        try:
            ai_output = self.ai_insight_generator.generate(raw_text, structured_data)
        except Exception:
            ai_output = AiInsights(
                summary=None,
                questions=[],
                source="unavailable",
                warnings=[
                    "AI enrichment failed unexpectedly, so only rule-based analysis is included."
                ],
            )
            warnings.append("AI enrichment failed unexpectedly during this request.")

        report = self.report_builder.build(
            structured_data,
            findings,
            confidence,
            ai_output,
            warnings=warnings,
        )
        return ResumeAnalysisResponse(
            message="Analysis complete",
            file_path=file_path,
            report=report,
        )
