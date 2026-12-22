"""Unit tests for AppInstallationWebhookEventHandler."""

import datetime
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo

import pytest

from project.application.event_handlers.app_installation_webhook_event_handler import (
    AppInstallationWebhookEventHandler,
)
from project.domain import events
from project.domain.models.aggregates.app_aggregate import AppAggregate
from project.domain.models.entities.actor import Actor
from project.domain.models.entities.event_date_entity import EventDateEntity
from project.domain.models.enums.event_status import EventStatus
from project.domain.models.value_objects.event_date_definition_value_object import (
    EventDateDefinitionValueObject,
)
from project.domain.models.value_objects.webhook_value_object import WebhookValueObject
from project.domain.types.changed_value import ChangedValue

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class _FakeInstallation:
    def __init__(self, installation_id=1, app_id=10):
        self.id = installation_id
        self.app_id = app_id


def _setup_app_with_webhook(uow, app_id=10):
    app = AppAggregate.create(
        actor=Actor(),
        admin_unit_id=1,
        name="App",
        app_permissions=["events:read"],
        client_id="test-client-id",
        client_secret="test-client-secret",
    )
    app.id = app_id
    uow.apps.add(app)
    app.webhook = WebhookValueObject(
        url="https://example.com/hook",
        event_types=[
            "event_organizer.created",
            "event_organizer.updated",
            "event_organizer.deleted",
            "event_place.created",
            "event_place.updated",
            "event_place.deleted",
            "event.created",
            "event.updated",
            "event.deleted",
        ],
    )
    return app


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestAppInstallationWebhookEventHandler:
    def _handler(self):
        return AppInstallationWebhookEventHandler(mapper_context=MagicMock())

    def _make_event(self, event_cls):
        actor = Actor()
        return event_cls(actor=actor, id=1, admin_unit_id=2, name="Org")

    def test_no_installations_returns_early_no_webhook_event_created(self, uow):
        """When get_all_with_webhook returns [], no webhook event is persisted."""
        uow.organization_app_installations._webhook_installations = []

        ev = events.EventOrganizerCreated(
            actor=Actor(), id=1, admin_unit_id=2, name="Org"
        )
        self._handler().handle(ev, uow)

        assert len(uow.webhook_events._store) == 0

    def test_with_installation_creates_webhook_event_and_delivery(self, uow):
        """When there is a matching installation, creates WebhookEvent + Delivery."""
        _setup_app_with_webhook(uow, app_id=10)
        installation = _FakeInstallation(installation_id=5, app_id=10)
        uow.organization_app_installations._webhook_installations = [installation]

        ev = events.EventOrganizerCreated(
            actor=Actor(), id=1, admin_unit_id=2, name="Org"
        )
        self._handler().handle(ev, uow)

        assert len(uow.webhook_events._store) == 1
        assert len(uow.webhook_deliveries._store) == 1

    def test_multiple_installations_create_multiple_deliveries(self, uow):
        _setup_app_with_webhook(uow, app_id=10)
        _setup_app_with_webhook(uow, app_id=11)
        inst1 = _FakeInstallation(installation_id=1, app_id=10)
        inst2 = _FakeInstallation(installation_id=2, app_id=11)
        uow.organization_app_installations._webhook_installations = [inst1, inst2]

        ev = events.EventOrganizerCreated(
            actor=Actor(), id=1, admin_unit_id=2, name="Org"
        )
        self._handler().handle(ev, uow)

        assert len(uow.webhook_deliveries._store) == 2

    def test_event_place_created_event_type(self, uow):
        """Ensure EventPlaceCreated is also handled (different event type key)."""
        _setup_app_with_webhook(uow, app_id=10)
        installation = _FakeInstallation()
        uow.organization_app_installations._webhook_installations = [installation]

        ev = events.EventPlaceCreated(
            actor=Actor(), id=1, admin_unit_id=2, name="Place"
        )
        self._handler().handle(ev, uow)

        assert len(uow.webhook_events._store) == 1

    def test_event_organizer_updated_event_type(self, uow):
        _setup_app_with_webhook(uow, app_id=10)
        installation = _FakeInstallation()
        uow.organization_app_installations._webhook_installations = [installation]

        ev = events.EventOrganizerUpdated(actor=Actor(), id=1, admin_unit_id=2)
        self._handler().handle(ev, uow)

        assert len(uow.webhook_events._store) == 1

    def test_event_organizer_deleted_event_type(self, uow):
        _setup_app_with_webhook(uow, app_id=10)
        installation = _FakeInstallation()
        uow.organization_app_installations._webhook_installations = [installation]

        ev = events.EventOrganizerDeleted(actor=Actor(), id=1, admin_unit_id=2)
        self._handler().handle(ev, uow)

        assert len(uow.webhook_events._store) == 1

    def test_event_place_updated_event_type(self, uow):
        _setup_app_with_webhook(uow, app_id=10)
        installation = _FakeInstallation()
        uow.organization_app_installations._webhook_installations = [installation]

        ev = events.EventPlaceUpdated(actor=Actor(), id=1, admin_unit_id=2)
        self._handler().handle(ev, uow)

        assert len(uow.webhook_events._store) == 1

    def test_event_place_deleted_event_type(self, uow):
        _setup_app_with_webhook(uow, app_id=10)
        installation = _FakeInstallation()
        uow.organization_app_installations._webhook_installations = [installation]

        ev = events.EventPlaceDeleted(actor=Actor(), id=1, admin_unit_id=2)
        self._handler().handle(ev, uow)

        assert len(uow.webhook_events._store) == 1

    def test_event_created_event_type(self, uow):
        _setup_app_with_webhook(uow, app_id=10)
        installation = _FakeInstallation()
        uow.organization_app_installations._webhook_installations = [installation]

        ev = events.EventCreated(
            actor=Actor(),
            id=1,
            admin_unit_id=2,
            name="Event",
            organizer_id=3,
            event_place_id=4,
            date_definitions=[],
            dates=[],
        )
        self._handler().handle(ev, uow)

        assert len(uow.webhook_events._store) == 1

    def test_event_updated_event_type(self, uow):
        _setup_app_with_webhook(uow, app_id=10)
        installation = _FakeInstallation()
        uow.organization_app_installations._webhook_installations = [installation]

        ev = events.EventUpdated(
            actor=Actor(),
            id=1,
            admin_unit_id=2,
            status=ChangedValue(old=EventStatus.scheduled, new=EventStatus.postponed),
            date_definitions=ChangedValue(
                old=[
                    EventDateDefinitionValueObject(
                        start=datetime.datetime(
                            2024, 1, 1, 10, 0, tzinfo=ZoneInfo("UTC")
                        ),
                        end=datetime.datetime(
                            2024, 1, 1, 12, 0, tzinfo=ZoneInfo("UTC")
                        ),
                    )
                ],
                new=[
                    EventDateDefinitionValueObject(
                        start=datetime.datetime(
                            2024, 1, 1, 10, 0, tzinfo=ZoneInfo("UTC")
                        ),
                        end=datetime.datetime(
                            2024, 1, 1, 12, 0, tzinfo=ZoneInfo("UTC")
                        ),
                    )
                ],
            ),
            dates=ChangedValue(
                old=[
                    EventDateEntity(
                        id=1,
                        start=datetime.datetime(
                            2024, 1, 1, 10, 0, tzinfo=ZoneInfo("UTC")
                        ),
                        end=datetime.datetime(
                            2024, 1, 1, 12, 0, tzinfo=ZoneInfo("UTC")
                        ),
                    )
                ],
                new=[
                    EventDateEntity(
                        id=2,
                        start=datetime.datetime(
                            2024, 1, 1, 10, 0, tzinfo=ZoneInfo("UTC")
                        ),
                        end=datetime.datetime(
                            2024, 1, 1, 12, 0, tzinfo=ZoneInfo("UTC")
                        ),
                    )
                ],
            ),
        )
        self._handler().handle(ev, uow)

        assert len(uow.webhook_events._store) == 1

    def test_event_deleted_event_type(self, uow):
        _setup_app_with_webhook(uow, app_id=10)
        installation = _FakeInstallation()
        uow.organization_app_installations._webhook_installations = [installation]

        ev = events.EventDeleted(
            actor=Actor(),
            id=1,
            admin_unit_id=2,
        )
        self._handler().handle(ev, uow)

        assert len(uow.webhook_events._store) == 1


