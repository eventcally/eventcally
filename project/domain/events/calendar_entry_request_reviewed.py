from typing import Optional

from project.domain.models.enums.calendar_entry_request_rejection_reason import (
    CalendarEntryRequestRejectionReason,
)
from project.domain.models.enums.calendar_entry_request_review_status import (
    CalendarEntryRequestReviewStatus,
)
from project.domain.types import ObjectId

from .base import Event


class CalendarEntryRequestReviewed(Event):
    id: ObjectId  # request id (-1 until the repository backfills it)
    calendar_id: ObjectId
    calendar_name: str
    calendar_admin_unit_id: ObjectId  # organization owning the calendar
    event_id: ObjectId
    admin_unit_id: ObjectId  # organization owning the event
    review_status: CalendarEntryRequestReviewStatus
    rejection_reason: Optional[CalendarEntryRequestRejectionReason] = None
