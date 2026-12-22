from typing import Optional

from project.application.queries.base import Query
from project.application.read_models.calendar_entry_request_read_models import (
    CalendarEntryRequestReadModel,
)
from project.domain.types.object_id import ObjectId


class GetIncomingCalendarEntryRequestQuery(
    Query[Optional[CalendarEntryRequestReadModel]]
):
    """`None` if the request does not exist. Requires
    `incoming_calendar_entry_requests:read` on the calendar's organization."""

    id: ObjectId
