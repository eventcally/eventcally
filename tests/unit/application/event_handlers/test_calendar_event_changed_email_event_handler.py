"""Unit tests for CalendarEventChangedEmailEventHandler."""

from unittest.mock import MagicMock

import pytest

from project.application.event_handlers import CalendarEventChangedEmailEventHandler
from project.domain.models.aggregates.calendar_aggregate import CalendarAggregate
from project.domain.models.aggregates.calendar_entry_aggregate import (
    CalendarEntryAggregate,
)
from project.domain.models.aggregates.event_aggregate import EventAggregate
from project.domain.models.aggregates.event_reference_aggregate import (
    EventReferenceAggregate,
)
from project.domain.models.entities.actor import Actor
from project.domain.models.enums.event_public_status import EventPublicStatus

EVENT_ORG = 1


def _event(uow, public_status=EventPublicStatus.published):
    event = EventAggregate.model_construct(
        id=-1, admin_unit_id=EVENT_ORG, public_status=public_status
    )
    uow.events.add(event)
    return event


def _in_calendar(uow, event, admin_unit_id, name="Cal"):
    calendar = CalendarAggregate(id=-1, admin_unit_id=admin_unit_id, name=name)
    uow.calendars.add(calendar)
    uow.calendar_entries.add(
        CalendarEntryAggregate(id=-1, calendar_id=calendar.id, event_id=event.id)
    )
    return calendar


def _handle(uow, event, significant=True):
    org_service = MagicMock()
    summary = MagicMock()
    summary.has_significant_changes.return_value = significant
    uow.event_references.get_by_event_id = MagicMock(
        return_value=[
            EventReferenceAggregate.model_construct(admin_unit_id=3, event_id=event.id)
        ]
    )
    handler = CalendarEventChangedEmailEventHandler(
        organization_service=org_service,
        event_read_repo=MagicMock(),
        change_summary_service=summary,
    )
    handler.handle(MagicMock(id=event.id, actor=Actor()), uow)
    return org_service.send_template_mails_to_members_async


def test_one_mail_per_foreign_organization_without_reference(uow):
    event = _event(uow)
    first = _in_calendar(uow, event, 2, "One")
    second = _in_calendar(uow, event, 2, "Two")
    _in_calendar(uow, event, EVENT_ORG)  # own calendar
    _in_calendar(uow, event, 3)  # gets the referenced event mail

    send = _handle(uow, event)

    send.assert_called_once()
    assert send.call_args.args[1:] == (
        2,
        "calendars:write",
        "calendar_event_changed_notice",
    )
    assert send.call_args.kwargs["calendars"] == [first, second]


def test_insignificant_change(uow):
    event = _event(uow)
    _in_calendar(uow, event, 2)

    _handle(uow, event, significant=False).assert_not_called()


@pytest.mark.parametrize("public_status", [EventPublicStatus.draft])
def test_not_readable_event(uow, public_status):
    event = _event(uow, public_status=public_status)
    _in_calendar(uow, event, 2)

    _handle(uow, event).assert_not_called()


def test_no_foreign_calendar(uow):
    event = _event(uow)

    _handle(uow, event).assert_not_called()
