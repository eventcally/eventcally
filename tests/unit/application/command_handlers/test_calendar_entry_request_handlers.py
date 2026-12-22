"""Unit tests for the calendar entry request command handlers."""

import pytest

from project.application import commands
from project.application.command_handlers import (
    AddEventToCalendarHandler,
    RejectCalendarEntryRequestHandler,
    RequestCalendarEntryHandler,
    SetEventCalendarsHandler,
    VerifyCalendarEntryRequestHandler,
    WithdrawCalendarEntryRequestHandler,
)
from project.domain import events
from project.domain.errors import (
    ConstraintError,
    DuplicateError,
    NotFoundError,
    UnauthorizedError,
)
from project.domain.models.aggregates.calendar_aggregate import CalendarAggregate
from project.domain.models.aggregates.calendar_entry_aggregate import (
    CalendarEntryAggregate,
)
from project.domain.models.aggregates.calendar_entry_request_aggregate import (
    CalendarEntryRequestAggregate,
)
from project.domain.models.aggregates.event_aggregate import EventAggregate
from project.domain.models.entities.actor import Actor
from project.domain.models.enums.calendar_entry_request_rejection_reason import (
    CalendarEntryRequestRejectionReason,
)
from project.domain.models.enums.calendar_entry_request_review_status import (
    CalendarEntryRequestReviewStatus,
)
from project.domain.models.enums.event_public_status import EventPublicStatus
from tests.unit.application.conftest import ACTOR, grant_permission

CALENDAR_ORG = 1
EVENT_ORG = 2
OUTGOING = "outgoing_calendar_entry_requests:write"
INCOMING = "incoming_calendar_entry_requests:write"


def _calendar(uow, admin_unit_id=CALENDAR_ORG, private=False, allowed=True):
    calendar = CalendarAggregate.create(
        actor=Actor(),
        admin_unit_id=admin_unit_id,
        name="Calendar",
        private=private,
        incoming_reference_requests_allowed=allowed,
    )
    uow.calendars.add(calendar)
    return calendar


def _event(uow, admin_unit_id=EVENT_ORG, public_status=EventPublicStatus.published):
    event = EventAggregate.model_construct(
        id=-1, admin_unit_id=admin_unit_id, public_status=public_status
    )
    uow.events.add(event)
    return event


def _request(uow, calendar, event):
    request = CalendarEntryRequestAggregate.create(
        actor=Actor(),
        calendar=calendar,
        event_admin_unit_id=event.admin_unit_id,
        event_id=event.id,
    )
    uow.calendar_entry_requests.add(request)
    request.domain_events.clear()
    return request


def _entry(uow, calendar, event):
    entry = CalendarEntryAggregate(id=-1, calendar_id=calendar.id, event_id=event.id)
    uow.calendar_entries.add(entry)
    return entry


def _pending(uow):
    uow.commit()
    return uow.collect_pending_events()


def _of_type(pending, event_type):
    return [e for e in pending if isinstance(e, event_type)]


def _cmd(command_cls, **kwargs):
    return command_cls.model_construct(actor=ACTOR, **kwargs)


class TestRequestCalendarEntryHandler:
    def _handle(self, uow, calendar, event):
        cmd = _cmd(
            commands.RequestCalendarEntryCommand,
            calendar_id=calendar.id,
            event_id=event.id,
        )
        return RequestCalendarEntryHandler().handle(cmd, uow)

    def test_creates_open_request(self, uow):
        grant_permission(uow, EVENT_ORG, OUTGOING)
        calendar, event = _calendar(uow), _event(uow)

        result = self._handle(uow, calendar, event)

        request = uow.calendar_entry_requests.get(result.id)
        assert request.review_status == CalendarEntryRequestReviewStatus.inbox
        assert _of_type(_pending(uow), events.CalendarEntryRequestCreated)

    def test_without_permission(self, uow):
        with pytest.raises(UnauthorizedError):
            self._handle(uow, _calendar(uow), _event(uow))

    def test_draft_event(self, uow):
        grant_permission(uow, EVENT_ORG, OUTGOING)
        with pytest.raises(ConstraintError):
            self._handle(
                uow,
                _calendar(uow),
                _event(uow, public_status=EventPublicStatus.draft),
            )

    def test_private_foreign_calendar_is_not_revealed(self, uow):
        grant_permission(uow, EVENT_ORG, OUTGOING)
        with pytest.raises(NotFoundError):
            self._handle(uow, _calendar(uow, private=True), _event(uow))

    @pytest.mark.parametrize(
        "calendar_kwargs",
        [{"allowed": False}, {"admin_unit_id": EVENT_ORG}],
    )
    def test_calendar_does_not_accept(self, uow, calendar_kwargs):
        grant_permission(uow, EVENT_ORG, OUTGOING)
        with pytest.raises(ConstraintError):
            self._handle(uow, _calendar(uow, **calendar_kwargs), _event(uow))

    def test_event_already_in_calendar(self, uow):
        grant_permission(uow, EVENT_ORG, OUTGOING)
        calendar, event = _calendar(uow), _event(uow)
        _entry(uow, calendar, event)

        with pytest.raises(DuplicateError):
            self._handle(uow, calendar, event)

    def test_existing_request(self, uow):
        grant_permission(uow, EVENT_ORG, OUTGOING)
        calendar, event = _calendar(uow), _event(uow)
        _request(uow, calendar, event)

        with pytest.raises(DuplicateError):
            self._handle(uow, calendar, event)


