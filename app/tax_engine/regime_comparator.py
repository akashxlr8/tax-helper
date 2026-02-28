"""
Old vs New regime comparison engine. Orchestrates all tax engine modules.
This is the core value-add of TaxSathi.
"""
from __future__ import annotations
from .models import UserProfile, RegimeResult, RegimeComparisonResult
from .salary import compute_gross_salary, compute_hra_exempt, compute_gross_total_income
from .deductions import (
    compute_all_deductions_old_regime,
    compute_all_deductions_new_regime,
)
from .slabs import compute_tax_for_regime
from .constants import STANDARD_DEDUCTION_OLD, STANDARD_DEDUCTION_NEW
from .utils import round_to_rupee


def _compute_regime(profile: UserProfile, regime: str) -> RegimeResult:
    """Compute full tax for a single regime."""
    if regime == "old":
        hra_exemption = compute_hra_exempt(profile)
        std_deduction = STANDARD_DEDUCTION_OLD
        # First pass: GTI without Section 80 deductions (needed for 80G calc)
        gti_pre_deductions = compute_gross_total_income(profile, hra_exemption, std_deduction)
        deduction_summary = compute_all_deductions_old_regime(
            profile, hra_exemption, gti_pre_deductions
        )
        # GTI = gross income (standard deduction already applied in salary.py)
        gross_total_income = gti_pre_deductions

        # Section 80 deductions reduce from GTI
        total_80_deductions = (
            deduction_summary.sec_80c_claimed
            + deduction_summary.sec_80ccd_1b_claimed
            + deduction_summary.sec_80ccd_2_claimed
            + deduction_summary.sec_80d_total_claimed
            + deduction_summary.sec_80e_claimed
            + deduction_summary.sec_80g_claimed
            + deduction_summary.sec_80tta_ttb_claimed
            + deduction_summary.sec_24b_claimed
        )
        taxable_income = round_to_rupee(max(0.0, gross_total_income - total_80_deductions))

    else:  # new regime
        # No HRA exemption in new regime
        hra_exemption = 0.0
        std_deduction = STANDARD_DEDUCTION_NEW
        gti_pre_deductions = compute_gross_total_income(profile, hra_exemption, std_deduction)
        deduction_summary = compute_all_deductions_new_regime(profile)

        gross_total_income = gti_pre_deductions
        # Only 80CCD(1B) and 80CCD(2) reduce taxable income in new regime
        total_80_deductions = (
            deduction_summary.sec_80ccd_1b_claimed
            + deduction_summary.sec_80ccd_2_claimed
        )
        taxable_income = round_to_rupee(max(0.0, gross_total_income - total_80_deductions))

    tax_breakdown = compute_tax_for_regime(taxable_income, regime, profile.age_category)
    gross_salary = compute_gross_salary(profile.salary)

    return RegimeResult(
        regime=regime,
        gross_salary=gross_salary,
        hra_exemption=hra_exemption,
        standard_deduction=std_deduction,
        deductions_claimed=deduction_summary,
        gross_total_income=gross_total_income,
        total_deductions=total_80_deductions,
        taxable_income=taxable_income,
        tax_breakdown=tax_breakdown,
    )


def compare_regimes(profile: UserProfile) -> RegimeComparisonResult:
    """
    Compare Old and New regime taxes for the given profile.
    Returns full comparison with recommendation.
    """
    old = _compute_regime(profile, "old")
    new = _compute_regime(profile, "new")

    old_tax = old.tax_breakdown.total_tax
    new_tax = new.tax_breakdown.total_tax

    if new_tax <= old_tax:
        recommended = "new"
        savings = round_to_rupee(old_tax - new_tax)
        savings_in_favor_of = "new"
    else:
        recommended = "old"
        savings = round_to_rupee(new_tax - old_tax)
        savings_in_favor_of = "old"

    # Override if user has a preference
    if profile.preferred_regime in ("old", "new"):
        recommended = profile.preferred_regime

    # Build summary string
    if savings == 0:
        summary = (
            "Both regimes result in the same tax liability. "
            "New regime is recommended for simplicity."
        )
        recommended = "new"
    elif savings_in_favor_of == "new":
        summary = (
            f"New Regime saves ₹{savings:,.0f} in taxes. "
            f"Old: ₹{old_tax:,.0f} | New: ₹{new_tax:,.0f}"
        )
    else:
        summary = (
            f"Old Regime saves ₹{savings:,.0f} in taxes thanks to deductions. "
            f"Old: ₹{old_tax:,.0f} | New: ₹{new_tax:,.0f}"
        )

    # Estimate deduction breakeven (how much total deduction needed for old = new)
    # Rough calculation: old tax ~ new tax when additional deductions cross breakeven
    try:
        # Binary search for breakeven deduction amount (max 80C + 80CCD1B + 80D)
        breakeven = _estimate_breakeven(profile, old, new)
    except Exception:
        breakeven = None

    return RegimeComparisonResult(
        old_regime=old,
        new_regime=new,
        recommended_regime=recommended,
        tax_savings=savings,
        savings_in_favor_of=savings_in_favor_of,
        breakeven_deduction=breakeven,
        summary=summary,
    )


def _estimate_breakeven(
    profile: UserProfile,
    old_result: RegimeResult,
    new_result: RegimeResult,
) -> float | None:
    """
    Estimate the total 80C+80CCD(1B)+80D deduction amount at which
    old regime tax equals new regime tax.
    Used to guide users on how much more to invest to benefit from old regime.
    """
    if old_result.tax_breakdown.total_tax <= new_result.tax_breakdown.total_tax:
        return None  # Old already wins, no breakeven needed

    current_deductions = (
        old_result.deductions_claimed.sec_80c_claimed
        + old_result.deductions_claimed.sec_80ccd_1b_claimed
        + old_result.deductions_claimed.sec_80d_total_claimed
    )

    # Max possible deductions under old regime (80C + NPS + 80D)
    from .constants import SEC_80C_LIMIT, SEC_80CCD_1B_LIMIT
    max_deductions = SEC_80C_LIMIT + SEC_80CCD_1B_LIMIT + 100_000  # 80D max with senior parents

    # Binary search
    lo, hi = current_deductions, max_deductions
    for _ in range(50):
        mid = (lo + hi) / 2
        # Estimate old regime tax if deductions were `mid`
        extra = mid - current_deductions
        approx_old_taxable = max(0.0, old_result.taxable_income - extra)
        approx_old_tax = compute_tax_for_regime(
            approx_old_taxable, "old", profile.age_category
        ).total_tax
        if abs(approx_old_tax - new_result.tax_breakdown.total_tax) < 100:
            return round_to_rupee(mid)
        elif approx_old_tax > new_result.tax_breakdown.total_tax:
            lo = mid
        else:
            hi = mid

    return round_to_rupee((lo + hi) / 2)
