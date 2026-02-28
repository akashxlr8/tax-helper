"""
Tool executor: executes LLM tool calls against the actual tax engine.
This is the critical bridge between the LLM and deterministic computation.
"""
from __future__ import annotations
import json
import logging
from datetime import date

logger = logging.getLogger(__name__)


def execute_tool(tool_name: str, arguments: str | dict) -> dict:
    """
    Execute a named tool with the given arguments.
    Returns a dict result to be sent back to the LLM as a tool result.
    """
    if isinstance(arguments, str):
        try:
            args = json.loads(arguments)
        except json.JSONDecodeError:
            return {"error": "Invalid JSON arguments"}
    else:
        args = arguments

    try:
        if tool_name == "compare_tax_regimes":
            return _run_compare_tax_regimes(args)
        elif tool_name == "compute_hra_exemption":
            return _run_compute_hra(args)
        elif tool_name == "compute_capital_gains_tax":
            return _run_capital_gains(args)
        elif tool_name == "get_deduction_utilization":
            return _run_deduction_utilization(args)
        elif tool_name == "get_upcoming_deadlines":
            return _run_get_deadlines(args)
        else:
            return {"error": f"Unknown tool: {tool_name}"}
    except Exception as e:
        logger.exception("Tool execution failed: %s", tool_name)
        return {"error": str(e)}


def _run_compare_tax_regimes(args: dict) -> dict:
    from app.tax_engine import (
        compare_regimes, UserProfile, SalaryInput, DeductionInput, OtherIncomeInput,
    )

    salary = SalaryInput(
        basic_salary=float(args.get("basic_salary", 0)),
        hra_received=float(args.get("hra_received", 0)),
        dearness_allowance=float(args.get("dearness_allowance", 0)),
        special_allowance=float(args.get("special_allowance", 0)),
        lta=float(args.get("lta", 0)),
        bonus=float(args.get("bonus", 0)),
        employer_nps_contribution=float(args.get("employer_nps_contribution", 0)),
    )

    deductions = DeductionInput(
        ppf=float(args.get("ppf", 0)),
        elss=float(args.get("elss", 0)),
        lic_premium=float(args.get("lic_premium", 0)),
        fd_5yr=float(args.get("fd_5yr", 0)),
        nsc=float(args.get("nsc", 0)),
        sukanya_samriddhi=float(args.get("sukanya_samriddhi", 0)),
        scss=float(args.get("scss", 0)),
        tuition_fees=float(args.get("tuition_fees", 0)),
        home_loan_principal=float(args.get("home_loan_principal", 0)),
        employee_pf_contribution=float(args.get("employee_pf_contribution", 0)),
        nps_additional=float(args.get("nps_additional", 0)),
        health_insurance_self=float(args.get("health_insurance_self", 0)),
        health_insurance_parents=float(args.get("health_insurance_parents", 0)),
        education_loan_interest=float(args.get("education_loan_interest", 0)),
        donation_100pct=float(args.get("donation_100pct", 0)),
        donation_50pct=float(args.get("donation_50pct", 0)),
        savings_interest_deduction=float(args.get("savings_interest", 0)),
        home_loan_interest_self_occupied=float(args.get("home_loan_interest_self_occupied", 0)),
        other_80c=float(args.get("other_80c", 0)),
    )

    profile = UserProfile(
        age_category=args.get("age_category", "general"),
        city_type=args.get("city_type", "non_metro"),
        is_parents_senior=bool(args.get("is_parents_senior", False)),
        salary=salary,
        deductions=deductions,
        annual_rent_paid=float(args.get("annual_rent_paid", 0)),
    )

    result = compare_regimes(profile)

    return {
        "recommended_regime": result.recommended_regime,
        "summary": result.summary,
        "old_tax": result.old_regime.tax_breakdown.total_tax,
        "new_tax": result.new_regime.tax_breakdown.total_tax,
        "savings": result.tax_savings,
        "savings_in_favor_of": result.savings_in_favor_of,
        "breakeven_deduction": result.breakeven_deduction,
        "old_regime": {
            "taxable_income": result.old_regime.taxable_income,
            "hra_exemption": result.old_regime.hra_exemption,
            "gross_total_income": result.old_regime.gross_total_income,
            "total_deductions": result.old_regime.deductions_claimed.total_deductions,
            "tax_before_rebate": result.old_regime.tax_breakdown.tax_before_rebate,
            "rebate_87a": result.old_regime.tax_breakdown.rebate_87a,
            "surcharge": result.old_regime.tax_breakdown.surcharge,
            "cess": result.old_regime.tax_breakdown.cess,
            "total_tax": result.old_regime.tax_breakdown.total_tax,
            "effective_rate": result.old_regime.tax_breakdown.effective_rate,
            "deductions": {
                "sec_80c_claimed": result.old_regime.deductions_claimed.sec_80c_claimed,
                "sec_80c_remaining": result.old_regime.deductions_claimed.sec_80c_remaining,
                "sec_80ccd_1b_claimed": result.old_regime.deductions_claimed.sec_80ccd_1b_claimed,
                "sec_80ccd_1b_remaining": result.old_regime.deductions_claimed.sec_80ccd_1b_remaining,
                "sec_80ccd_2_claimed": result.old_regime.deductions_claimed.sec_80ccd_2_claimed,
                "sec_80d_claimed": result.old_regime.deductions_claimed.sec_80d_total_claimed,
                "sec_24b_claimed": result.old_regime.deductions_claimed.sec_24b_claimed,
                "hra_exemption": result.old_regime.deductions_claimed.hra_exemption,
                "standard_deduction": result.old_regime.deductions_claimed.standard_deduction,
            },
        },
        "new_regime": {
            "taxable_income": result.new_regime.taxable_income,
            "gross_total_income": result.new_regime.gross_total_income,
            "total_deductions": result.new_regime.deductions_claimed.total_deductions,
            "tax_before_rebate": result.new_regime.tax_breakdown.tax_before_rebate,
            "rebate_87a": result.new_regime.tax_breakdown.rebate_87a,
            "surcharge": result.new_regime.tax_breakdown.surcharge,
            "cess": result.new_regime.tax_breakdown.cess,
            "total_tax": result.new_regime.tax_breakdown.total_tax,
            "effective_rate": result.new_regime.tax_breakdown.effective_rate,
            "deductions": {
                "sec_80ccd_1b_claimed": result.new_regime.deductions_claimed.sec_80ccd_1b_claimed,
                "sec_80ccd_2_claimed": result.new_regime.deductions_claimed.sec_80ccd_2_claimed,
                "standard_deduction": result.new_regime.deductions_claimed.standard_deduction,
            },
        },
    }


