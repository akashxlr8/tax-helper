"""Tax engine package."""
from .regime_comparator import compare_regimes
from .slabs import compute_tax_for_regime
from .hra import compute_hra_exemption
from .models import (
    UserProfile,
    SalaryInput,
    DeductionInput,
    OtherIncomeInput,
    HRAInput,
    RegimeComparisonResult,
    TaxBreakdown,
)

__all__ = [
    "compare_regimes",
    "compute_tax_for_regime",
    "compute_hra_exemption",
    "UserProfile",
    "SalaryInput",
    "DeductionInput",
    "OtherIncomeInput",
    "HRAInput",
    "RegimeComparisonResult",
    "TaxBreakdown",
]
