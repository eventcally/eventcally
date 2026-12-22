from typing import Optional

from project.application.queries.base import Query
from project.application.read_models.calendar_entry_request_read_models import (
    CalendarEntryRequestReadModel,
)
from project.domain.types.object_id import ObjectId


class GetOutgoingCalendarEntryRequestQuery(
    Query[Optional[CalendarEntryRequestReadModel]]
):
    """`None` if the request does not exist. Requires
    `outgoing_calendar_entry_requests:read` on the event's organization."""

    id: ObjectId
