from typing import Optional

from project.application.queries.base import Query
from project.application.queries.page_request import PageRequest
from project.application.queries.trackable_criteria import (
    TrackableCriteria,
    TrackableSort,
)
from project.application.read_models.calendar_entry_request_read_models import (
    CalendarEntryRequestReadModel,
)
from project.application.read_models.page import Page
from project.domain.models.enums.calendar_entry_request_review_status import (
    CalendarEntryRequestReviewStatus,
)
from project.domain.types.object_id import ObjectId


class ListIncomingCalendarEntryRequestsQuery(
    Query[Optional[Page[CalendarEntryRequestReadModel]]]
):
    """Requests to the organization's calendars, newest first; `None` if the organization does
    not exist. Requires `incoming_calendar_entry_requests:read`."""

    admin_unit_id: ObjectId
    review_status: Optional[CalendarEntryRequestReviewStatus] = None
    trackable: TrackableCriteria = TrackableCriteria()
    sort: Optional[TrackableSort] = None
    page: PageRequest = PageRequest()
