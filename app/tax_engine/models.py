"""
Pydantic models for the tax engine. All amounts in INR.
"""
from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field, model_validator


class SalaryInput(BaseModel):
    basic_salary: float = Field(0, ge=0, description="Annual basic salary")
    hra_received: float = Field(0, ge=0, description="Annual HRA received from employer")
    dearness_allowance: float = Field(0, ge=0, description="Annual DA (only portion forming part of retirement benefits)")
    special_allowance: float = Field(0, ge=0, description="Annual special allowance")
    lta: float = Field(0, ge=0, description="Annual Leave Travel Allowance received")
    bonus: float = Field(0, ge=0, description="Annual bonus/performance pay")
    perquisites_value: float = Field(0, ge=0, description="Value of perquisites (car, accommodation, etc.)")
    employer_pf_contribution: float = Field(0, ge=0, description="Employer PF contribution per year")
    employer_nps_contribution: float = Field(0, ge=0, description="Employer NPS contribution per year (80CCD(2))")
    professional_tax: float = Field(0, ge=0, description="Professional tax deducted per year")
    lta_exemption_claimed: float = Field(0, ge=0, description="Exempt LTA (block period, actual travel bills)")


class OtherIncomeInput(BaseModel):
    savings_interest: float = Field(0, ge=0, description="Savings account interest (for 80TTA/80TTB)")
    fd_interest: float = Field(0, ge=0, description="FD/RD/other deposit interest")
    rental_income_gross: float = Field(0, ge=0, description="Gross annual rental income")
    home_loan_interest_let_out: float = Field(0, ge=0, description="Home loan interest on let-out property")
    family_pension: float = Field(0, ge=0, description="Family pension received")
    other_income: float = Field(0, ge=0, description="Other miscellaneous income")


class DeductionInput(BaseModel):
    # --- Old regime deductions ---
    # 80C (aggregate limit 1.5L)
    ppf: float = Field(0, ge=0)
    elss: float = Field(0, ge=0)
    lic_premium: float = Field(0, ge=0)
    fd_5yr: float = Field(0, ge=0, description="5-year tax-saving FD")
    nsc: float = Field(0, ge=0, description="National Savings Certificate")
    sukanya_samriddhi: float = Field(0, ge=0)
    scss: float = Field(0, ge=0, description="Senior Citizens Savings Scheme")
    tuition_fees: float = Field(0, ge=0, description="Tuition fees for up to 2 children")
    home_loan_principal: float = Field(0, ge=0, description="Home loan principal repayment")
    employee_pf_contribution: float = Field(0, ge=0, description="Employee EPF contribution")
    employee_nps_self: float = Field(0, ge=0, description="Self NPS contribution (u/s 80CCD(1), within 80C cap)")
    ulip: float = Field(0, ge=0, description="ULIP premium")
    other_80c: float = Field(0, ge=0, description="Other 80C eligible investments")

    # 80CCD(1B) - additional NPS (both regimes)
    nps_additional: float = Field(0, ge=0, description="Additional NPS contribution u/s 80CCD(1B) - both regimes")

    # 80D - Medical insurance
    health_insurance_self: float = Field(0, ge=0, description="Health insurance premium for self, spouse, children")
    health_insurance_parents: float = Field(0, ge=0, description="Health insurance premium for parents")
    preventive_health_check: float = Field(0, ge=0, description="Preventive health checkup (within 80D limit)")
    medical_expenditure_parents_senior: float = Field(0, ge=0, description="Medical expenditure for uninsured senior parents")

    # 80E - Education loan interest (old regime)
    education_loan_interest: float = Field(0, ge=0)

    # 80G - Donations (old regime)
    donation_100pct: float = Field(0, ge=0, description="Donations eligible for 100% deduction (PM Relief etc.)")
    donation_50pct: float = Field(0, ge=0, description="Donations eligible for 50% deduction (subject to 10% GTI)")

    # 80TTA / 80TTB - Interest income (old regime)
    savings_interest_deduction: float = Field(0, ge=0, description="For 80TTA (non-senior) or 80TTB (senior)")

    # Section 24(b) - Home loan interest (old regime)
    home_loan_interest_self_occupied: float = Field(0, ge=0, description="Home loan interest on self-occupied property")

    # 80GG - Rent paid when no HRA (old regime)
    rent_paid_80gg: float = Field(0, ge=0, description="Annual rent paid when no HRA from employer")


