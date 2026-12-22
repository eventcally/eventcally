from typing import List

from project.application.queries.base import Query
from project.application.read_models.calendar_read_models import CalendarRefReadModel
from project.domain.types.object_id import ObjectId


class ListCalendarEntryRequestSuggestionsQuery(Query[List[CalendarRefReadModel]]):
    """Calendars `admin_unit_id` asked before and may still request, newest first.
    Requires `outgoing_calendar_entry_requests:write`; without it the list is
    empty."""

    admin_unit_id: ObjectId
    max_choices: int = 5
