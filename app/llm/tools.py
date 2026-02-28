"""
LLM tool definitions for the tax engine.
These are passed to the LLM as function/tool specs.
The LLM calls them; we execute them and return results.
"""

TOOLS = [
    {
        "name": "compare_tax_regimes",
        "description": (
            "Compare Old vs New income tax regime for the user. "
            "Returns tax liability under both regimes, recommended regime, and savings. "
            "ALWAYS use this tool when a user asks which regime is better, or wants to compute their tax."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "basic_salary": {"type": "number", "description": "Annual basic salary in INR"},
                "hra_received": {"type": "number", "description": "Annual HRA received from employer"},
                "dearness_allowance": {"type": "number", "description": "Annual DA in INR"},
                "special_allowance": {"type": "number", "description": "Annual special allowance in INR"},
                "lta": {"type": "number", "description": "Annual LTA received"},
                "bonus": {"type": "number", "description": "Annual bonus"},
                "employer_nps_contribution": {"type": "number", "description": "Employer NPS contribution per year (for 80CCD(2))"},
                "annual_rent_paid": {"type": "number", "description": "Annual rent paid (for HRA calculation)"},
                "city_type": {"type": "string", "enum": ["metro", "non_metro"], "description": "metro = Delhi/Mumbai/Kolkata/Chennai"},
                "age_category": {"type": "string", "enum": ["general", "senior", "super_senior"]},
                "is_parents_senior": {"type": "boolean", "description": "Are parents 60+ years old?"},
                # 80C investments
                "ppf": {"type": "number"}, "elss": {"type": "number"},
                "lic_premium": {"type": "number"}, "fd_5yr": {"type": "number"},
                "nsc": {"type": "number"}, "sukanya_samriddhi": {"type": "number"},
                "scss": {"type": "number"}, "tuition_fees": {"type": "number"},
                "home_loan_principal": {"type": "number"},
                "employee_pf_contribution": {"type": "number"},
                "other_80c": {"type": "number", "description": "Other 80C investments"},
                # Other deductions
                "nps_additional": {"type": "number", "description": "Additional NPS u/s 80CCD(1B), max 50K, available both regimes"},
                "health_insurance_self": {"type": "number", "description": "Health insurance premium for self/spouse/kids"},
                "health_insurance_parents": {"type": "number", "description": "Health insurance premium for parents"},
                "education_loan_interest": {"type": "number"},
                "donation_100pct": {"type": "number", "description": "Donations for 100% deduction (PM funds etc.)"},
                "donation_50pct": {"type": "number", "description": "Donations for 50% deduction"},
                "savings_interest": {"type": "number", "description": "Savings/FD interest for 80TTA/80TTB"},
                "home_loan_interest_self_occupied": {"type": "number", "description": "Home loan interest u/s 24(b), max 2L"},
            },
            "required": ["basic_salary", "age_category", "city_type"],
        },
    },
    {
        "name": "compute_hra_exemption",
        "description": (
            "Calculate HRA (House Rent Allowance) exemption under Section 10(13A). "
            "Use when user asks about HRA tax benefit or how much rent exemption they get."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "basic_salary": {"type": "number", "description": "Annual basic salary"},
                "dearness_allowance": {"type": "number", "description": "Annual DA forming part of retirement benefits"},
                "hra_received": {"type": "number", "description": "Annual HRA received from employer"},
                "annual_rent_paid": {"type": "number", "description": "Annual rent actually paid"},
                "is_metro": {"type": "boolean", "description": "True for Delhi, Mumbai, Kolkata, Chennai"},
            },
            "required": ["basic_salary", "hra_received", "annual_rent_paid", "is_metro"],
        },
    },
    {
        "name": "compute_capital_gains_tax",
        "description": (
            "Compute capital gains tax on sale of an asset. "
            "Handles equity (STCG 20%, LTCG 12.5%), debt MFs (slab rate), "
            "real estate (12.5% LTCG without indexation, Budget 2024), crypto (30%). "
            "Use when user mentions selling shares, mutual funds, property, or crypto."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "asset_type": {
                    "type": "string",
                    "enum": ["listed_equity", "equity_mf", "debt_mf", "real_estate",
                             "gold_physical", "gold_etf", "sgb", "unlisted_shares", "crypto"],
                },
                "purchase_value": {"type": "number", "description": "Total purchase cost in INR"},
                "sale_value": {"type": "number", "description": "Total sale proceeds in INR"},
                "holding_months": {"type": "integer", "description": "Holding period in months"},
                "existing_ltcg_this_fy": {"type": "number", "description": "Equity LTCG already realized this FY (for exemption calc), default 0"},
                "income_tax_slab_rate": {"type": "number", "description": "User's income tax slab rate (0.05, 0.20, or 0.30) for debt/slab-rate assets"},
            },
            "required": ["asset_type", "purchase_value", "sale_value", "holding_months"],
        },
    },
    {
        "name": "get_deduction_utilization",
        "description": (
            "Show how much of each tax deduction section the user has utilized and what's remaining. "
            "Use when user asks 'how much more can I save' or 'what deductions am I missing'."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "ppf": {"type": "number", "default": 0},
                "elss": {"type": "number", "default": 0},
                "lic_premium": {"type": "number", "default": 0},
                "fd_5yr": {"type": "number", "default": 0},
                "nsc": {"type": "number", "default": 0},
                "sukanya_samriddhi": {"type": "number", "default": 0},
                "tuition_fees": {"type": "number", "default": 0},
                "home_loan_principal": {"type": "number", "default": 0},
                "employee_pf_contribution": {"type": "number", "default": 0},
                "other_80c": {"type": "number", "default": 0},
                "nps_additional": {"type": "number", "default": 0, "description": "80CCD(1B) - amount invested in NPS separately"},
                "health_insurance_self": {"type": "number", "default": 0},
                "health_insurance_parents": {"type": "number", "default": 0},
                "age_category": {"type": "string", "enum": ["general", "senior", "super_senior"]},
                "is_parents_senior": {"type": "boolean", "default": False},
            },
            "required": ["age_category"],
        },
    },
    {
        "name": "get_upcoming_deadlines",
        "description": "Get list of upcoming income tax deadlines (advance tax, ITR filing, investment deadline). Always call this when user asks about tax deadlines or important dates.",
        "parameters": {
            "type": "object",
            "properties": {
                "current_date": {"type": "string", "description": "Today's date in YYYY-MM-DD format"},
            },
            "required": [],
        },
    },
]
