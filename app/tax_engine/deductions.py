"""
Section 80 deduction computations for Old and New regime.
"""
from __future__ import annotations
from .constants import (
    SEC_80C_LIMIT,
    SEC_80CCD_1B_LIMIT,
    SEC_80CCD_2_LIMIT_PCT,
    SEC_80D_SELF_GENERAL,
    SEC_80D_SELF_SENIOR,
    SEC_80D_PARENTS_GENERAL,
    SEC_80D_PARENTS_SENIOR,
    SEC_80D_MEDICAL_EXPENDITURE_SENIOR,
    SEC_80E_LIMIT,
    SEC_80TTA_LIMIT,
    SEC_80TTB_LIMIT,
    SEC_80GG_ANNUAL_LIMIT,
    SEC_24B_SELF_OCCUPIED,
    FAMILY_PENSION_DEDUCTION_MAX,
    FAMILY_PENSION_DEDUCTION_PCT,
)
from .models import DeductionInput, DeductionSummary, UserProfile, SalaryInput
from .utils import round_to_rupee, is_senior, is_super_senior, clamp


def compute_80c(d: DeductionInput) -> tuple[float, float]:
    """
    Compute 80C deduction. Returns (total_invested, amount_claimed).
    Limit: INR 1,50,000.
    """
    total = (
        d.ppf + d.elss + d.lic_premium + d.fd_5yr + d.nsc
        + d.sukanya_samriddhi + d.scss + d.tuition_fees
        + d.home_loan_principal + d.employee_pf_contribution
        + d.employee_nps_self + d.ulip + d.other_80c
    )
    claimed = round_to_rupee(min(total, SEC_80C_LIMIT))
    return round_to_rupee(total), claimed


def compute_80ccd_2(salary: SalaryInput) -> float:
    """
    80CCD(2): Employer NPS contribution.
    Limit: 14% of Basic + DA. Available in both regimes.
    """
    salary_for_nps = salary.basic_salary + salary.dearness_allowance
    limit = SEC_80CCD_2_LIMIT_PCT * salary_for_nps
    claimed = round_to_rupee(min(salary.employer_nps_contribution, limit))
    return claimed


def compute_80d(
    d: DeductionInput,
    age_category: str,
    is_parents_senior: bool,
) -> tuple[float, float]:
    """
    Compute 80D deduction.
    Returns (total_claimed, max_allowed).
    """
    # Self + family limit
    self_limit = SEC_80D_SELF_SENIOR if is_senior(age_category) else SEC_80D_SELF_GENERAL
    # Medical expenditure for uninsured self (senior only)
    if is_senior(age_category) and d.health_insurance_self == 0:
        self_claimed = round_to_rupee(min(d.medical_expenditure_parents_senior or 0, self_limit))
    else:
        self_claimed = round_to_rupee(min(d.health_insurance_self, self_limit))

    # Parents limit
    parents_limit = SEC_80D_PARENTS_SENIOR if is_parents_senior else SEC_80D_PARENTS_GENERAL
    if is_parents_senior and d.health_insurance_parents == 0:
        parents_claimed = round_to_rupee(min(d.medical_expenditure_parents_senior, parents_limit))
    else:
        parents_claimed = round_to_rupee(min(d.health_insurance_parents, parents_limit))

    total_claimed = self_claimed + parents_claimed
    max_allowed = self_limit + parents_limit
    return round_to_rupee(total_claimed), max_allowed


def compute_80e(d: DeductionInput) -> float:
    """80E: Education loan interest. No upper limit."""
    return round_to_rupee(d.education_loan_interest)  # No cap


def compute_80g(d: DeductionInput, gross_total_income: float) -> float:
    """
    80G deductions.
    100% donations: no limit (PM Relief Fund etc.)
    50% donations: limited to 10% of GTI
    """
    full_deduction = d.donation_100pct
    fifty_pct_limit = 0.10 * gross_total_income
    fifty_pct_eligible = d.donation_50pct * 0.50  # 50% of donation
    fifty_pct_claimed = min(fifty_pct_eligible, fifty_pct_limit)
    return round_to_rupee(full_deduction + fifty_pct_claimed)


def compute_80tta_ttb(d: DeductionInput, age_category: str) -> float:
    """
    80TTA: Max 10,000 for non-seniors (savings interest only).
    80TTB: Max 50,000 for seniors (all interest income).
    """
    if is_senior(age_category):
        return round_to_rupee(min(d.savings_interest_deduction, SEC_80TTB_LIMIT))
    else:
        return round_to_rupee(min(d.savings_interest_deduction, SEC_80TTA_LIMIT))


def compute_24b(d: DeductionInput) -> float:
    """
    Section 24(b): Home loan interest on self-occupied property.
    Limit: INR 2,00,000 (old regime only).
    """
    return round_to_rupee(min(d.home_loan_interest_self_occupied, SEC_24B_SELF_OCCUPIED))