class HRAInput(BaseModel):
    basic_salary: float = Field(..., gt=0)
    dearness_allowance: float = Field(0, ge=0)
    hra_received: float = Field(..., ge=0)
    annual_rent_paid: float = Field(..., ge=0)
    is_metro: bool = Field(..., description="True if city is Delhi, Mumbai, Kolkata, or Chennai")


class UserProfile(BaseModel):
    age_category: str = Field("general", description="'general', 'senior' (60-80), or 'super_senior' (80+)")
    city_type: str = Field("non_metro", description="'metro' or 'non_metro'")
    is_parents_senior: bool = Field(False, description="Are parents senior citizens (60+)?")
    salary: SalaryInput = Field(default_factory=SalaryInput)
    deductions: DeductionInput = Field(default_factory=DeductionInput)
    other_income: OtherIncomeInput = Field(default_factory=OtherIncomeInput)
    annual_rent_paid: float = Field(0, ge=0, description="Annual rent paid (for HRA calculation)")
    preferred_regime: str = Field("auto", description="'old', 'new', or 'auto'")

    @model_validator(mode="after")
    def validate_age_category(self) -> "UserProfile":
        valid = {"general", "senior", "super_senior"}
        if self.age_category not in valid:
            raise ValueError(f"age_category must be one of {valid}")
        return self

    @model_validator(mode="after")
    def validate_city_type(self) -> "UserProfile":
        valid = {"metro", "non_metro"}
        if self.city_type not in valid:
            raise ValueError(f"city_type must be one of {valid}")
        return self


class SlabBreakdown(BaseModel):
    slab_range: str
    rate: float
    income_in_slab: float
    tax_in_slab: float


class TaxBreakdown(BaseModel):
    taxable_income: float
    slab_breakdowns: list[SlabBreakdown]
    tax_before_rebate: float
    rebate_87a: float
    tax_after_rebate: float
    surcharge: float
    cess: float
    total_tax: float
    effective_rate: float  # total_tax / gross_income


class DeductionSummary(BaseModel):
    # 80C
    sec_80c_investments: float
    sec_80c_claimed: float
    sec_80c_limit: float
    sec_80c_remaining: float
    # 80CCD
    sec_80ccd_1b_claimed: float
    sec_80ccd_1b_remaining: float
    sec_80ccd_2_claimed: float
    # 80D
    sec_80d_total_claimed: float
    sec_80d_limit: float
    # Other
    sec_80e_claimed: float
    sec_80g_claimed: float
    sec_80tta_ttb_claimed: float
    sec_24b_claimed: float
    hra_exemption: float
    standard_deduction: float
    total_deductions: float


class RegimeResult(BaseModel):
    regime: str  # 'old' or 'new'
    gross_salary: float
    hra_exemption: float
    standard_deduction: float
    deductions_claimed: DeductionSummary
    gross_total_income: float
    total_deductions: float
    taxable_income: float
    tax_breakdown: TaxBreakdown


class RegimeComparisonResult(BaseModel):
    old_regime: RegimeResult
    new_regime: RegimeResult
    recommended_regime: str  # 'old' or 'new'
    tax_savings: float  # positive means old regime saves, negative means new regime saves
    savings_in_favor_of: str  # 'old' or 'new'
    breakeven_deduction: Optional[float] = None  # deduction amount where both are equal
    summary: str  # Human-readable recommendation
