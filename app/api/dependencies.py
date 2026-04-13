"""Dependency wiring for FastAPI endpoints."""

from __future__ import annotations

from functools import lru_cache

from app.application.resume_analysis_service import ResumeAnalysisService
from app.services.ai_service import HybridAiInsightGenerator
from app.services.confidence_service import WeightedConfidenceScorer
from app.services.extraction_service import RegexResumeExtractor
from app.services.parser_service import DefaultResumeParser
from app.services.report_service import DefaultReportBuilder
from app.services.rule_engine import RuleBasedFindingsEvaluator
from app.utils.file_handler import LocalFileStorage


@lru_cache
def get_resume_analysis_service() -> ResumeAnalysisService:
    """Create the default application service used by the API."""

    return ResumeAnalysisService(
        file_storage=LocalFileStorage(),
        resume_parser=DefaultResumeParser(),
        resume_extractor=RegexResumeExtractor(),
        findings_evaluator=RuleBasedFindingsEvaluator(),
        confidence_scorer=WeightedConfidenceScorer(),
        ai_insight_generator=HybridAiInsightGenerator(),
        report_builder=DefaultReportBuilder(),
    )
