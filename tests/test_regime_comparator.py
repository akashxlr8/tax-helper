"""
Tests for Old vs New regime comparison.
Expected values verified against published examples.
"""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.tax_engine import compare_regimes, UserProfile, SalaryInput, DeductionInput


def make_profile(
    basic=0, hra=0, special=0, bonus=0, da=0, lta=0,
    ppf=0, elss=0, epf=0, lic=0, nps_add=0,
    hi_self=0, hi_parents=0,
    rent=0, city="non_metro", age="general", parents_senior=False,
    employer_nps=0,
):
    salary = SalaryInput(
        basic_salary=basic,
        hra_received=hra,
        special_allowance=special,
        bonus=bonus,
        dearness_allowance=da,
        lta=lta,
        employer_nps_contribution=employer_nps,
    )
    deductions = DeductionInput(
        ppf=ppf, elss=elss, employee_pf_contribution=epf, lic_premium=lic,
        nps_additional=nps_add,
        health_insurance_self=hi_self,
        health_insurance_parents=hi_parents,
    )
    return UserProfile(
        age_category=age,
        city_type=city,
        is_parents_senior=parents_senior,
        salary=salary,
        deductions=deductions,
        annual_rent_paid=rent,
    )


class TestRegimeComparison:

    def test_low_income_no_deductions(self):
        """5L income, no deductions: both regimes should give 0 tax (87A rebate)."""
        profile = make_profile(basic=500_000)
        result = compare_regimes(profile)
        # Old regime: 5L gross - 50K std = 4.5L taxable -> 10K tax, but rebate applies? No, rebate threshold is 5L net
        # Actually: 4.5L < 5L, so rebate applies: tax = 0
        assert result.old_regime.tax_breakdown.total_tax == 0
        # New regime: 5L - 75K std = 4.25L < 7L -> rebate - tax = 0
        assert result.new_regime.tax_breakdown.total_tax == 0

    def test_7_lakh_new_regime_wins(self):
        """7L gross income, new regime should win (rebate to 0)."""
        profile = make_profile(basic=700_000)
        result = compare_regimes(profile)
        # New regime: 7L - 75K std = 6.25L < 7L -> rebate -> tax = 0
        assert result.new_regime.tax_breakdown.total_tax == 0
        # Old regime: 7L - 50K std = 6.5L -> tax = 12500 + 1.5L*20% = 12500 + 10000 = wait
        # 6.5L: 2.5-5L = 12500, 5L-6.5L = 30000 -> 42500, no rebate (6.5L > 5L) -> cess = 1700 -> 44200
        assert result.old_regime.tax_breakdown.total_tax > 0
        assert result.recommended_regime == "new"

    def test_high_deductions_old_regime_wins(self):
        """
        20L income in metro with max deductions:
        HRA 5L (metro, high rent), 80C 1.5L, 80CCD(1B) 50K, 80D 50K, home loan 2L.
        Old regime clearly wins due to large deductions reducing taxable income significantly.
        """
        from app.tax_engine.models import DeductionInput, SalaryInput
        salary = SalaryInput(
            basic_salary=1_000_000,
            hra_received=600_000,
            special_allowance=400_000,
        )
        deductions = DeductionInput(
            employee_pf_contribution=72_000,
            ppf=78_000,   # Total 80C = 1.5L
            nps_additional=50_000,
            health_insurance_self=50_000,  # Senior self
            home_loan_interest_self_occupied=200_000,  # Sec 24(b)
        )
        from app.tax_engine import UserProfile, compare_regimes
        profile = UserProfile(
            age_category="senior",  # Senior - higher 80D limit
            city_type="metro",
            salary=salary,
            deductions=deductions,
            annual_rent_paid=600_000,  # High metro rent -> large HRA exemption
        )
        result = compare_regimes(profile)
        # Old regime: large HRA + 80C + NPS + 80D + Sec24b reduces taxable income
        # New regime: only 75K std + 50K NPS
        assert result.old_regime.tax_breakdown.total_tax < result.new_regime.tax_breakdown.total_tax
        assert result.recommended_regime == "old"

    def test_no_deductions_new_regime_wins(self):
        """12L income with NO deductions: new regime should win."""
        profile = make_profile(basic=600_000, special=600_000)
        result = compare_regimes(profile)
        # New regime wins when no deductions (only std deduction difference matters)
        # But std deduction new (75K) > old (50K), so new regime always better without other deductions
        assert result.new_regime.tax_breakdown.total_tax <= result.old_regime.tax_breakdown.total_tax
        assert result.recommended_regime == "new"

    def test_gross_salary_computed_correctly(self):
        """Gross salary = all components summed."""
        profile = make_profile(basic=600_000, hra=200_000, special=100_000, bonus=50_000)
        result = compare_regimes(profile)
        assert result.old_regime.gross_salary == 950_000

    def test_hra_exemption_only_in_old_regime(self):
        """HRA exemption should be 0 in new regime."""
        profile = make_profile(
            basic=600_000, hra=240_000, rent=180_000, city="non_metro"
        )
        result = compare_regimes(profile)
        assert result.old_regime.hra_exemption > 0
        assert result.new_regime.hra_exemption == 0

    def test_standard_deduction_difference(self):
        """New regime std deduction (75K) > old regime (50K)."""
        profile = make_profile(basic=600_000)
        result = compare_regimes(profile)
        assert result.old_regime.deductions_claimed.standard_deduction == 50_000
        assert result.new_regime.deductions_claimed.standard_deduction == 75_000

    def test_nps_available_in_both_regimes(self):
        """80CCD(1B) NPS deduction should be claimed in both regimes."""
        profile = make_profile(basic=800_000, nps_add=50_000)
        result = compare_regimes(profile)
        assert result.old_regime.deductions_claimed.sec_80ccd_1b_claimed == 50_000
        assert result.new_regime.deductions_claimed.sec_80ccd_1b_claimed == 50_000

    def test_80c_not_available_in_new_regime(self):
        """80C deductions should only apply in old regime."""
        profile = make_profile(basic=800_000, ppf=150_000)
        result = compare_regimes(profile)
        assert result.old_regime.deductions_claimed.sec_80c_claimed == 150_000
        assert result.new_regime.deductions_claimed.sec_80c_claimed == 0


