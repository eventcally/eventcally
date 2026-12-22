from typing import Optional

from project.domain.models.enums.calendar_entry_request_rejection_reason import (
    CalendarEntryRequestRejectionReason,
)
from project.domain.types import ObjectId

from .base import Command


class RejectCalendarEntryRequestCommand(Command):
    id: ObjectId
    rejection_reason: Optional[CalendarEntryRequestRejectionReason] = None