class TestCalendarEntryWebhooks:
    def _handler(self):
        return AppInstallationWebhookEventHandler(mapper_context=MagicMock())

    def _spy(self, uow, installations):
        repo = uow.organization_app_installations
        repo._webhook_installations = installations
        original = repo.get_all_with_webhook
        repo.get_all_with_webhook = MagicMock(side_effect=original)
        return repo.get_all_with_webhook

    def _kwargs(self):
        return dict(
            actor=Actor(),
            id=4,
            calendar_id=7,
            calendar_name="Cal",
            calendar_admin_unit_id=1,
            event_id=3,
            admin_unit_id=2,
        )

    def test_added_sends_event_and_calendar_entry_webhooks(self, uow):
        spy = self._spy(uow, [_FakeInstallation()])

        self._handler().handle(events.EventAddedToCalendar(**self._kwargs()), uow)

        types = [e.event_type for e in uow.webhook_events._store.values()]
        assert types == ["event.added_to_calendar", "calendar_entry.created"]
        assert len(uow.webhook_deliveries._store) == 2
        calls = [(c.args[0], c.args[1], c.args[2]) for c in spy.call_args_list]
        assert calls == [
            (2, ["events:read"], "event.added_to_calendar"),
            (1, ["calendars:read"], "calendar_entry.created"),
        ]

    def test_removed_sends_event_and_calendar_entry_webhooks(self, uow):
        spy = self._spy(uow, [_FakeInstallation()])

        self._handler().handle(events.EventRemovedFromCalendar(**self._kwargs()), uow)

        types = [e.event_type for e in uow.webhook_events._store.values()]
        assert types == ["event.removed_from_calendar", "calendar_entry.deleted"]
        assert [c.args[0] for c in spy.call_args_list] == [2, 1]

    def test_same_organization_still_sends_both(self, uow):
        self._spy(uow, [_FakeInstallation()])
        kwargs = self._kwargs() | {"admin_unit_id": 1}

        self._handler().handle(events.EventAddedToCalendar(**kwargs), uow)

        assert len(uow.webhook_events._store) == 2

    def test_no_installations_sends_nothing(self, uow):
        self._spy(uow, [])

        self._handler().handle(events.EventAddedToCalendar(**self._kwargs()), uow)

        assert len(uow.webhook_events._store) == 0


