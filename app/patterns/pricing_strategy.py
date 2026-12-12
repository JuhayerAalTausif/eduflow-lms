"""Behavioral Pattern: Strategy for dynamic course enrollment pricing."""

from __future__ import annotations

from abc import ABC, abstractmethod


class PricingStrategy(ABC):
    """Abstract strategy for computing final enrollment fee."""

    name: str = "base"

    @abstractmethod
    def calculate_price(self, base_price: float, existing_enrollments: int = 0) -> float:
        """Compute final price given base course price and prior student enrollments."""


class StandardPricing(PricingStrategy):
    name = "standard"

    def calculate_price(self, base_price: float, existing_enrollments: int = 0) -> float:
        return round(max(0.0, float(base_price)), 2)


class PercentageDiscountPricing(PricingStrategy):
    def __init__(self, discount_percent: float = 20.0) -> None:
        if not 0 <= discount_percent <= 100:
            raise ValueError("Discount percentage must be between 0 and 100.")
        self.discount_percent = discount_percent
        self.name = f"discount{int(discount_percent)}"

    def calculate_price(self, base_price: float, existing_enrollments: int = 0) -> float:
        discounted = base_price * (1.0 - self.discount_percent / 100.0)
        return round(max(0.0, discounted), 2)


class BundlePricing(PricingStrategy):
    """Loyalty bundle: 30% off for returning students, 10% off for first-time learners."""

    name = "bundle"

    def calculate_price(self, base_price: float, existing_enrollments: int = 0) -> float:
        factor = 0.70 if existing_enrollments >= 1 else 0.90
        return round(max(0.0, base_price * factor), 2)


class ScholarshipPricing(PricingStrategy):
    name = "scholarship"

    def calculate_price(self, base_price: float, existing_enrollments: int = 0) -> float:
        return 0.0


STRATEGY_REGISTRY: dict[str, PricingStrategy] = {
    "standard": StandardPricing(),
    "discount20": PercentageDiscountPricing(20.0),
    "bundle": BundlePricing(),
    "scholarship": ScholarshipPricing(),
}


def resolve_pricing_strategy(name: str) -> PricingStrategy:
    key = name.strip().lower()
    strategy = STRATEGY_REGISTRY.get(key)
    if strategy is None:
        supported = ", ".join(sorted(STRATEGY_REGISTRY))
        raise ValueError(f"Unknown pricing strategy '{name}'. Supported: {supported}")
    return strategy
