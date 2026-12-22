from typing import List, Optional

from pydantic import Field

from project.application.queries.base import Query
from project.application.read_models.calendar_read_models import CalendarRefReadModel
from project.domain.types.object_id import ObjectId


class LookupRequestableCalendarsQuery(Query[List[CalendarRefReadModel]]):
    """Calendars that can be requested: public, accepting requests, of another
    verified organization, whose name or whose organization's name contains
    `keyword`. The requester is the organization of `event_id` (calendars that
    already have the event or a request for it are left out) or `admin_unit_id`.
    `calendar_id` restricts the result to that calendar. Requires
    `outgoing_calendar_entry_requests:write` on the requester."""

    keyword: str = ""
    event_id: Optional[ObjectId] = None
    admin_unit_id: Optional[ObjectId] = None
    calendar_id: Optional[ObjectId] = None
    limit: int = Field(default=10, ge=1, le=50)