class TestCalendarEntryRequestWebhooks:
    @pytest.mark.parametrize(
        "event_cls, event_type, organization_id, permission",
        [
            (
                events.CalendarEntryRequestCreated,
                "calendar_entry_request.created",
                1,
                "incoming_calendar_entry_requests:read",
            ),
            (
                events.CalendarEntryRequestReviewed,
                "calendar_entry_request.reviewed",
                2,
                "outgoing_calendar_entry_requests:read",
            ),
            (
                events.CalendarEntryRequestDeleted,
                "calendar_entry_request.deleted",
                1,
                "incoming_calendar_entry_requests:read",
            ),
        ],
    )
    def test_sent_to_organization(
        self, uow, event_cls, event_type, organization_id, permission
    ):
        uow.organization_app_installations.get_all_with_webhook = MagicMock(
            return_value=[]
        )
        event = event_cls(
            actor=Actor(),
            id=4,
            calendar_id=7,
            calendar_name="Cal",
            calendar_admin_unit_id=1,
            event_id=3,
            admin_unit_id=2,
            review_status=1,
        )

        AppInstallationWebhookEventHandler(mapper_context=MagicMock()).handle(
            event, uow
        )

        uow.organization_app_installations.get_all_with_webhook.assert_called_once_with(
            organization_id, [permission], event_type
        )


class TestCalendarWebhooks:
    def _handler(self):
        return AppInstallationWebhookEventHandler(mapper_context=MagicMock())

    @pytest.mark.parametrize(
        "event, event_type",
        [
            (
                events.CalendarCreated(actor=Actor(), id=7, admin_unit_id=3, name="C"),
                "calendar.created",
            ),
            (
                events.CalendarUpdated(actor=Actor(), id=7, admin_unit_id=3),
                "calendar.updated",
            ),
            (
                events.CalendarDeleted(actor=Actor(), id=7, admin_unit_id=3),
                "calendar.deleted",
            ),
        ],
    )
    def test_sent_to_calendar_organization(self, uow, event, event_type):
        repo = uow.organization_app_installations
        repo._webhook_installations = [_FakeInstallation()]
        original = repo.get_all_with_webhook
        repo.get_all_with_webhook = MagicMock(side_effect=original)

        self._handler().handle(event, uow)

        assert [e.event_type for e in uow.webhook_events._store.values()] == [
            event_type
        ]
        args = repo.get_all_with_webhook.call_args.args
        assert args[:3] == (3, ["calendars:read"], event_type)
