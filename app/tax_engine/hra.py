"""
HRA Exemption computation under Section 10(13A).
"""
from __future__ import annotations
from .constants import HRA_METRO_PCT, HRA_NON_METRO_PCT, HRA_SALARY_DEDUCTION_PCT
from .models import HRAInput
from .utils import round_to_rupee


def compute_hra_exemption(hra_input: HRAInput) -> dict:
    """
    HRA exemption = minimum of:
      (a) Actual HRA received from employer
      (b) Rent paid - 10% of (Basic + DA)
      (c) 50% of (Basic + DA) if metro city, else 40%

    DA is included only if it forms part of retirement benefits.
    Returns a dict with exempt amount, taxable HRA, and breakdown.
    """
    salary_for_hra = hra_input.basic_salary + hra_input.dearness_allowance

    option_a = hra_input.hra_received
    option_b = max(0.0, hra_input.annual_rent_paid - (HRA_SALARY_DEDUCTION_PCT * salary_for_hra))
    pct = HRA_METRO_PCT if hra_input.is_metro else HRA_NON_METRO_PCT
    option_c = pct * salary_for_hra

    # HRA exemption is minimum of all three options
    exempt = round_to_rupee(min(option_a, option_b, option_c))

    # Cannot be negative
    exempt = max(0.0, exempt)

    taxable_hra = round_to_rupee(hra_input.hra_received - exempt)

    # Identify limiting factor
    options = {"actual_hra": option_a, "rent_minus_10pct": option_b, "pct_of_salary": option_c}
    limiting_factor = min(options, key=lambda k: options[k])

    return {
        "exempt_amount": exempt,
        "taxable_hra": taxable_hra,
        "breakdown": {
            "actual_hra_received": round_to_rupee(option_a),
            "rent_paid_minus_10pct_salary": round_to_rupee(option_b),
            "pct_of_basic_da": round_to_rupee(option_c),
            "metro_pct_used": pct,
            "limiting_factor": limiting_factor,
        },
    }


def is_hra_eligible(hra_received: float, annual_rent_paid: float) -> bool:
    """HRA exemption requires actual rent payment and HRA from employer."""
    return hra_received > 0 and annual_rent_paid > 0
