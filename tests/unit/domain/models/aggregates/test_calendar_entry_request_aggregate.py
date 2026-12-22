"""Unit tests for CalendarEntryRequestAggregate."""

import pytest

from project.domain import events
from project.domain.errors import ConstraintError
from project.domain.models.aggregates.calendar_aggregate import CalendarAggregate
from project.domain.models.aggregates.calendar_entry_request_aggregate import (
    CalendarEntryRequestAggregate,
)
from project.domain.models.entities.actor import Actor
from project.domain.models.enums.calendar_entry_request_rejection_reason import (
    CalendarEntryRequestRejectionReason,
)
from project.domain.models.enums.calendar_entry_request_review_status import (
    CalendarEntryRequestReviewStatus,
)

CALENDAR = CalendarAggregate(id=3, admin_unit_id=5, name="Cal")


def _request():
    request = CalendarEntryRequestAggregate.create(
        actor=Actor(), calendar=CALENDAR, event_admin_unit_id=6, event_id=9
    )
    return request


def test_create_is_open_and_raises_created_event():
    request = _request()

    assert request.review_status == CalendarEntryRequestReviewStatus.inbox
    (event,) = request.domain_events
    assert isinstance(event, events.CalendarEntryRequestCreated)
    assert (event.calendar_id, event.calendar_name) == (3, "Cal")
    assert (event.calendar_admin_unit_id, event.admin_unit_id) == (5, 6)
    assert event.event_id == 9


def test_verify_raises_reviewed_event_and_is_final():
    request = _request()

    request.verify(Actor(), CALENDAR, 6)

    assert request.review_status == CalendarEntryRequestReviewStatus.verified
    assert isinstance(request.domain_events[-1], events.CalendarEntryRequestReviewed)
    with pytest.raises(ConstraintError):
        request.verify(Actor(), CALENDAR, 6)
    with pytest.raises(ConstraintError):
        request.reject(Actor(), CALENDAR, 6)


def test_reject_keeps_reason_and_may_be_verified_later():
    request = _request()

    request.reject(Actor(), CALENDAR, 6, CalendarEntryRequestRejectionReason.irrelevant)

    assert request.review_status == CalendarEntryRequestReviewStatus.rejected
    event = request.domain_events[-1]
    assert event.rejection_reason == CalendarEntryRequestRejectionReason.irrelevant

    request.verify(Actor(), CALENDAR, 6)
    assert request.rejection_reason is None


def test_delete_raises_deleted_event():
    request = _request()

    request.delete(Actor(), CALENDAR, 6)

    assert isinstance(request.domain_events[-1], events.CalendarEntryRequestDeleted)
