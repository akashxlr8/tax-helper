"""
Tax slab computation for Old and New regime (FY 2024-25).
"""
from __future__ import annotations
from .constants import (
    OLD_REGIME_SLABS_GENERAL,
    OLD_REGIME_SLABS_SENIOR,
    OLD_REGIME_SLABS_SUPER_SENIOR,
    NEW_REGIME_SLABS,
    REBATE_87A_OLD_THRESHOLD,
    REBATE_87A_OLD_MAX,
    REBATE_87A_NEW_THRESHOLD,
    REBATE_87A_NEW_MAX,
)
from .models import SlabBreakdown, TaxBreakdown
from .utils import round_to_rupee


def _get_old_regime_slabs(age_category: str) -> list[tuple[float, float]]:
    if age_category == "super_senior":
        return OLD_REGIME_SLABS_SUPER_SENIOR
    elif age_category == "senior":
        return OLD_REGIME_SLABS_SENIOR
    return OLD_REGIME_SLABS_GENERAL


def compute_slab_tax(
    taxable_income: float,
    slabs: list[tuple[float, float]],
) -> tuple[float, list[SlabBreakdown]]:
    """
    Compute income tax from slabs.
    Returns (total_tax, list of slab breakdowns).
    """
    total_tax = 0.0
    breakdowns: list[SlabBreakdown] = []
    previous_limit = 0.0

    for upper_limit, rate in slabs:
        if taxable_income <= previous_limit:
            break

        income_in_slab = min(taxable_income, upper_limit) - previous_limit
        tax_in_slab = income_in_slab * rate

        if income_in_slab > 0:
            upper_display = "above" if upper_limit == float("inf") else f"{upper_limit/100_000:.1f}L"
            lower_display = f"{previous_limit/100_000:.1f}L"
            breakdowns.append(
                SlabBreakdown(
                    slab_range=f"{lower_display} - {upper_display}",
                    rate=rate,
                    income_in_slab=round_to_rupee(income_in_slab),
                    tax_in_slab=round_to_rupee(tax_in_slab),
                )
            )

        total_tax += tax_in_slab
        previous_limit = upper_limit

    return round_to_rupee(total_tax), breakdowns


def apply_rebate_87a(
    tax: float,
    taxable_income: float,
    regime: str,
) -> float:
    """
    Apply Section 87A rebate.
    Rebate = min(tax, max_rebate) if income <= threshold.
    NOTE: Does not apply to special-rate incomes (STCG 111A, LTCG 112A, crypto).
    This function assumes income passed is REGULAR income only.
    """
    if regime == "new":
        threshold = REBATE_87A_NEW_THRESHOLD
        max_rebate = REBATE_87A_NEW_MAX
    else:
        threshold = REBATE_87A_OLD_THRESHOLD
        max_rebate = REBATE_87A_OLD_MAX

    if taxable_income <= threshold:
        rebate = min(tax, max_rebate)
        return rebate
    return 0.0


def compute_tax_for_regime(
    taxable_income: float,
    regime: str,
    age_category: str = "general",
) -> TaxBreakdown:
    """
    Full tax computation for a single regime.
    taxable_income: Income after all applicable deductions.
    Returns TaxBreakdown with complete details.
    """
    from .surcharge import compute_surcharge_and_cess

    taxable_income = max(0.0, taxable_income)

    if regime == "new":
        slabs = NEW_REGIME_SLABS
    else:
        slabs = _get_old_regime_slabs(age_category)

    tax_before_rebate, slab_breakdowns = compute_slab_tax(taxable_income, slabs)
    rebate = apply_rebate_87a(tax_before_rebate, taxable_income, regime)
    tax_after_rebate = round_to_rupee(tax_before_rebate - rebate)

    surcharge, cess, total_tax = compute_surcharge_and_cess(
        tax_after_rebate, taxable_income, regime
    )

    effective_rate = (total_tax / taxable_income * 100) if taxable_income > 0 else 0.0

    return TaxBreakdown(
        taxable_income=taxable_income,
        slab_breakdowns=slab_breakdowns,
        tax_before_rebate=tax_before_rebate,
        rebate_87a=rebate,
        tax_after_rebate=tax_after_rebate,
        surcharge=surcharge,
        cess=cess,
        total_tax=total_tax,
        effective_rate=round(effective_rate, 2),
    )
