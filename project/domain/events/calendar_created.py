from typing import Optional

from project.domain.types import ObjectId

from .base import Event


class CalendarCreated(Event):
    id: ObjectId
    admin_unit_id: ObjectId
    name: str
    description: Optional[str] = None
    private: bool = False
    incoming_reference_requests_allowed: bool = False
