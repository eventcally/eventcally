import abc
from typing import Optional, Set

from project.domain.models.aggregates.calendar_entry_request_aggregate import (
    CalendarEntryRequestAggregate,
)


class AbstractCalendarEntryRequestRepository(abc.ABC):
    def __init__(self):
        self.seen: Set[CalendarEntryRequestAggregate] = set()

    def add(self, request: CalendarEntryRequestAggregate):
        self._add(request)
        self.seen.add(request)

    def update(self, request: CalendarEntryRequestAggregate):
        self._update(request)
        self.seen.add(request)

    def get(self, object_id: int) -> Optional[CalendarEntryRequestAggregate]:
        request = self._get(object_id)
        if request:
            self.seen.add(request)
        return request

    def get_by_calendar_and_event(
        self, calendar_id: int, event_id: int
    ) -> Optional[CalendarEntryRequestAggregate]:
        request = self._get_by_calendar_and_event(calendar_id, event_id)
        if request:
            self.seen.add(request)
        return request

    def remove(self, request: CalendarEntryRequestAggregate):
        self._remove(request)
        self.seen.add(request)

    @abc.abstractmethod
    def _add(self, request: CalendarEntryRequestAggregate):  # pragma: no cover
        raise NotImplementedError

    @abc.abstractmethod
    def _update(self, request: CalendarEntryRequestAggregate):  # pragma: no cover
        raise NotImplementedError

    @abc.abstractmethod
    def _get(
        self, object_id: int
    ) -> Optional[CalendarEntryRequestAggregate]:  # pragma: no cover
        raise NotImplementedError

    @abc.abstractmethod
    def _get_by_calendar_and_event(
        self, calendar_id: int, event_id: int
    ) -> Optional[CalendarEntryRequestAggregate]:  # pragma: no cover
        raise NotImplementedError

    @abc.abstractmethod
    def _remove(self, request: CalendarEntryRequestAggregate):  # pragma: no cover
        raise NotImplementedError