def _run_compute_hra(args: dict) -> dict:
    from app.tax_engine.hra import compute_hra_exemption
    from app.tax_engine.models import HRAInput

    hra_input = HRAInput(
        basic_salary=float(args["basic_salary"]),
        dearness_allowance=float(args.get("dearness_allowance", 0)),
        hra_received=float(args["hra_received"]),
        annual_rent_paid=float(args["annual_rent_paid"]),
        is_metro=bool(args["is_metro"]),
    )
    return compute_hra_exemption(hra_input)


def _run_capital_gains(args: dict) -> dict:
    from app.tax_engine.constants import (
        CG_LISTED_EQUITY_STCG_RATE, CG_LISTED_EQUITY_LTCG_RATE,
        CG_LTCG_EQUITY_EXEMPTION, CG_EQUITY_LTCG_HOLDING_MONTHS,
        CG_REAL_ESTATE_LTCG_RATE, CG_REAL_ESTATE_LTCG_HOLDING_MONTHS,
        CG_GOLD_PHYSICAL_LTCG_RATE, CG_CRYPTO_RATE, CG_DEBT_MF_RATE,
    )

    asset_type = args["asset_type"]
    purchase = float(args["purchase_value"])
    sale = float(args["sale_value"])
    holding_months = int(args["holding_months"])
    existing_ltcg = float(args.get("existing_ltcg_this_fy", 0))
    slab_rate = float(args.get("income_tax_slab_rate", 0.30))

    gain = sale - purchase
    if gain <= 0:
        return {
            "gain_type": "LOSS",
            "gain_amount": gain,
            "tax_rate": 0,
            "tax_amount": 0,
            "notes": "Loss realized. Can be set off against gains of same type.",
        }

    if asset_type == "crypto":
        return {
            "gain_type": "VDA",
            "gain_amount": gain,
            "tax_rate": CG_CRYPTO_RATE,
            "tax_amount": round(gain * CG_CRYPTO_RATE),
            "notes": "Crypto gains taxed at flat 30% u/s 115BBH. No deduction except cost of acquisition. 1% TDS applicable.",
        }

    if asset_type in ("listed_equity", "equity_mf"):
        if holding_months >= CG_EQUITY_LTCG_HOLDING_MONTHS:
            combined_ltcg = existing_ltcg + gain
            exempt = max(0.0, min(gain, CG_LTCG_EQUITY_EXEMPTION - existing_ltcg))
            taxable_gain = max(0.0, gain - exempt)
            tax = round(taxable_gain * CG_LISTED_EQUITY_LTCG_RATE)
            return {
                "gain_type": "LTCG",
                "holding_months": holding_months,
                "gain_amount": gain,
                "existing_ltcg_this_fy": existing_ltcg,
                "annual_exemption": CG_LTCG_EQUITY_EXEMPTION,
                "exemption_used": exempt,
                "taxable_gain": taxable_gain,
                "tax_rate": CG_LISTED_EQUITY_LTCG_RATE,
                "tax_amount": tax,
                "section": "112A",
                "notes": f"LTCG u/s 112A at 12.5%. Annual exemption ₹1,25,000 (Budget 2024). Combined LTCG this FY: ₹{combined_ltcg:,.0f}.",
            }
        else:
            tax = round(gain * CG_LISTED_EQUITY_STCG_RATE)
            return {
                "gain_type": "STCG",
                "holding_months": holding_months,
                "gain_amount": gain,
                "tax_rate": CG_LISTED_EQUITY_STCG_RATE,
                "tax_amount": tax,
                "section": "111A",
                "notes": "STCG u/s 111A at 20% (increased from 15% in Budget 2024).",
            }

    if asset_type == "debt_mf":
        tax = round(gain * slab_rate)
        return {
            "gain_type": "SLAB_RATE",
            "holding_months": holding_months,
            "gain_amount": gain,
            "tax_rate": slab_rate,
            "tax_amount": tax,
            "notes": "Debt MF (purchased on/after April 1, 2023) taxed at slab rate. No LTCG benefit.",
        }

    if asset_type == "real_estate":
        if holding_months >= CG_REAL_ESTATE_LTCG_HOLDING_MONTHS:
            tax = round(gain * CG_REAL_ESTATE_LTCG_RATE)
            return {
                "gain_type": "LTCG",
                "holding_months": holding_months,
                "gain_amount": gain,
                "tax_rate": CG_REAL_ESTATE_LTCG_RATE,
                "tax_amount": tax,
                "section": "112",
                "notes": "Real estate LTCG at 12.5% without indexation (Budget 2024). For property acquired before July 23, 2024, compare with 20% + indexation and choose lower.",
            }
        else:
            tax = round(gain * slab_rate)
            return {
                "gain_type": "STCG",
                "gain_amount": gain,
                "tax_rate": slab_rate,
                "tax_amount": tax,
                "notes": "Real estate STCG taxed at slab rate.",
            }

    # Gold, default
    if holding_months >= 24:
        tax = round(gain * CG_GOLD_PHYSICAL_LTCG_RATE)
        return {
            "gain_type": "LTCG",
            "gain_amount": gain,
            "tax_rate": CG_GOLD_PHYSICAL_LTCG_RATE,
            "tax_amount": tax,
            "notes": "Gold LTCG at 12.5% without indexation (Budget 2024).",
        }
    else:
        tax = round(gain * slab_rate)
        return {
            "gain_type": "STCG",
            "gain_amount": gain,
            "tax_rate": slab_rate,
            "tax_amount": tax,
            "notes": "Gold STCG taxed at slab rate.",
        }


