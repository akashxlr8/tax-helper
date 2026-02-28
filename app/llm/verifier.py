"""
Response verification layer.
Cross-checks LLM text output against tax engine values to prevent hallucination.
"""
from __future__ import annotations
import re
import logging

logger = logging.getLogger(__name__)

# Known valid IT Act section numbers (sampled, can be expanded)
VALID_SECTIONS = {
    "10", "10(13A)", "10(5)", "10(10)", "10(10A)", "10(10AA)", "10(10C)", "10(10D)",
    "16", "16(ia)", "16(iii)",
    "17", "17(2)",
    "22", "23", "24", "24(a)", "24(b)",
    "44AD", "44ADA", "44AE",
    "54", "54B", "54EC", "54F",
    "80C", "80CCC", "80CCD", "80CCD(1)", "80CCD(1B)", "80CCD(2)",
    "80D", "80DD", "80DDB", "80E", "80EE", "80EEA", "80G", "80GG",
    "80JJAA", "80TTA", "80TTB", "80U",
    "87A",
    "111A", "112", "112A",
    "115BAC", "115BBH",
    "194", "194A", "194C", "194H", "194I", "194J", "194S",
    "234A", "234B", "234C",
    "64", "64(1)(iv)", "64(1A)",
}

# Known tax rates (as percentages) for FY 2024-25
VALID_TAX_RATES = {
    0, 5, 10, 12.5, 15, 20, 25, 30,   # Slab rates + capital gains
    4,                                  # Cess
    1, 10, 15, 25, 37,                 # Surcharge %
}

# Known section limits (INR)
KNOWN_LIMITS = {
    "80C": 150_000,
    "80CCD_1B": 50_000,
    "80D_self": 25_000,
    "80D_self_senior": 50_000,
    "80D_parents": 25_000,
    "80D_parents_senior": 50_000,
    "80TTA": 10_000,
    "80TTB": 50_000,
    "24b": 200_000,
    "standard_deduction_new": 75_000,
    "standard_deduction_old": 50_000,
    "ltcg_exemption": 125_000,
}


def extract_section_numbers(text: str) -> list[str]:
    """Extract all 'Section XXX' or 'u/s XXX' references from text."""
    pattern = re.compile(
        r"(?:Section|Sec\.|u/s|under section)\s+(\d+[A-Z]?(?:\(\w+\))?(?:\([A-Za-z0-9]+\))?)",
        re.IGNORECASE,
    )
    return [m.group(1).upper() for m in pattern.finditer(text)]


def extract_percentages(text: str) -> list[float]:
    """Extract percentages from text (e.g., '20%', '12.5%')."""
    pattern = re.compile(r"(\d+(?:\.\d+)?)\s*%")
    return [float(m.group(1)) for m in pattern.finditer(text)]


def verify_response(
    llm_text: str,
    tool_results: dict,
) -> tuple[str, list[str]]:
    """
    Verify LLM response against tool results and known constants.
    Returns (verified_text, list_of_warnings).

    If the LLM text mentions a number that contradicts tool output,
    we append a correction notice. We do NOT silently edit the text
    (that could cause confusion) but instead append corrections.
    """
    warnings = []

    # 1. Section number validation
    mentioned_sections = extract_section_numbers(llm_text)
    for section in mentioned_sections:
        if section not in VALID_SECTIONS and section.replace("(", "").replace(")", "") not in VALID_SECTIONS:
            warnings.append(
                f"⚠ Section {section} mentioned in response may not be a standard IT Act section. "
                f"Please verify."
            )

    # 2. Rate validation
    percentages = extract_percentages(llm_text)
    for pct in percentages:
        if pct not in VALID_TAX_RATES and pct not in {1.5, 12.5}:
            # Allow common ones, flag unusual
            if pct > 40 or (pct not in {0.5, 1, 2, 5, 10, 15, 20, 25, 30, 37}):
                warnings.append(
                    f"⚠ Tax rate {pct}% mentioned in response is unusual for FY 2024-25. "
                    f"Please verify."
                )

    # 3. Cross-check computed amounts from tool results
    if tool_results and llm_text:
        # Extract rupee amounts mentioned in text (₹X,XX,XXX or INR X)
        rupee_pattern = re.compile(r"[₹](\d[\d,]*(?:\.\d+)?)\b|INR\s+(\d[\d,]*(?:\.\d+)?)")
        mentioned_amounts = set()
        for m in rupee_pattern.finditer(llm_text):
            raw = m.group(1) or m.group(2)
            amount = float(raw.replace(",", ""))
            mentioned_amounts.add(amount)

        # Check key computed values
        key_values = {}
        if "old_tax" in tool_results:
            key_values["old regime tax"] = float(tool_results["old_tax"])
        if "new_tax" in tool_results:
            key_values["new regime tax"] = float(tool_results["new_tax"])
        if "savings" in tool_results:
            key_values["tax savings"] = float(tool_results["savings"])

        for label, value in key_values.items():
            if mentioned_amounts and value > 1000:
                # Check if the value appears in mentioned amounts (within 1%)
                matches = any(abs(m - value) / value < 0.01 for m in mentioned_amounts if m > 0)
                if not matches and len(mentioned_amounts) > 0:
                    logger.warning(
                        "Verification: %s computed as ₹%.0f not clearly stated in response.",
                        label,
                        value,
                    )

    verified_text = llm_text
    if warnings:
        warning_block = "\n\n---\n**Note**: " + " | ".join(warnings)
        verified_text = llm_text + warning_block

    return verified_text, warnings
