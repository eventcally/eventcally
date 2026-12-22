from __future__ import annotations

from typing import Optional

from project.domain import events
from project.domain.errors import ConstraintError
from project.domain.models.aggregates.base_aggregate import BaseAggregate
from project.domain.models.aggregates.calendar_aggregate import CalendarAggregate
from project.domain.models.entities.actor import Actor
from project.domain.models.enums.calendar_entry_request_rejection_reason import (
    CalendarEntryRequestRejectionReason,
)
from project.domain.models.enums.calendar_entry_request_review_status import (
    CalendarEntryRequestReviewStatus,
)
from project.domain.translation import dummy_gettext
from project.domain.types.object_id import ObjectId


class CalendarEntryRequestAggregate(BaseAggregate):
    """A request of an event's organization to put the event into a calendar of
    another organization. Events carry the calendar and both organizations, so the
    methods take the calendar and the event's organization."""

    id: ObjectId
    calendar_id: ObjectId
    event_id: ObjectId
    review_status: CalendarEntryRequestReviewStatus = (
        CalendarEntryRequestReviewStatus.inbox
    )
    rejection_reason: Optional[CalendarEntryRequestRejectionReason] = None

    @classmethod
    def create(
        cls,
        actor: Actor,
        calendar: CalendarAggregate,
        event_admin_unit_id: ObjectId,
        event_id: ObjectId,
    ) -> CalendarEntryRequestAggregate:
        instance = cls(id=-1, calendar_id=calendar.id, event_id=event_id)
        instance._record(
            events.CalendarEntryRequestCreated, actor, calendar, event_admin_unit_id
        )
        return instance

    def verify(
        self, actor: Actor, calendar: CalendarAggregate, event_admin_unit_id: ObjectId
    ):
        self._ensure_not_yet_verified()

        self.review_status = CalendarEntryRequestReviewStatus.verified
        self.rejection_reason = None

        self._record(
            events.CalendarEntryRequestReviewed, actor, calendar, event_admin_unit_id
        )

    def reject(
        self,
        actor: Actor,
        calendar: CalendarAggregate,
        event_admin_unit_id: ObjectId,
        rejection_reason: Optional[CalendarEntryRequestRejectionReason] = None,
    ):
        self._ensure_not_yet_verified()

        self.review_status = CalendarEntryRequestReviewStatus.rejected
        self.rejection_reason = rejection_reason

        self._record(
            events.CalendarEntryRequestReviewed, actor, calendar, event_admin_unit_id
        )

    def delete(
        self, actor: Actor, calendar: CalendarAggregate, event_admin_unit_id: ObjectId
    ):
        self._record(
            events.CalendarEntryRequestDeleted, actor, calendar, event_admin_unit_id
        )

    def _ensure_not_yet_verified(self):
        if self.review_status == CalendarEntryRequestReviewStatus.verified:
            raise ConstraintError(dummy_gettext("Calendar request already verified."))

    def _record(
        self,
        event_type: type,
        actor: Actor,
        calendar: CalendarAggregate,
        event_admin_unit_id: ObjectId,
    ):
        self.domain_events.append(
            event_type(
                actor=actor,
                id=self.id,
                calendar_id=calendar.id,
                calendar_name=calendar.name,
                calendar_admin_unit_id=calendar.admin_unit_id,
                event_id=self.event_id,
                admin_unit_id=event_admin_unit_id,
                review_status=self.review_status,
                rejection_reason=self.rejection_reason,
            )
        )
