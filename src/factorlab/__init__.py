"""Point-in-time factor research primitives."""

from factorlab.engine import build_report, verify_report
from factorlab.evaluation import (
    BenchmarkReturn,
    EvaluationPolicy,
    EvaluationReport,
    WalkForwardFold,
    build_evaluation_report,
    verify_evaluation_report,
)
from factorlab.models import Observation, Provenance, ResearchReport
from factorlab.returns import (
    PeriodReturn,
    ReturnReport,
    UniverseMembership,
    build_return_report,
    verify_return_report,
)

__all__ = [
    "BenchmarkReturn",
    "EvaluationPolicy",
    "EvaluationReport",
    "Observation",
    "PeriodReturn",
    "Provenance",
    "ResearchReport",
    "ReturnReport",
    "UniverseMembership",
    "WalkForwardFold",
    "build_evaluation_report",
    "build_report",
    "build_return_report",
    "verify_evaluation_report",
    "verify_report",
    "verify_return_report",
]
__version__ = "1.0.0"
