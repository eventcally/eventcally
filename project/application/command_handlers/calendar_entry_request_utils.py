from project.domain.abstract_unit_of_work import AbstractUnitOfWork
from project.domain.errors import NotFoundError
from project.domain.models.aggregates.calendar_entry_request_aggregate import (
    CalendarEntryRequestAggregate,
)
from project.domain.translation import dummy_gettext
from project.domain.types import ObjectId


def ensure_calendar_entry_request_exists(
    request_id: ObjectId, uow: AbstractUnitOfWork
) -> CalendarEntryRequestAggregate:
    request = uow.calendar_entry_requests.get(request_id)

    if not request:
        raise NotFoundError(dummy_gettext("Calendar request not found"))

    return request
