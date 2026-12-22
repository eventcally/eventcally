from project.domain.types import ObjectId

from .base import Event


class EventAddedToCalendar(Event):
    id: ObjectId  # calendar entry id (-1 until the repository backfills it)
    calendar_id: ObjectId
    calendar_name: str
    calendar_admin_unit_id: ObjectId  # organization owning the calendar
    event_id: ObjectId
    admin_unit_id: ObjectId  # organization owning the event
    # Added because a calendar entry request was approved (the review mail covers it).
    via_request: bool = False
