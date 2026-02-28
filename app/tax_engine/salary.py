"""
Salary computation: gross income, taxable salary.
"""
from __future__ import annotations
from .models import SalaryInput, OtherIncomeInput, UserProfile, HRAInput
from .hra import compute_hra_exemption, is_hra_eligible
from .constants import PROFESSIONAL_TAX_MAX
from .utils import round_to_rupee


def compute_gross_salary(s: SalaryInput) -> float:
    """
    Gross salary = sum of all salary components before any deductions.
    """
    gross = (
        s.basic_salary
        + s.hra_received
        + s.dearness_allowance
        + s.special_allowance
        + s.lta
        + s.bonus
        + s.perquisites_value
        # Note: employer PF / NPS beyond threshold are perquisites (handled separately)
    )
    return round_to_rupee(gross)


def compute_hra_exempt(profile: UserProfile) -> float:
    """Compute HRA exempt amount given user profile."""
    s = profile.salary
    if not is_hra_eligible(s.hra_received, profile.annual_rent_paid):
        return 0.0
    hra_input = HRAInput(
        basic_salary=s.basic_salary,
        dearness_allowance=s.dearness_allowance,
        hra_received=s.hra_received,
        annual_rent_paid=profile.annual_rent_paid,
        is_metro=(profile.city_type == "metro"),
    )
    result = compute_hra_exemption(hra_input)
    return result["exempt_amount"]


def compute_other_income(oi: OtherIncomeInput) -> float:
    """
    Total other income (before deductions).
    Rental income is after 30% standard deduction (Section 24).
    """
    # Net rental income = gross - 30% standard deduction - home loan interest
    net_rental = max(
        0.0,
        oi.rental_income_gross * 0.70  # 30% standard deduction u/s 24(a)
        - oi.home_loan_interest_let_out,
    )
    total = (
        oi.savings_interest
        + oi.fd_interest
        + net_rental
        + oi.family_pension
        + oi.other_income
    )
    return round_to_rupee(total)


def compute_gross_total_income(
    profile: UserProfile,
    hra_exemption: float,
    standard_deduction: float,
) -> float:
    """
    Gross Total Income (GTI) = Salary income + Other income.
    Salary income = Gross salary - HRA exemption - Standard deduction - Professional tax.
    """
    gross_salary = compute_gross_salary(profile.salary)
    lta_exempt = min(profile.salary.lta, profile.salary.lta_exemption_claimed)
    professional_tax = min(profile.salary.professional_tax, PROFESSIONAL_TAX_MAX)

    taxable_salary = (
        gross_salary
        - hra_exemption
        - lta_exempt
        - standard_deduction
        - professional_tax
    )
    taxable_salary = max(0.0, taxable_salary)

    other = compute_other_income(profile.other_income)
    gti = taxable_salary + other
    return round_to_rupee(gti)
