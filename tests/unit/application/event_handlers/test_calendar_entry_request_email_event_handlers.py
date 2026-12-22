"""Unit tests for the calendar entry request mail handlers."""

from unittest.mock import MagicMock

from project.application.event_handlers import (
    CalendarEntryRequestCreatedEmailEventHandler,
    CalendarEntryRequestReviewedEmailEventHandler,
)
from project.domain import events
from project.domain.models.entities.actor import Actor
from project.domain.models.enums.calendar_entry_request_review_status import (
    CalendarEntryRequestReviewStatus,
)


def _event(event_cls):
    return event_cls(
        actor=Actor(),
        id=4,
        calendar_id=7,
        calendar_name="Cal",
        calendar_admin_unit_id=1,
        event_id=3,
        admin_unit_id=2,
        review_status=CalendarEntryRequestReviewStatus.inbox,
    )


def test_created_mails_the_calendar_organization(uow):
    org_service, event_read_repo = MagicMock(), MagicMock()
    event = _event(events.CalendarEntryRequestCreated)

    CalendarEntryRequestCreatedEmailEventHandler(
        organization_service=org_service, event_read_repo=event_read_repo
    ).handle(event, uow)

    org_service.send_template_mails_to_members_async.assert_called_once_with(
        uow,
        1,
        "incoming_calendar_entry_requests:write",
        "calendar_entry_request_notice",
        request=event,
        event=event_read_repo.get.return_value,
    )


def test_reviewed_mails_the_event_organization(uow):
    org_service = MagicMock()
    event = _event(events.CalendarEntryRequestReviewed)

    CalendarEntryRequestReviewedEmailEventHandler(
        organization_service=org_service
    ).handle(event, uow)

    org_service.send_template_mails_to_members_async.assert_called_once_with(
        uow,
        2,
        "outgoing_calendar_entry_requests:write",
        "calendar_entry_request_review_status_notice",
        request=event,
    )
