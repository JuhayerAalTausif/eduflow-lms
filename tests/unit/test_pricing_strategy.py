"""TDD unit tests for PricingStrategy (Strategy behavioral pattern)."""

import pytest

from app.patterns.pricing_strategy import (
    BundlePricing,
    PercentageDiscountPricing,
    ScholarshipPricing,
    StandardPricing,
    resolve_pricing_strategy,
)


def test_standard_pricing_returns_full_price():
    assert StandardPricing().calculate_price(100.0, existing_enrollments=0) == 100.0


def test_percentage_discount_pricing():
    strategy = PercentageDiscountPricing(discount_percent=20)
    assert strategy.calculate_price(100.0, existing_enrollments=0) == 80.0


def test_bundle_pricing_gives_higher_discount_for_returning_students():
    strategy = BundlePricing()
    assert strategy.calculate_price(100.0, existing_enrollments=0) == 90.0
    assert strategy.calculate_price(100.0, existing_enrollments=2) == 70.0


def test_scholarship_pricing_waives_fee():
    assert ScholarshipPricing().calculate_price(150.0, existing_enrollments=0) == 0.0


def test_resolve_pricing_strategy_unknown_raises():
    with pytest.raises(ValueError, match="Unknown pricing strategy"):
        resolve_pricing_strategy("crypto_free")
