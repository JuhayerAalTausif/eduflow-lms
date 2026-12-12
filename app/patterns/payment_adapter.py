"""Structural Pattern: Adapter isolating external payment gateway SDKs."""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class PaymentResult:
    success: bool
    transaction_id: str
    message: str


class PaymentGateway(ABC):
    """Target interface expected by EnrollmentService."""

    @abstractmethod
    def charge(self, student_email: str, amount: float, course_title: str) -> PaymentResult:
        """Charge a student and return a normalized PaymentResult."""


class LegacyStripeSDK:
    """Simulated external payment provider with an incompatible API signature."""

    def make_charge(self, email_addr: str, cents: int, memo: str) -> dict[str, str]:
        if cents < 0 or not email_addr:
            return {"status": "failed", "error": "Invalid charge payload"}
        ref = f"ch_{uuid.uuid4().hex[:10]}"
        return {"status": "paid", "charge_ref": ref, "memo": memo}


class StripePaymentAdapter(PaymentGateway):
    """Adapts LegacyStripeSDK to EduFlow's PaymentGateway interface."""

    def __init__(self, sdk: LegacyStripeSDK | None = None) -> None:
        self.sdk = sdk or LegacyStripeSDK()

    def charge(self, student_email: str, amount: float, course_title: str) -> PaymentResult:
        cents = round(amount * 100)
        raw = self.sdk.make_charge(student_email, cents, f"EduFlow: {course_title}")
        if raw.get("status") == "paid":
            return PaymentResult(
                success=True,
                transaction_id=raw["charge_ref"],
                message="Payment approved",
            )
        return PaymentResult(
            success=False,
            transaction_id="",
            message=raw.get("error", "Payment declined"),
        )