class TestCapitalGainsTool:
    def test_equity_ltcg_within_exemption(self):
        """LTCG of 50K on equity, no prior LTCG: fully exempt."""
        from app.api.tool_executor import execute_tool
        result = execute_tool("compute_capital_gains_tax", {
            "asset_type": "listed_equity",
            "purchase_value": 140_000,
            "sale_value": 190_000,
            "holding_months": 14,
            "existing_ltcg_this_fy": 0,
        })
        assert result["gain_type"] == "LTCG"
        assert result["gain_amount"] == 50_000
        assert result["tax_amount"] == 0  # Within 1.25L exemption

    def test_equity_stcg_rate(self):
        """STCG on equity: 20%."""
        from app.api.tool_executor import execute_tool
        result = execute_tool("compute_capital_gains_tax", {
            "asset_type": "listed_equity",
            "purchase_value": 100_000,
            "sale_value": 200_000,
            "holding_months": 6,
        })
        assert result["gain_type"] == "STCG"
        assert result["gain_amount"] == 100_000
        assert result["tax_amount"] == 20_000  # 20%

    def test_crypto_30pct(self):
        """Crypto: always 30%."""
        from app.api.tool_executor import execute_tool
        result = execute_tool("compute_capital_gains_tax", {
            "asset_type": "crypto",
            "purchase_value": 100_000,
            "sale_value": 200_000,
            "holding_months": 24,
        })
        assert result["tax_amount"] == 30_000  # 30% of 1L gain

    def test_capital_loss(self):
        """Loss: no tax, set-off note."""
        from app.api.tool_executor import execute_tool
        result = execute_tool("compute_capital_gains_tax", {
            "asset_type": "listed_equity",
            "purchase_value": 200_000,
            "sale_value": 150_000,
            "holding_months": 15,
        })
        assert result["gain_type"] == "LOSS"
        assert result["tax_amount"] == 0
