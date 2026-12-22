"""Unit tests for webhook payload from_event() methods."""

from unittest.mock import MagicMock

import pytest

from project.application.webhooks.payloads import (
    CalendarCreatedPayload,
    CalendarDeletedPayload,
    CalendarEntryCreatedPayload,
    CalendarEntryDeletedPayload,
    CalendarEntryRequestCreatedPayload,
    CalendarEntryRequestDeletedPayload,
    CalendarEntryRequestReviewedPayload,
    CalendarUpdatedPayload,
    EventAddedToCalendarPayload,
    EventRemovedFromCalendarPayload,
)
from project.application.webhooks.payloads.app_installation_created_payload import (
    AppInstallationCreatedPayload,
)
from project.application.webhooks.payloads.app_installation_deleted_payload import (
    AppInstallationDeletedPayload,
)
from project.application.webhooks.payloads.app_installation_permissions_updated_payload import (
    AppInstallationPermissionsUpdatedPayload,
)
from project.application.webhooks.payloads.event_organizer_created_payload import (
    EventOrganizerCreatedPayload,
)
from project.application.webhooks.payloads.event_organizer_deleted_payload import (
    EventOrganizerDeletedPayload,
)
from project.application.webhooks.payloads.event_organizer_updated_payload import (
    EventOrganizerUpdatedPayload,
)
from project.application.webhooks.payloads.event_place_created_payload import (
    EventPlaceCreatedPayload,
)
from project.application.webhooks.payloads.event_place_deleted_payload import (
    EventPlaceDeletedPayload,
)
from project.application.webhooks.payloads.event_place_updated_payload import (
    EventPlaceUpdatedPayload,
)
from project.application.webhooks.payloads.nested.payload_actor import PayloadActor
from project.application.webhooks.payloads.nested.payload_image import PayloadImage
from project.application.webhooks.payloads.nested.payload_location import (
    PayloadLocation,
)
from project.application.webhooks.webhook_mapper_context import WebhookMapperContext
from project.domain import events
from project.domain.events.nested.image_for_event import ImageForEvent
from project.domain.models.entities.actor import Actor
from project.domain.models.value_objects.location_value_object import (
    LocationValueObject,
)
from project.domain.types.changed_value import ChangedValue

# ---------------------------------------------------------------------------
# Context fixture — mock url_for to avoid Flask app context requirement
# ---------------------------------------------------------------------------


@pytest.fixture()
def ctx():
    url_provider = MagicMock()
    url_provider.get_image_url.return_value = "http://img.example.com/1"
    yield WebhookMapperContext(url_provider=url_provider)


# ---------------------------------------------------------------------------
# PayloadImage / PayloadLocation null guards
# ---------------------------------------------------------------------------


class TestNestedPayloadNullGuards:
    def test_payload_actor_from_none_returns_none(self, ctx):
        assert PayloadActor.from_event(None, ctx) is None

    def test_payload_actor_from_event_maps_fields(self, ctx):
        actor = Actor(user_id=5, app_installation_id=7)
        payload = PayloadActor.from_event(actor, ctx)
        assert payload.user_id == 5
        assert payload.app_installation_id == 7

    def test_payload_image_from_none_returns_none(self, ctx):
        assert PayloadImage.from_event(None, ctx) is None

    def test_payload_image_from_event_maps_fields(self, ctx):
        img = ImageForEvent(
            id=1,
            hash=123,
            encoding_format="image/png",
            copyright_text="(c)",
            license_id=9,
        )
        payload = PayloadImage.from_event(img, ctx)
        assert payload.url == "http://img.example.com/1"
        assert payload.encoding_format == "image/png"
        assert payload.copyright_text == "(c)"
        assert payload.license_id == 9

    def test_payload_location_from_none_returns_none(self, ctx):
        assert PayloadLocation.from_event(None, ctx) is None

    def test_payload_location_from_event_maps_fields(self, ctx):
        location = LocationValueObject(
            street="Main",
            postalCode="12345",
            city="Berlin",
            state="BE",
            country="DE",
            latitude=52.5,
            longitude=13.4,
        )
        payload = PayloadLocation.from_event(location, ctx)
        assert payload.street == "Main"
        assert payload.postal_code == "12345"
        assert payload.city == "Berlin"
        assert payload.state == "BE"
        assert payload.country == "DE"
        assert payload.latitude == 52.5
        assert payload.longitude == 13.4


