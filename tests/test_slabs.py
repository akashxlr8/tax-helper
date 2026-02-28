"""
Tests for tax slab computation (Old and New regime).
All expected values are manually verified against IT Department publications.
"""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.tax_engine.slabs import compute_tax_for_regime


class TestNewRegimeSlabs:
    """FY 2024-25 New Regime (Budget 2024 slabs)."""

    def test_zero_income(self):
        result = compute_tax_for_regime(0, "new")
        assert result.total_tax == 0

    def test_income_within_nil_slab(self):
        # 3L exactly: nil
        result = compute_tax_for_regime(300_000, "new")
        assert result.tax_before_rebate == 0
        assert result.total_tax == 0

    def test_income_at_rebate_threshold(self):
        # 7L in new regime: 87A rebate applies, tax = 0
        # Tax without rebate: 3L-7L = 4L * 5% = 20,000
        result = compute_tax_for_regime(700_000, "new")
        assert result.tax_before_rebate == 20_000
        assert result.rebate_87a == 20_000
        assert result.tax_after_rebate == 0
        assert result.total_tax == 0

    def test_income_above_rebate_threshold(self):
        # 7.5L: no rebate
        # 3L-7L = 4L * 5% = 20,000
        # 7L-7.5L = 50K * 10% = 5,000
        # Total: 25,000 + 4% cess = 26,000
        result = compute_tax_for_regime(750_000, "new")
        assert result.tax_before_rebate == 25_000
        assert result.rebate_87a == 0
        assert result.cess == 1_000
        assert result.total_tax == 26_000

    def test_income_10_lakh(self):
        # 3L-7L = 4L * 5% = 20,000
        # 7L-10L = 3L * 10% = 30,000
        # Total: 50,000 + 4% cess = 52,000
        result = compute_tax_for_regime(1_000_000, "new")
        assert result.tax_before_rebate == 50_000
        assert result.cess == 2_000
        assert result.total_tax == 52_000

    def test_income_12_lakh(self):
        # 3L-7L: 20,000 | 7L-10L: 30,000 | 10L-12L: 30,000 = 80,000
        # 4% cess: 3,200 | Total: 83,200
        result = compute_tax_for_regime(1_200_000, "new")
        assert result.tax_before_rebate == 80_000
        assert result.total_tax == 83_200

    def test_income_15_lakh(self):
        # Added to previous: 12L-15L = 3L * 20% = 60,000
        # Total before cess: 80,000 + 60,000 = 1,40,000
        # Cess: 5,600 | Total: 1,45,600
        result = compute_tax_for_regime(1_500_000, "new")
        assert result.tax_before_rebate == 140_000
        assert result.total_tax == 145_600

    def test_income_20_lakh(self):
        # 15L+ : 5L * 30% = 1,50,000
        # Total before cess: 140,000 + 150,000 = 290,000
        # Cess: 11,600 | Total: 301,600
        result = compute_tax_for_regime(2_000_000, "new")
        assert result.tax_before_rebate == 290_000
        assert result.total_tax == 301_600


class TestOldRegimeSlabs:
    """FY 2024-25 Old Regime."""

    def test_below_exemption(self):
        result = compute_tax_for_regime(200_000, "old", "general")
        assert result.total_tax == 0

    def test_rebate_at_5_lakh(self):
        # 5L: 2.5L-5L = 2.5L * 5% = 12,500
        # 87A rebate = 12,500 | Tax = 0
        result = compute_tax_for_regime(500_000, "old", "general")
        assert result.tax_before_rebate == 12_500
        assert result.rebate_87a == 12_500
        assert result.total_tax == 0

    def test_income_above_rebate_old(self):
        # 5.5L: 12,500 + 50K * 20% = 12,500 + 10,000 = 22,500
        # No rebate (above 5L)
        # Cess: 900 | Total: 23,400
        result = compute_tax_for_regime(550_000, "old", "general")
        assert result.tax_before_rebate == 22_500
        assert result.rebate_87a == 0
        assert result.total_tax == 23_400

    def test_income_10_lakh_old(self):
        # 2.5L-5L: 12,500 | 5L-10L: 1,00,000 = 1,12,500
        # Cess: 4,500 | Total: 1,17,000
        result = compute_tax_for_regime(1_000_000, "old", "general")
        assert result.tax_before_rebate == 112_500
        assert result.total_tax == 117_000

    def test_income_15_lakh_old(self):
        # 10L+: 5L * 30% = 1,50,000
        # Total before cess: 262,500
        # Cess: 10,500 | Total: 273,000
        result = compute_tax_for_regime(1_500_000, "old", "general")
        assert result.tax_before_rebate == 262_500
        assert result.total_tax == 273_000

    def test_senior_citizen_nil_slab(self):
        # Senior: nil up to 3L
        result = compute_tax_for_regime(300_000, "old", "senior")
        assert result.total_tax == 0

    def test_senior_at_5_lakh(self):
        # Senior: 3L-5L = 2L * 5% = 10,000 | 87A rebate = 10,000 | Tax = 0
        result = compute_tax_for_regime(500_000, "old", "senior")
        assert result.total_tax == 0

    def test_super_senior_nil_slab(self):
        # Super senior: nil up to 5L
        result = compute_tax_for_regime(500_000, "old", "super_senior")
        assert result.total_tax == 0

    def test_super_senior_above_5_lakh(self):
        # 6L: 1L * 20% = 20,000 | Cess: 800 | Total: 20,800
        result = compute_tax_for_regime(600_000, "old", "super_senior")
        assert result.tax_before_rebate == 20_000
        assert result.total_tax == 20_800


class TestSurcharge:
    """Surcharge computation."""

    def test_no_surcharge_below_50l(self):
        result = compute_tax_for_regime(4_000_000, "old", "general")
        assert result.surcharge == 0

    def test_10pct_surcharge_above_50l(self):
        # 60L income: old regime
        result = compute_tax_for_regime(6_000_000, "old", "general")
        assert result.surcharge > 0
        # Verify surcharge is 10% of tax
        assert abs(result.surcharge - result.tax_after_rebate * 0.10) <= 1
