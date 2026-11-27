"""
VORA Benchmark Package (Phase 4)
================================
Provides benchmark data schemas, static golden test fixtures, and evaluation
harnesses for measuring factual accuracy, citation integrity, and reliability.
"""

from .schema import (
    BenchmarkDataset,
    BenchmarkTestCase,
    BenchmarkExpectedClaim,
    BenchmarkEvidenceFixture,
    GroundTruthAnnotation,
    SourceCredibilityTier,
    EmpiricalTruthStatus,
    PassageSupportStatus,
    ExpectedVerificationStatus,
    get_default_fixtures_path,
    get_real_world_fixtures_path,
    load_canonical_benchmark_dataset,
    load_real_world_benchmark_dataset,
)
from .evaluator import (
    BenchmarkEvaluationConfig,
    MetricValue,
    ClaimEvaluationResult,
    CitationIntegrityResult,
    ProvenanceCompletenessResult,
    FinancialValidationCaseResult,
    WorkflowCaseResult,
    CaseExecutionResult,
    BenchmarkEvaluationReport,
    execute_case,
    aggregate_benchmark_metrics,
    run_offline_benchmark,
)

__all__ = [
    "BenchmarkDataset",
    "BenchmarkTestCase",
    "BenchmarkExpectedClaim",
    "BenchmarkEvidenceFixture",
    "GroundTruthAnnotation",
    "SourceCredibilityTier",
    "EmpiricalTruthStatus",
    "PassageSupportStatus",
    "ExpectedVerificationStatus",
    "get_default_fixtures_path",
    "get_real_world_fixtures_path",
    "load_canonical_benchmark_dataset",
    "load_real_world_benchmark_dataset",
    "BenchmarkEvaluationConfig",
    "MetricValue",
    "ClaimEvaluationResult",
    "CitationIntegrityResult",
    "ProvenanceCompletenessResult",
    "FinancialValidationCaseResult",
    "WorkflowCaseResult",
    "CaseExecutionResult",
    "BenchmarkEvaluationReport",
    "execute_case",
    "aggregate_benchmark_metrics",
    "run_offline_benchmark",
    "generate_markdown_report",
    "generate_json_report",
    "compare_against_baseline",
    "run_cli",
    "MetricComparison",
    "BaselineComparisonReport",
]


def __getattr__(name: str):
    """Lazy import for CLI utilities to avoid runpy pre-import warnings."""
    if name in {
        "generate_markdown_report",
        "generate_json_report",
        "compare_against_baseline",
        "run_cli",
        "MetricComparison",
        "BaselineComparisonReport",
    }:
        from . import cli
        return getattr(cli, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")