def _run_deduction_utilization(args: dict) -> dict:
    from app.tax_engine.constants import (
        SEC_80C_LIMIT, SEC_80CCD_1B_LIMIT,
        SEC_80D_SELF_GENERAL, SEC_80D_SELF_SENIOR,
        SEC_80D_PARENTS_GENERAL, SEC_80D_PARENTS_SENIOR,
    )
    from app.tax_engine.utils import is_senior

    age_category = args.get("age_category", "general")
    is_parents_senior = bool(args.get("is_parents_senior", False))

    total_80c = sum(float(args.get(k, 0)) for k in [
        "ppf", "elss", "lic_premium", "fd_5yr", "nsc", "sukanya_samriddhi",
        "tuition_fees", "home_loan_principal", "employee_pf_contribution", "other_80c",
    ])
    claimed_80c = min(total_80c, SEC_80C_LIMIT)
    remaining_80c = max(0, SEC_80C_LIMIT - total_80c)

    nps_additional = float(args.get("nps_additional", 0))
    remaining_80ccd_1b = max(0, SEC_80CCD_1B_LIMIT - nps_additional)

    self_limit = SEC_80D_SELF_SENIOR if is_senior(age_category) else SEC_80D_SELF_GENERAL
    parents_limit = SEC_80D_PARENTS_SENIOR if is_parents_senior else SEC_80D_PARENTS_GENERAL
    claimed_80d_self = min(float(args.get("health_insurance_self", 0)), self_limit)
    claimed_80d_parents = min(float(args.get("health_insurance_parents", 0)), parents_limit)

    return {
        "80C": {
            "invested": total_80c,
            "claimed": claimed_80c,
            "limit": SEC_80C_LIMIT,
            "remaining": remaining_80c,
            "tax_saving_at_30pct": round(remaining_80c * 0.30 * 1.04),  # incl. cess
        },
        "80CCD_1B_NPS": {
            "invested": nps_additional,
            "claimed": min(nps_additional, SEC_80CCD_1B_LIMIT),
            "limit": SEC_80CCD_1B_LIMIT,
            "remaining": remaining_80ccd_1b,
            "note": "Available in BOTH Old and New regime",
            "tax_saving_at_30pct": round(remaining_80ccd_1b * 0.30 * 1.04),
        },
        "80D_self": {
            "invested": float(args.get("health_insurance_self", 0)),
            "claimed": claimed_80d_self,
            "limit": self_limit,
            "remaining": max(0, self_limit - float(args.get("health_insurance_self", 0))),
        },
        "80D_parents": {
            "invested": float(args.get("health_insurance_parents", 0)),
            "claimed": claimed_80d_parents,
            "limit": parents_limit,
            "remaining": max(0, parents_limit - float(args.get("health_insurance_parents", 0))),
        },
    }


