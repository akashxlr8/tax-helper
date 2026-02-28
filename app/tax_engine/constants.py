"""
All Indian Income Tax constants for FY 2024-25 (AY 2025-26).
Reflects Budget 2024 changes. This is the single source of truth.
"""

# ---------------------------------------------------------------------------
# Tax Slabs (annual income in INR)
# Each entry: (upper_limit, rate). Use float('inf') for the topmost slab.
# ---------------------------------------------------------------------------

OLD_REGIME_SLABS_GENERAL = [
    (250_000, 0.00),
    (500_000, 0.05),
    (1_000_000, 0.20),
    (float("inf"), 0.30),
]

OLD_REGIME_SLABS_SENIOR = [  # 60 to <80 years
    (300_000, 0.00),
    (500_000, 0.05),
    (1_000_000, 0.20),
    (float("inf"), 0.30),
]

OLD_REGIME_SLABS_SUPER_SENIOR = [  # 80+ years
    (500_000, 0.00),
    (1_000_000, 0.20),
    (float("inf"), 0.30),
]

# New Regime slabs - revised in Budget 2024 (same for all age categories)
NEW_REGIME_SLABS = [
    (300_000, 0.00),
    (700_000, 0.05),
    (1_000_000, 0.10),
    (1_200_000, 0.15),
    (1_500_000, 0.20),
    (float("inf"), 0.30),
]

# ---------------------------------------------------------------------------
# Standard Deduction (Budget 2024 increased new regime to 75K)
# ---------------------------------------------------------------------------
STANDARD_DEDUCTION_OLD = 50_000
STANDARD_DEDUCTION_NEW = 75_000  # Increased from 50K in Budget 2024

# ---------------------------------------------------------------------------
# Section 87A Rebate
# Rebate = full tax LIABILITY (before cess) if income <= threshold.
# If tax > max_rebate, rebate = max_rebate (marginal cases).
# ---------------------------------------------------------------------------
REBATE_87A_OLD_THRESHOLD = 500_000      # Income up to 5L (old regime)
REBATE_87A_OLD_MAX = 12_500
REBATE_87A_NEW_THRESHOLD = 700_000      # Income up to 7L (new regime)
REBATE_87A_NEW_MAX = 25_000

# NOTE: 87A rebate does NOT apply to special rate incomes like
# STCG u/s 111A (20%), LTCG u/s 112A (12.5%), crypto u/s 115BBH.

# ---------------------------------------------------------------------------
# Surcharge Rates (applied on Income Tax)
# Format: (upper_income_limit, surcharge_rate)
# ---------------------------------------------------------------------------
SURCHARGE_SLABS = [
    (5_000_000, 0.00),       # Up to 50L: Nil
    (10_000_000, 0.10),      # 50L to 1Cr: 10%
    (20_000_000, 0.15),      # 1Cr to 2Cr: 15%
    (50_000_000, 0.25),      # 2Cr to 5Cr: 25%
    (float("inf"), 0.37),    # Above 5Cr: 37% (OLD regime only)
]

# New regime caps surcharge at 25% (Budget 2023 change, continued in 2024)
NEW_REGIME_MAX_SURCHARGE = 0.25

# ---------------------------------------------------------------------------
# Health and Education Cess
# ---------------------------------------------------------------------------
CESS_RATE = 0.04  # 4% on (income tax + surcharge)

# ---------------------------------------------------------------------------
# Section 80C and Sub-Deductions
# ---------------------------------------------------------------------------
SEC_80C_LIMIT = 150_000  # Aggregate limit for all 80C investments
SEC_80CCC_LIMIT = 150_000  # Pension fund, within 80C limit
SEC_80CCD_1_LIMIT_PCT = 0.10  # Employee NPS: up to 10% of salary (within 80C)

# 80CCD(1B): Additional NPS deduction over and above 80C
SEC_80CCD_1B_LIMIT = 50_000  # Available in BOTH regimes

# 80CCD(2): Employer NPS contribution - available in BOTH regimes
SEC_80CCD_2_LIMIT_PCT = 0.14  # Up to 14% of salary (Budget 2024, was 10%)

# ---------------------------------------------------------------------------
# Section 80D - Medical Insurance
# ---------------------------------------------------------------------------
SEC_80D_SELF_GENERAL = 25_000    # Self + spouse + children (non-senior)
SEC_80D_SELF_SENIOR = 50_000     # Self is senior citizen (60+)
SEC_80D_PARENTS_GENERAL = 25_000  # Parents are non-senior
SEC_80D_PARENTS_SENIOR = 50_000  # Parents are senior citizen (60+)
SEC_80D_PREVENTIVE_HEALTH_CHECK = 5_000  # Within above limits

# ---------------------------------------------------------------------------
# Section 80D - Medical Expenditure (for uninsured senior citizens)
# ---------------------------------------------------------------------------
SEC_80D_MEDICAL_EXPENDITURE_SENIOR = 50_000  # If no health insurance

# ---------------------------------------------------------------------------
# Other Section 80 Limits
# ---------------------------------------------------------------------------
SEC_80E_LIMIT = float("inf")  # Education loan interest - no limit
SEC_80E_MAX_YEARS = 8          # Maximum 8 assessment years

SEC_80G_100PCT_LIMIT = float("inf")  # PM National Relief Fund etc - no limit
SEC_80G_50PCT_GTI_LIMIT_PCT = 0.10   # 50% donations: limited to 10% of GTI

SEC_80TTA_LIMIT = 10_000   # Savings account interest (non-senior)
SEC_80TTB_LIMIT = 50_000   # All interest income (senior citizens only)

