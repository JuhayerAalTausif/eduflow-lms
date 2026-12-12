"""Behavioral Pattern: Observer via CourseEventBus for decoupled notifications."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Protocol

from app.models.domain import Notification
from app.repositories.interfaces import NotificationRepository


@dataclass
class DomainEvent:
    event_type: str
    user_id: int
    payload: dict[str, Any] = field(default_factory=dict)


class EmailClient(Protocol):
    """External email client protocol so unit tests can easily mock email delivery."""

    def send_email(self, to_email: str, subject: str, body: str) -> None: ...


class EventObserver(ABC):
    @abstractmethod
    def on_event(self, event: DomainEvent) -> None: ...


class NotificationObserver(EventObserver):
    """Persists notifications and optionally dispatches email alerts."""

    def __init__(
        self,
        notification_repo: NotificationRepository,
        email_client: EmailClient | None = None,
    ) -> None:
        self.notification_repo = notification_repo
        self.email_client = email_client

    def on_event(self, event: DomainEvent) -> None:
        message = str(event.payload.get("message", f"Event: {event.event_type}"))
        self.notification_repo.create(
            Notification(
                user_id=event.user_id,
                event_type=event.event_type,
                message=message,
            )
        )
        recipient = event.payload.get("email")
        if self.email_client is not None and recipient:
            self.email_client.send_email(
                str(recipient),
                f"EduFlow Update: {event.event_type}",
                message,
            )


class AnalyticsObserver(EventObserver):
    """Tracks lightweight event counts for platform observability."""

    def __init__(self) -> None:
        self.counts: dict[str, int] = defaultdict(int)

    def on_event(self, event: DomainEvent) -> None:
        self.counts[event.event_type] += 1


class CourseEventBus:
    """Subject / Publisher managing event subscriptions and dispatch."""

    def __init__(self) -> None:
        self._subscribers: dict[str, list[EventObserver]] = defaultdict(list)

    def subscribe(self, event_type: str, observer: EventObserver) -> None:
        if observer not in self._subscribers[event_type]:
            self._subscribers[event_type].append(observer)

    def publish(self, event: DomainEvent) -> None:
        for observer in self._subscribers.get(event.event_type, []):
            observer.on_event(event)
        for observer in self._subscribers.get("*", []):
            observer.on_event(event)
