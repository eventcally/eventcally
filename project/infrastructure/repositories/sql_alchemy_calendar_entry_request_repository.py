from typing import Optional

from project.domain.events.calendar_entry_request_created import (
    CalendarEntryRequestCreated,
)
from project.domain.models.aggregates.calendar_entry_request_aggregate import (
    CalendarEntryRequestAggregate,
)
from project.domain.repositories import AbstractCalendarEntryRequestRepository
from project.infrastructure.models.calendar_entry_request import CalendarEntryRequest
from project.infrastructure.sql_error_translation import flush


class SqlAlchemyCalendarEntryRequestRepository(AbstractCalendarEntryRequestRepository):
    def __init__(self, session):
        super().__init__()
        self.session = session

    def _add(self, request: CalendarEntryRequestAggregate):
        model = CalendarEntryRequest.from_aggregate(request)
        self.session.add(model)
        flush(self.session)

        request.id = model.id

        domain_event = request.get_first_domain_event_by_type(
            CalendarEntryRequestCreated
        )
        if domain_event:
            domain_event.id = model.id

    def _update(self, request: CalendarEntryRequestAggregate):
        model = self._get_model(request.id)
        model.fill_from_aggregate(request)
        self.session.merge(model)
        flush(self.session)

    def _get_model(self, object_id: int) -> Optional[CalendarEntryRequest]:
        return self.session.query(CalendarEntryRequest).filter_by(id=object_id).first()

    def _get(self, object_id: int) -> Optional[CalendarEntryRequestAggregate]:
        model = self._get_model(object_id)
        return CalendarEntryRequest.to_aggregate(model) if model else None

    def _get_by_calendar_and_event(
        self, calendar_id: int, event_id: int
    ) -> Optional[CalendarEntryRequestAggregate]:
        model = (
            self.session.query(CalendarEntryRequest)
            .filter_by(calendar_id=calendar_id, event_id=event_id)
            .first()
        )
        return CalendarEntryRequest.to_aggregate(model) if model else None

    def _remove(self, request: CalendarEntryRequestAggregate):
        model = self._get_model(request.id)
        self.session.delete(model)
        flush(self.session)