class TestVerifyCalendarEntryRequestHandler:
    def _handle(self, uow, request):
        cmd = _cmd(commands.VerifyCalendarEntryRequestCommand, id=request.id)
        VerifyCalendarEntryRequestHandler().handle(cmd, uow)

    def test_verifies_and_creates_entry_without_second_mail(self, uow):
        grant_permission(uow, CALENDAR_ORG, INCOMING)
        calendar, event = _calendar(uow), _event(uow)
        request = _request(uow, calendar, event)

        self._handle(uow, request)

        assert request.review_status == CalendarEntryRequestReviewStatus.verified
        assert uow.calendar_entries.get_by_calendar_and_event(calendar.id, event.id)
        (added,) = _of_type(_pending(uow), events.EventAddedToCalendar)
        assert added.via_request is True

    def test_keeps_existing_entry(self, uow):
        grant_permission(uow, CALENDAR_ORG, INCOMING)
        calendar, event = _calendar(uow), _event(uow)
        request = _request(uow, calendar, event)
        entry = _entry(uow, calendar, event)

        self._handle(uow, request)

        assert list(uow.calendar_entries.get_by_event_id(event.id)) == [entry]

    def test_draft_event_cannot_be_approved(self, uow):
        grant_permission(uow, CALENDAR_ORG, INCOMING)
        calendar = _calendar(uow)
        event = _event(uow, public_status=EventPublicStatus.draft)
        request = _request(uow, calendar, event)

        with pytest.raises(ConstraintError):
            self._handle(uow, request)

    def test_without_permission(self, uow):
        calendar, event = _calendar(uow), _event(uow)
        with pytest.raises(UnauthorizedError):
            self._handle(uow, _request(uow, calendar, event))

    def test_unknown_request(self, uow):
        with pytest.raises(NotFoundError):
            self._handle(
                uow, CalendarEntryRequestAggregate(id=99, calendar_id=1, event_id=1)
            )


class TestRejectCalendarEntryRequestHandler:
    def test_rejects_with_reason(self, uow):
        grant_permission(uow, CALENDAR_ORG, INCOMING)
        calendar, event = _calendar(uow), _event(uow)
        request = _request(uow, calendar, event)

        RejectCalendarEntryRequestHandler().handle(
            _cmd(
                commands.RejectCalendarEntryRequestCommand,
                id=request.id,
                rejection_reason=CalendarEntryRequestRejectionReason.duplicate,
            ),
            uow,
        )

        assert request.review_status == CalendarEntryRequestReviewStatus.rejected
        assert not uow.calendar_entries.get_by_event_id(event.id)


class TestWithdrawCalendarEntryRequestHandler:
    def test_withdraws_approved_request_and_keeps_entry(self, uow):
        grant_permission(uow, EVENT_ORG, OUTGOING)
        calendar, event = _calendar(uow), _event(uow)
        request = _request(uow, calendar, event)
        request.verify(Actor(), calendar, EVENT_ORG)
        request.domain_events.clear()
        entry = _entry(uow, calendar, event)

        WithdrawCalendarEntryRequestHandler().handle(
            _cmd(commands.WithdrawCalendarEntryRequestCommand, id=request.id), uow
        )

        assert uow.calendar_entry_requests.get(request.id) is None
        assert uow.calendar_entries.get(entry.id) is entry
        assert _of_type(_pending(uow), events.CalendarEntryRequestDeleted)


class TestDirectAddApprovesOpenRequest:
    def _assert_approved(self, uow, request):
        pending = _pending(uow)
        assert request.review_status == CalendarEntryRequestReviewStatus.verified
        assert _of_type(pending, events.CalendarEntryRequestReviewed)
        (added,) = _of_type(pending, events.EventAddedToCalendar)
        assert added.via_request is True

    def test_add_event_to_calendar(self, uow):
        grant_permission(uow, CALENDAR_ORG, "calendars:write")
        calendar, event = _calendar(uow), _event(uow)
        request = _request(uow, calendar, event)

        AddEventToCalendarHandler().handle(
            _cmd(
                commands.AddEventToCalendarCommand,
                calendar_id=calendar.id,
                event_id=event.id,
            ),
            uow,
        )

        self._assert_approved(uow, request)

    def test_set_event_calendars(self, uow):
        grant_permission(uow, CALENDAR_ORG, "calendars:write")
        calendar, event = _calendar(uow), _event(uow)
        request = _request(uow, calendar, event)

        SetEventCalendarsHandler().handle(
            _cmd(
                commands.SetEventCalendarsCommand,
                admin_unit_id=CALENDAR_ORG,
                event_id=event.id,
                calendar_ids=[calendar.id],
            ),
            uow,
        )

        self._assert_approved(uow, request)

    def test_rejected_request_stays(self, uow):
        grant_permission(uow, CALENDAR_ORG, "calendars:write")
        calendar, event = _calendar(uow), _event(uow)
        request = _request(uow, calendar, event)
        request.reject(Actor(), calendar, EVENT_ORG)

        AddEventToCalendarHandler().handle(
            _cmd(
                commands.AddEventToCalendarCommand,
                calendar_id=calendar.id,
                event_id=event.id,
            ),
            uow,
        )

        assert request.review_status == CalendarEntryRequestReviewStatus.rejected
