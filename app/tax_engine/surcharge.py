"""
Surcharge and Health & Education Cess computation.
"""
from __future__ import annotations
from .constants import SURCHARGE_SLABS, NEW_REGIME_MAX_SURCHARGE, CESS_RATE
from .utils import round_to_rupee


def _get_surcharge_rate(income: float, regime: str) -> float:
    """Get applicable surcharge rate."""
    rate = 0.0
    for upper_limit, surcharge_rate in SURCHARGE_SLABS:
        if income <= upper_limit:
            rate = surcharge_rate
            break

    # New regime caps surcharge at 25%
    if regime == "new":
        rate = min(rate, NEW_REGIME_MAX_SURCHARGE)

    return rate


def _marginal_relief(
    tax: float,
    income: float,
    surcharge_rate: float,
    previous_threshold: float,
) -> float:
    """
    Compute marginal relief. The surcharge + tax should not exceed
    (income - previous_threshold) when income is just above the threshold.
    Returns adjusted surcharge after marginal relief.
    """
    if surcharge_rate == 0:
        return 0.0

    # Tax at the threshold (approximately, no surcharge at threshold)
    # Use simple marginal relief: total burden = income - threshold
    total_with_surcharge = tax + (tax * surcharge_rate)
    marginal_income = income - previous_threshold
    max_additional_tax = marginal_income

    if total_with_surcharge - tax > max_additional_tax:
        # Apply relief: surcharge limited so total tax at boundary is fair
        # Formula: tax + surcharge <= tax_at_threshold + (income - threshold)
        # Simplified: surcharge = max(0, (income - threshold) - (total_with_surcharge - (tax + surcharge)))
        # Standard method: surcharge = min(normal_surcharge, marginal_income)
        adjusted_surcharge = min(tax * surcharge_rate, max_additional_tax)
        return round_to_rupee(adjusted_surcharge)

    return round_to_rupee(tax * surcharge_rate)


def compute_surcharge_and_cess(
    tax: float,
    income: float,
    regime: str,
) -> tuple[float, float, float]:
    """
    Compute surcharge and cess.
    Returns (surcharge, cess, total_tax).
    """
    surcharge_rate = _get_surcharge_rate(income, regime)

    # Determine previous threshold for marginal relief
    surcharge_thresholds = [5_000_000, 10_000_000, 20_000_000, 50_000_000]
    previous_threshold = 0.0
    for threshold in surcharge_thresholds:
        if income > threshold:
            previous_threshold = threshold

    # Compute surcharge (with marginal relief at threshold crossings)
    surcharge = _marginal_relief(tax, income, surcharge_rate, previous_threshold)

    cess = round_to_rupee((tax + surcharge) * CESS_RATE)
    total_tax = round_to_rupee(tax + surcharge + cess)

    return surcharge, cess, total_tax
