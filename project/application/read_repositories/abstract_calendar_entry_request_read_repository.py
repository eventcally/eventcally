import abc
from typing import List, Optional

from project.application.queries.list_incoming_calendar_entry_requests_query import (
    ListIncomingCalendarEntryRequestsQuery,
)
from project.application.queries.list_outgoing_calendar_entry_requests_query import (
    ListOutgoingCalendarEntryRequestsQuery,
)
from project.application.read_models.calendar_entry_request_read_models import (
    CalendarEntryRequestReadModel,
)
from project.application.read_models.calendar_read_models import CalendarRefReadModel
from project.application.read_models.page import Page
from project.domain.types.object_id import ObjectId


class AbstractCalendarEntryRequestReadRepository(abc.ABC):
    @abc.abstractmethod
    def organization_exists(self, admin_unit_id: ObjectId) -> bool:  # pragma: no cover
        raise NotImplementedError

    @abc.abstractmethod
    def list_incoming(
        self, query: ListIncomingCalendarEntryRequestsQuery
    ) -> Page[CalendarEntryRequestReadModel]:  # pragma: no cover
        raise NotImplementedError

    @abc.abstractmethod
    def list_outgoing(
        self, query: ListOutgoingCalendarEntryRequestsQuery
    ) -> Page[CalendarEntryRequestReadModel]:  # pragma: no cover
        raise NotImplementedError

    @abc.abstractmethod
    def get(
        self, object_id: ObjectId
    ) -> Optional[CalendarEntryRequestReadModel]:  # pragma: no cover
        raise NotImplementedError

    @abc.abstractmethod
    def event_admin_unit_id(
        self, event_id: ObjectId
    ) -> Optional[ObjectId]:  # pragma: no cover
        raise NotImplementedError

    @abc.abstractmethod
    def lookup_requestable(
        self,
        admin_unit_id: ObjectId,
        keyword: str,
        limit: int,
        event_id: Optional[ObjectId] = None,
        calendar_id: Optional[ObjectId] = None,
    ) -> List[CalendarRefReadModel]:  # pragma: no cover
        """Calendars `admin_unit_id` may request: public, accepting requests, of
        another verified organization; with `event_id` without a request or entry
        for that event."""
        raise NotImplementedError

    @abc.abstractmethod
    def list_requested_calendars(
        self, admin_unit_id: ObjectId, limit: int
    ) -> List[CalendarRefReadModel]:  # pragma: no cover
        """Requestable calendars the organization asked before, newest first."""
        raise NotImplementedError

    @abc.abstractmethod
    def any_accepts_requests(
        self, exclude_admin_unit_id: ObjectId
    ) -> bool:  # pragma: no cover
        raise NotImplementedError