def _run_get_deadlines(args: dict) -> dict:
    today = date.today()
    current_year = today.year

    # All key dates for current FY (April to March)
    # Determine financial year
    if today.month >= 4:
        fy_start_year = current_year
    else:
        fy_start_year = current_year - 1

    deadlines = [
        {
            "date": f"{fy_start_year}-06-15",
            "description": "Advance Tax - 1st installment (15% cumulative)",
            "section": "Section 234C",
        },
        {
            "date": f"{fy_start_year}-09-15",
            "description": "Advance Tax - 2nd installment (45% cumulative)",
            "section": "Section 234C",
        },
        {
            "date": f"{fy_start_year}-12-15",
            "description": "Advance Tax - 3rd installment (75% cumulative)",
            "section": "Section 234C",
        },
        {
            "date": f"{fy_start_year + 1}-03-15",
            "description": "Advance Tax - 4th installment (100% cumulative)",
            "section": "Section 234C",
        },
        {
            "date": f"{fy_start_year + 1}-03-31",
            "description": "Last date for FY tax-saving investments (80C, 80D, NPS, etc.)",
            "section": "Sections 80C, 80CCD, 80D",
        },
        {
            "date": f"{fy_start_year + 1}-07-31",
            "description": f"ITR filing deadline for AY{fy_start_year + 1}-{str(fy_start_year + 2)[-2:]} (non-audit)",
            "section": "Section 139(1)",
        },
        {
            "date": f"{fy_start_year + 1}-10-31",
            "description": f"ITR filing deadline for AY{fy_start_year + 1}-{str(fy_start_year + 2)[-2:]} (audit cases)",
            "section": "Section 139(1)",
        },
    ]

    upcoming = []
    for d in deadlines:
        deadline_date = date.fromisoformat(d["date"])
        if deadline_date >= today:
            days_remaining = (deadline_date - today).days
            upcoming.append({**d, "days_remaining": days_remaining})

    upcoming.sort(key=lambda x: x["date"])
    return {
        "today": today.isoformat(),
        "financial_year": f"FY{fy_start_year}-{str(fy_start_year + 1)[-2:]}",
        "upcoming_deadlines": upcoming[:5],  # Next 5 deadlines
    }
