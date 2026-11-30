"""Price Tag formulas (pipelines/fizz/affordability.py) on hand-checkable numbers."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipelines"))
from fizz.affordability import PRODUCTS, receipt  # noqa: E402


def test_receipt_formulas():
    r = receipt(p0=2.00, p1=2.50, i0=100, i1=125, w0=30.0, w1=36.0, litres=2.0)
    assert r["nominal_change"] == pytest.approx(0.25)
    assert r["real_price_1_in_0_dollars"] == pytest.approx(2.00)       # prices rose exactly with the index
    assert r["real_change"] == pytest.approx(0.0)
    assert r["minutes_0"] == pytest.approx(4.0) and r["minutes_1"] == pytest.approx(60 * 2.5 / 36)
    assert r["wage_adjusted_change"] == pytest.approx((2.5 / 36) / (2.0 / 30) - 1)
    assert r["per_litre_1"] == pytest.approx(1.25)


def test_can_volume_is_twelve_us_fluid_ounces():
    assert PRODUCTS["can_12oz"]["litres"] == pytest.approx(0.3549, abs=1e-4)   # BLS: 12 ounces / 354.9 ml


def test_products_with_different_definitions_are_separate():
    sids = [p["series"] for p in PRODUCTS.values()]
    assert len(set(sids)) == len(sids)
