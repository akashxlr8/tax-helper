"""
Utility functions for the tax engine.
"""
from __future__ import annotations
import math


def round_to_rupee(amount: float) -> float:
    """Round to nearest rupee (standard for tax computations)."""
    return round(amount)


def round_down_to_ten(amount: float) -> float:
    """Round down to nearest 10 (used for taxable income rounding)."""
    return math.floor(amount / 10) * 10


def format_inr(amount: float) -> str:
    """Format amount in Indian numbering system (lakhs/crores)."""
    amount = int(round(amount))
    if amount >= 1_00_00_000:  # 1 crore
        crores = amount / 1_00_00_000
        return f"INR {crores:.2f} Cr"
    elif amount >= 1_00_000:  # 1 lakh
        lakhs = amount / 1_00_000
        return f"INR {lakhs:.2f} L"
    else:
        return f"INR {amount:,}"


def format_inr_short(amount: float) -> str:
    """Compact INR format for display."""
    amount = int(round(amount))
    if amount >= 10_00_000:
        return f"₹{amount/1_00_000:.2f}L"
    elif amount >= 1_000:
        return f"₹{amount:,}"
    else:
        return f"₹{amount}"


def clamp(value: float, minimum: float, maximum: float) -> float:
    """Clamp value between minimum and maximum."""
    return max(minimum, min(value, maximum))


def is_senior(age_category: str) -> bool:
    return age_category in ("senior", "super_senior")


def is_super_senior(age_category: str) -> bool:
    return age_category == "super_senior"
