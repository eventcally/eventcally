from typing import Optional

from project.application.queries.base import Query
from project.application.read_models.calendar_entry_request_read_models import (
    CalendarEntryRequestReviewReadModel,
)
from project.domain.types.object_id import ObjectId


class GetIncomingCalendarEntryRequestReviewQuery(
    Query[Optional[CalendarEntryRequestReviewReadModel]]
):
    """The request with its event for the review page, or `None`. Requires
    `incoming_calendar_entry_requests:read` on the calendar's organization."""

    id: ObjectId