# ---------------------------------------------------------------------------
# EventOrganizer payloads
# ---------------------------------------------------------------------------


class TestEventOrganizerPayloads:
    def _make_created_event(self):
        return events.EventOrganizerCreated(
            actor=Actor(),
            id=1,
            admin_unit_id=2,
            name="Org",
            url="http://org.com",
            email="a@b.com",
            phone="123",
            fax=None,
            location=None,
            logo=None,
        )

    def test_event_organizer_created_payload(self, ctx):
        ev = self._make_created_event()
        payload = EventOrganizerCreatedPayload.from_event(ev, ctx)
        assert payload.id == 1
        assert payload.organization_id == 2
        assert payload.name == "Org"
        assert payload.url == "http://org.com"

    def test_event_organizer_updated_payload(self, ctx):
        ev = events.EventOrganizerUpdated(
            actor=Actor(),
            id=3,
            admin_unit_id=2,
            name=ChangedValue(old="Org", new="Updated"),
        )
        payload = EventOrganizerUpdatedPayload.from_event(ev, ctx)
        assert payload.id == 3
        assert payload.organization_id == 2

    def test_event_organizer_deleted_payload(self, ctx):
        ev = events.EventOrganizerDeleted(actor=Actor(), id=5, admin_unit_id=2)
        payload = EventOrganizerDeletedPayload.from_event(ev, ctx)
        assert payload.id == 5
        assert payload.organization_id == 2


# ---------------------------------------------------------------------------
# EventPlace payloads
# ---------------------------------------------------------------------------


class TestEventPlacePayloads:
    def test_event_place_created_payload(self, ctx):
        ev = events.EventPlaceCreated(
            actor=Actor(),
            id=10,
            admin_unit_id=3,
            name="Place",
            url=None,
            description=None,
            location=None,
            photo=None,
        )
        payload = EventPlaceCreatedPayload.from_event(ev, ctx)
        assert payload.id == 10
        assert payload.organization_id == 3
        assert payload.name == "Place"

    def test_event_place_updated_payload(self, ctx):
        ev = events.EventPlaceUpdated(
            actor=Actor(),
            id=11,
            admin_unit_id=3,
            name=ChangedValue(old="Place", new="P2"),
        )
        payload = EventPlaceUpdatedPayload.from_event(ev, ctx)
        assert payload.id == 11

    def test_event_place_deleted_payload(self, ctx):
        ev = events.EventPlaceDeleted(actor=Actor(), id=12, admin_unit_id=3)
        payload = EventPlaceDeletedPayload.from_event(ev, ctx)
        assert payload.id == 12


# ---------------------------------------------------------------------------
# AppInstallation payloads
# ---------------------------------------------------------------------------


class TestAppInstallationPayloads:
    def test_app_installation_created_payload(self, ctx):
        ev = events.AppInstallationCreated(
            actor=Actor(),
            id=20,
            admin_unit_id=4,
            app_id=100,
            permissions=["events:read"],
        )
        payload = AppInstallationCreatedPayload.from_event(ev, ctx)
        assert payload.id == 20
        assert payload.app_id == 100
        assert payload.organization_id == 4
        assert payload.permissions == {"events:read"}

    def test_app_installation_deleted_payload(self, ctx):
        ev = events.AppInstallationDeleted(
            actor=Actor(), id=21, admin_unit_id=4, app_id=100
        )
        payload = AppInstallationDeletedPayload.from_event(ev, ctx)
        assert payload.id == 21
        assert payload.app_id == 100

    def test_app_installation_permissions_updated_payload(self, ctx):
        ev = events.AppInstallationPermissionsUpdated(
            actor=Actor(),
            id=22,
            admin_unit_id=4,
            app_id=100,
            permissions=ChangedValue(old=set(), new={"events:read"}),
        )
        payload = AppInstallationPermissionsUpdatedPayload.from_event(ev, ctx)
        assert payload.id == 22
        assert payload.app_id == 100
        assert payload.organization_id == 4
        assert payload.permissions.old == set()
        assert payload.permissions.new == {"events:read"}


