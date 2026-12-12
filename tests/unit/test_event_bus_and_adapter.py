"""TDD unit tests for CourseEventBus (Observer pattern) and PaymentAdapter mocks."""

from unittest.mock import MagicMock

from app.models.domain import Notification
from app.patterns.event_bus import (
    AnalyticsObserver,
    CourseEventBus,
    DomainEvent,
    NotificationObserver,
)
from app.patterns.payment_adapter import LegacyStripeSDK, StripePaymentAdapter


def test_event_bus_notifies_subscribed_observers():
    notif_repo = MagicMock()
    notif_repo.create.side_effect = lambda n: Notification(
        id=1, user_id=n.user_id, event_type=n.event_type, message=n.message
    )
    email_client = MagicMock()

    bus = CourseEventBus()
    notif_observer = NotificationObserver(notif_repo, email_client=email_client)
    analytics_observer = AnalyticsObserver()

    bus.subscribe("student.enrolled", notif_observer)
    bus.subscribe("student.enrolled", analytics_observer)

    bus.publish(
        DomainEvent(
            event_type="student.enrolled",
            user_id=5,
            payload={
                "email": "student@ruet.ac.bd",
                "message": "Enrolled in Software Engineering",
            },
        )
    )

    notif_repo.create.assert_called_once()
    email_client.send_email.assert_called_once_with(
        "student@ruet.ac.bd",
        "EduFlow Update: student.enrolled",
        "Enrolled in Software Engineering",
    )
    assert analytics_observer.counts["student.enrolled"] == 1


def test_stripe_payment_adapter_translates_dollars_to_cents():
    mock_sdk = MagicMock(spec=LegacyStripeSDK)
    mock_sdk.make_charge.return_value = {"status": "paid", "charge_ref": "ch_98765"}

    adapter = StripePaymentAdapter(mock_sdk)
    result = adapter.charge("s@ruet.ac.bd", 49.99, "Algorithms")

    assert result.success is True
    assert result.transaction_id == "ch_98765"
    mock_sdk.make_charge.assert_called_once_with("s@ruet.ac.bd", 4999, "EduFlow: Algorithms")
