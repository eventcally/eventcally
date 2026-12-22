from datetime import datetime
from typing import List, Optional

from pydantic import ConfigDict

from project.application.read_models.audit_read_model import AuditReadModel
from project.application.read_models.base_read_model import BaseReadModel
from project.application.read_models.calendar_read_models import CalendarRefReadModel
from project.application.read_models.event_read_models import (
    EventDateReadModel,
    EventDetailReadModel,
)
from project.application.read_models.event_ref_read_model import EventRefReadModel
from project.domain.models.enums.calendar_entry_request_rejection_reason import (
    CalendarEntryRequestRejectionReason,
)
from project.domain.models.enums.calendar_entry_request_review_status import (
    CalendarEntryRequestReviewStatus,
)
from project.domain.types.object_id import ObjectId


class CalendarEntryRequestReadModel(BaseReadModel):
    """A request to put `event` into `calendar`."""

    model_config = ConfigDict(frozen=True)

    id: ObjectId
    calendar_id: ObjectId
    event_id: ObjectId
    review_status: CalendarEntryRequestReviewStatus
    rejection_reason: Optional[CalendarEntryRequestRejectionReason] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    event: EventRefReadModel
    calendar: CalendarRefReadModel
    audit: Optional[AuditReadModel] = None  # get queries only


class CalendarEntryRequestReviewReadModel(CalendarEntryRequestReadModel):
    """The review page: the request with the full event and its upcoming dates."""

    event: EventDetailReadModel
    upcoming_dates: List[EventDateReadModel] = []
