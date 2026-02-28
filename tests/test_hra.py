"""Tests for HRA exemption computation."""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.tax_engine.hra import compute_hra_exemption
from app.tax_engine.models import HRAInput


class TestHRAExemption:

    def _make_input(self, basic, hra, rent, is_metro=False, da=0):
        return HRAInput(
            basic_salary=basic,
            dearness_allowance=da,
            hra_received=hra,
            annual_rent_paid=rent,
            is_metro=is_metro,
        )

    def test_no_rent_paid(self):
        """If no rent is paid, no HRA exemption."""
        inp = self._make_input(basic=600_000, hra=240_000, rent=0)
        result = compute_hra_exemption(inp)
        # option_b = rent - 10% = -60000 -> clamped to 0
        assert result["exempt_amount"] == 0
        assert result["taxable_hra"] == 240_000

    def test_non_metro_standard_case(self):
        """
        Basic: 6L, HRA: 2.4L, Rent: 1.8L, non-metro
        (a) HRA = 2.4L
        (b) Rent - 10% Basic = 1.8L - 60K = 1.2L
        (c) 40% Basic = 2.4L
        Exempt = min(2.4L, 1.2L, 2.4L) = 1.2L
        """
        inp = self._make_input(basic=600_000, hra=240_000, rent=180_000, is_metro=False)
        result = compute_hra_exemption(inp)
        assert result["exempt_amount"] == 120_000
        assert result["taxable_hra"] == 120_000
        assert result["breakdown"]["limiting_factor"] == "rent_minus_10pct"

    def test_metro_standard_case(self):
        """
        Basic: 6L, HRA: 2.4L, Rent: 3L, metro
        (a) 2.4L
        (b) 3L - 60K = 2.4L
        (c) 50% * 6L = 3L
        Exempt = min(2.4L, 2.4L, 3L) = 2.4L (full HRA exempt)
        """
        inp = self._make_input(basic=600_000, hra=240_000, rent=300_000, is_metro=True)
        result = compute_hra_exemption(inp)
        assert result["exempt_amount"] == 240_000
        assert result["taxable_hra"] == 0

    def test_high_hra_low_rent(self):
        """
        Basic: 10L, HRA: 5L, Rent: 1.2L, non-metro
        (a) 5L
        (b) 1.2L - 1L = 20K
        (c) 40% * 10L = 4L
        Exempt = 20K
        """
        inp = self._make_input(basic=1_000_000, hra=500_000, rent=120_000, is_metro=False)
        result = compute_hra_exemption(inp)
        assert result["exempt_amount"] == 20_000
        assert result["breakdown"]["limiting_factor"] == "rent_minus_10pct"

    def test_with_da(self):
        """DA included in salary base."""
        inp = self._make_input(basic=500_000, hra=200_000, rent=200_000, is_metro=False, da=50_000)
        result = compute_hra_exemption(inp)
        # salary = 5.5L
        # (a) 2L | (b) 2L - 55K = 1.45L | (c) 40% * 5.5L = 2.2L
        assert result["exempt_amount"] == 145_000