def compute_80gg(d: DeductionInput, basic_salary: float, gross_total_income: float) -> float:
    """
    Section 80GG: Rent paid when no HRA from employer.
    Least of:
    (a) INR 5,000/month
    (b) 25% of total income
    (c) Rent paid - 10% of total income
    """
    if d.rent_paid_80gg <= 0:
        return 0.0
    option_a = SEC_80GG_ANNUAL_LIMIT
    option_b = 0.25 * gross_total_income
    option_c = max(0.0, d.rent_paid_80gg - 0.10 * gross_total_income)
    return round_to_rupee(min(option_a, option_b, option_c))


def compute_family_pension_deduction(family_pension: float) -> float:
    """
    Family pension: Deduction = lower of 1/3 of pension or INR 15,000.
    Available in BOTH regimes.
    """
    return round_to_rupee(min(family_pension * FAMILY_PENSION_DEDUCTION_PCT, FAMILY_PENSION_DEDUCTION_MAX))


def compute_all_deductions_old_regime(
    profile: UserProfile,
    hra_exemption: float,
    gross_total_income: float,
) -> DeductionSummary:
    """
    Compute all deductions applicable in Old Regime.
    """
    d = profile.deductions
    s = profile.salary

    # 80C
    invested_80c, claimed_80c = compute_80c(d)

    # 80CCD(1B) - additional NPS (both regimes)
    claimed_80ccd_1b = round_to_rupee(min(d.nps_additional, SEC_80CCD_1B_LIMIT))

    # 80CCD(2) - employer NPS (both regimes)
    claimed_80ccd_2 = compute_80ccd_2(s)

    # 80D
    claimed_80d, limit_80d = compute_80d(d, profile.age_category, profile.is_parents_senior)

    # 80E
    claimed_80e = compute_80e(d)

    # 80G
    claimed_80g = compute_80g(d, gross_total_income)

    # 80TTA / 80TTB
    claimed_tta_ttb = compute_80tta_ttb(d, profile.age_category)

    # Section 24(b)
    claimed_24b = compute_24b(d)

    # Standard deduction (old regime)
    from .constants import STANDARD_DEDUCTION_OLD
    std_deduction = STANDARD_DEDUCTION_OLD

    total = (
        claimed_80c + claimed_80ccd_1b + claimed_80ccd_2
        + claimed_80d + claimed_80e + claimed_80g
        + claimed_tta_ttb + claimed_24b + hra_exemption + std_deduction
    )

    return DeductionSummary(
        sec_80c_investments=round_to_rupee(invested_80c),
        sec_80c_claimed=claimed_80c,
        sec_80c_limit=SEC_80C_LIMIT,
        sec_80c_remaining=round_to_rupee(max(0, SEC_80C_LIMIT - invested_80c)),
        sec_80ccd_1b_claimed=claimed_80ccd_1b,
        sec_80ccd_1b_remaining=round_to_rupee(max(0, SEC_80CCD_1B_LIMIT - d.nps_additional)),
        sec_80ccd_2_claimed=claimed_80ccd_2,
        sec_80d_total_claimed=claimed_80d,
        sec_80d_limit=limit_80d,
        sec_80e_claimed=claimed_80e,
        sec_80g_claimed=claimed_80g,
        sec_80tta_ttb_claimed=claimed_tta_ttb,
        sec_24b_claimed=claimed_24b,
        hra_exemption=round_to_rupee(hra_exemption),
        standard_deduction=std_deduction,
        total_deductions=round_to_rupee(total),
    )


def compute_all_deductions_new_regime(
    profile: UserProfile,
) -> DeductionSummary:
    """
    Compute deductions applicable in New Regime (very limited).
    """
    d = profile.deductions
    s = profile.salary

    # 80CCD(1B) - self NPS (allowed in new regime)
    claimed_80ccd_1b = round_to_rupee(min(d.nps_additional, SEC_80CCD_1B_LIMIT))

    # 80CCD(2) - employer NPS (allowed in new regime)
    claimed_80ccd_2 = compute_80ccd_2(s)

    # Standard deduction (new regime, higher: 75K)
    from .constants import STANDARD_DEDUCTION_NEW
    std_deduction = STANDARD_DEDUCTION_NEW

    total = claimed_80ccd_1b + claimed_80ccd_2 + std_deduction

    return DeductionSummary(
        sec_80c_investments=0,
        sec_80c_claimed=0,
        sec_80c_limit=0,
        sec_80c_remaining=0,
        sec_80ccd_1b_claimed=claimed_80ccd_1b,
        sec_80ccd_1b_remaining=round_to_rupee(max(0, SEC_80CCD_1B_LIMIT - d.nps_additional)),
        sec_80ccd_2_claimed=claimed_80ccd_2,
        sec_80d_total_claimed=0,
        sec_80d_limit=0,
        sec_80e_claimed=0,
        sec_80g_claimed=0,
        sec_80tta_ttb_claimed=0,
        sec_24b_claimed=0,
        hra_exemption=0,
        standard_deduction=std_deduction,
        total_deductions=round_to_rupee(total),
    )