SEC_80GG_MONTHLY_LIMIT = 5_000  # Rent paid (no HRA from employer), max 5K/month
SEC_80GG_ANNUAL_LIMIT = 60_000  # = 5000 * 12

SEC_24B_SELF_OCCUPIED = 200_000  # Home loan interest (self-occupied, old regime)
# Let-out property: No cap on interest deduction

# Professional Tax - deductible from salary income
PROFESSIONAL_TAX_MAX = 2_500  # Max deductible per year (Section 16(iii))

# ---------------------------------------------------------------------------
# HRA Exemption Constants (Section 10(13A))
# ---------------------------------------------------------------------------
HRA_METRO_PCT = 0.50    # 50% of (Basic + DA) for metro cities
HRA_NON_METRO_PCT = 0.40  # 40% of (Basic + DA) for non-metro
HRA_SALARY_DEDUCTION_PCT = 0.10  # Rent paid minus 10% of salary

# Metro cities for HRA: Delhi, Mumbai, Kolkata, Chennai
HRA_METRO_CITIES = {"delhi", "mumbai", "kolkata", "chennai"}

# ---------------------------------------------------------------------------
# Capital Gains Rates (Post-Budget 2024)
# ---------------------------------------------------------------------------

# Listed equity shares & equity-oriented mutual funds
CG_LISTED_EQUITY_STCG_RATE = 0.20    # Section 111A - was 15% pre-Budget 2024
CG_LISTED_EQUITY_LTCG_RATE = 0.125   # Section 112A - was 10% pre-Budget 2024
CG_LTCG_EQUITY_EXEMPTION = 125_000   # Annual exemption (was 1L, now 1.25L)
CG_EQUITY_LTCG_HOLDING_MONTHS = 12   # > 12 months for LTCG

# Debt mutual funds (purchased on or after April 1, 2023)
# No STCG/LTCG distinction - always taxed at slab rate
CG_DEBT_MF_RATE = "slab_rate"
CG_DEBT_MF_LTCG_HOLDING_MONTHS = 36  # Academically 36 months, but no LTCG benefit

# Real estate
CG_REAL_ESTATE_LTCG_RATE = 0.125     # 12.5% without indexation (Budget 2024)
CG_REAL_ESTATE_LTCG_RATE_WITH_INDEX = 0.20  # 20% with indexation (pre-July 23, 2024)
CG_REAL_ESTATE_LTCG_HOLDING_MONTHS = 24
# Budget 2024 transition: Properties acquired BEFORE July 23, 2024 can choose
# between (a) 12.5% without indexation OR (b) 20% with indexation - whichever lower

# Gold
CG_GOLD_PHYSICAL_LTCG_RATE = 0.125   # 12.5% without indexation (Budget 2024)
CG_GOLD_PHYSICAL_LTCG_HOLDING_MONTHS = 24
CG_GOLD_ETF_LTCG_RATE = 0.125
CG_GOLD_ETF_LTCG_HOLDING_MONTHS = 12  # Treated as listed security

# Sovereign Gold Bonds (SGB)
CG_SGB_MATURITY_EXEMPT = True   # Exempt on maturity (8-year period)
CG_SGB_EXCHANGE_LTCG_RATE = 0.125
CG_SGB_EXCHANGE_LTCG_HOLDING_MONTHS = 12

# Unlisted shares
CG_UNLISTED_SHARES_LTCG_RATE = 0.125  # 12.5% without indexation (Budget 2024)
CG_UNLISTED_SHARES_LTCG_HOLDING_MONTHS = 24

# Crypto / Virtual Digital Assets (VDA)
CG_CRYPTO_RATE = 0.30  # Flat 30% - Section 115BBH
CG_CRYPTO_TDS_RATE = 0.01  # 1% TDS on transfer value

# ---------------------------------------------------------------------------
# Deductions available in New Regime
# ---------------------------------------------------------------------------
NEW_REGIME_ALLOWED_DEDUCTIONS = {
    "standard_deduction",
    "80CCD_2",       # Employer NPS
    "80CCD_1B",      # Self NPS (50K) - allowed in new regime
    "80JJAA",        # Employment generation
    "family_pension",  # 1/3 of family pension or 15K, whichever lower
}

# ---------------------------------------------------------------------------
# Advance Tax Due Dates (% of total tax liability)
# ---------------------------------------------------------------------------
ADVANCE_TAX_SCHEDULE = [
    ("June 15", 0.15),     # 15% by June 15
    ("September 15", 0.45),  # 45% cumulative by Sep 15
    ("December 15", 0.75),   # 75% cumulative by Dec 15
    ("March 15", 1.00),      # 100% cumulative by Mar 15
]

# Section 234C interest for shortfall: 1% per month (3 months for first 3, 1 month for last)

# ---------------------------------------------------------------------------
# Family Pension
# ---------------------------------------------------------------------------
FAMILY_PENSION_DEDUCTION_MAX = 15_000
FAMILY_PENSION_DEDUCTION_PCT = 1 / 3  # 1/3 of family pension

# ---------------------------------------------------------------------------
# Employer PF Contribution - taxable above threshold
# ---------------------------------------------------------------------------
EMPLOYER_PF_TAXABLE_THRESHOLD = 750_000  # Employer PF+NPS+superannuation above 7.5L is perquisite

# ---------------------------------------------------------------------------
# Gratuity (exempt for non-government employees)
# ---------------------------------------------------------------------------
GRATUITY_EXEMPT_MAX = 2_000_000  # 20 lakhs

# ---------------------------------------------------------------------------
# Leave Encashment (on retirement)
# ---------------------------------------------------------------------------
LEAVE_ENCASHMENT_EXEMPT_MAX = 2_500_000  # 25 lakhs (Budget 2023)