# ---------------------------------------------------------------------------
# Calendar entry payloads
# ---------------------------------------------------------------------------


def _calendar_event(event_cls):
    return event_cls(
        actor=Actor(),
        id=4,
        calendar_id=7,
        calendar_name="Cal",
        calendar_admin_unit_id=1,
        event_id=3,
        admin_unit_id=2,
    )


class TestCalendarEntryPayloads:
    @pytest.mark.parametrize(
        "payload_cls, event_cls",
        [
            (EventAddedToCalendarPayload, events.EventAddedToCalendar),
            (EventRemovedFromCalendarPayload, events.EventRemovedFromCalendar),
        ],
    )
    def test_event_centric_payloads(self, ctx, payload_cls, event_cls):
        payload = payload_cls.from_event(_calendar_event(event_cls), ctx)

        assert payload.id == 3
        assert payload.organization_id == 2
        assert payload.calendar_id == 7
        assert payload.calendar_name == "Cal"
        assert payload.calendar_organization_id == 1

    @pytest.mark.parametrize(
        "payload_cls, event_cls",
        [
            (CalendarEntryCreatedPayload, events.EventAddedToCalendar),
            (CalendarEntryDeletedPayload, events.EventRemovedFromCalendar),
        ],
    )
    def test_calendar_centric_payloads(self, ctx, payload_cls, event_cls):
        payload = payload_cls.from_event(_calendar_event(event_cls), ctx)

        assert payload.id == 4
        assert payload.calendar_id == 7
        assert payload.calendar_name == "Cal"
        assert payload.organization_id == 1
        assert payload.event_id == 3
        assert payload.event_organization_id == 2


class TestCalendarPayloads:
    def test_created(self, ctx):
        e = events.CalendarCreated(
            actor=Actor(),
            id=7,
            admin_unit_id=1,
            name="Cal",
            description="d",
            private=True,
        )
        payload = CalendarCreatedPayload.from_event(e, ctx)

        assert (payload.id, payload.organization_id) == (7, 1)
        assert (payload.name, payload.description, payload.private) == (
            "Cal",
            "d",
            True,
        )

    def test_updated_passes_changed_values_through(self, ctx):
        e = events.CalendarUpdated(
            actor=Actor(),
            id=7,
            admin_unit_id=1,
            name=ChangedValue(old="A", new="B"),
            private=ChangedValue(old=False, new=True),
        )
        payload = CalendarUpdatedPayload.from_event(e, ctx)

        assert (payload.id, payload.organization_id) == (7, 1)
        assert (payload.name.old, payload.name.new) == ("A", "B")
        assert payload.private.new is True
        assert "description" not in payload.model_dump(exclude_unset=True)

    def test_deleted(self, ctx):
        e = events.CalendarDeleted(actor=Actor(), id=7, admin_unit_id=1)
        payload = CalendarDeletedPayload.from_event(e, ctx)

        assert (payload.id, payload.organization_id) == (7, 1)


@pytest.mark.parametrize(
    "payload_cls, event_cls",
    [
        (CalendarEntryRequestCreatedPayload, events.CalendarEntryRequestCreated),
        (CalendarEntryRequestReviewedPayload, events.CalendarEntryRequestReviewed),
        (CalendarEntryRequestDeletedPayload, events.CalendarEntryRequestDeleted),
    ],
)
def test_calendar_entry_request_payloads(ctx, payload_cls, event_cls):
    e = event_cls(
        actor=Actor(),
        id=4,
        calendar_id=7,
        calendar_name="Cal",
        calendar_admin_unit_id=1,
        event_id=3,
        admin_unit_id=2,
        review_status=3,
        rejection_reason=1,
    )
    payload = payload_cls.from_event(e, ctx)

    assert (payload.id, payload.calendar_id, payload.calendar_name) == (4, 7, "Cal")
    assert (payload.organization_id, payload.event_organization_id) == (1, 2)
    assert payload.event_id == 3
    assert (payload.review_status, payload.rejection_reason) == (3, 1)
