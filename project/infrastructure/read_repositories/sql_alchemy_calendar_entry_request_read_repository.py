from typing import List, Optional

from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import aliased, contains_eager, undefer_group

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
from project.application.read_models.organization_ref_read_model import (
    OrganizationRefReadModel,
)
from project.application.read_models.page import Page
from project.application.read_repositories.abstract_calendar_entry_request_read_repository import (
    AbstractCalendarEntryRequestReadRepository,
)
from project.domain.models.enums.calendar_entry_request_rejection_reason import (
    CalendarEntryRequestRejectionReason,
)
from project.domain.models.enums.calendar_entry_request_review_status import (
    CalendarEntryRequestReviewStatus,
)
from project.domain.types.object_id import ObjectId
from project.infrastructure.models import (
    AdminUnit,
    Calendar,
    CalendarEntry,
    CalendarEntryRequest,
    Event,
)
from project.infrastructure.read_repositories.query_helpers import (
    paginate,
    trackable_filters,
    trackable_order,
)
from project.infrastructure.read_repositories.read_model_mappers import (
    audit_options,
    to_audit_read_model,
    to_event_ref_read_model,
)

EventAdminUnit = aliased(AdminUnit)
CalendarAdminUnit = aliased(AdminUnit)


def _select():
    return (
        select(CalendarEntryRequest)
        .join(CalendarEntryRequest.event)
        .join(EventAdminUnit, Event.admin_unit_id == EventAdminUnit.id)
        .join(CalendarEntryRequest.calendar)
        .join(CalendarAdminUnit, Calendar.admin_unit_id == CalendarAdminUnit.id)
        .options(
            undefer_group("trackable"),
            contains_eager(CalendarEntryRequest.event)
            .load_only(Event.id, Event.name, Event.admin_unit_id)
            .contains_eager(Event.admin_unit.of_type(EventAdminUnit))
            .load_only(EventAdminUnit.id, EventAdminUnit.name),
            contains_eager(CalendarEntryRequest.calendar)
            .load_only(Calendar.id, Calendar.name, Calendar.admin_unit_id)
            .contains_eager(Calendar.admin_unit.of_type(CalendarAdminUnit))
            .load_only(CalendarAdminUnit.id, CalendarAdminUnit.name),
        )
    )


def _requestable_filters(admin_unit_id: ObjectId) -> list:
    return [
        Calendar.private.is_(False),
        Calendar.incoming_reference_requests_allowed,
        Calendar.admin_unit_id != admin_unit_id,
        AdminUnit.is_verified,
    ]


class SqlAlchemyCalendarEntryRequestReadRepository(
    AbstractCalendarEntryRequestReadRepository
):
    def __init__(self, session):
        super().__init__()
        self.session = session

    def organization_exists(self, admin_unit_id: ObjectId) -> bool:
        return self.session.execute(
            select(exists().where(AdminUnit.id == admin_unit_id))
        ).scalar_one()

    def list_incoming(
        self, query: ListIncomingCalendarEntryRequestsQuery
    ) -> Page[CalendarEntryRequestReadModel]:
        return self._list([Calendar.admin_unit_id == query.admin_unit_id], query)

    def list_outgoing(
        self, query: ListOutgoingCalendarEntryRequestsQuery
    ) -> Page[CalendarEntryRequestReadModel]:
        return self._list([Event.admin_unit_id == query.admin_unit_id], query)

    def get(self, object_id: ObjectId) -> Optional[CalendarEntryRequestReadModel]:
        request = self.session.execute(
            _select()
            .where(CalendarEntryRequest.id == object_id)
            .options(*audit_options(CalendarEntryRequest))
        ).scalar_one_or_none()
        return (
            _to_model(request).model_copy(
                update={"audit": to_audit_read_model(request)}
            )
            if request
            else None
        )

    def event_admin_unit_id(self, event_id: ObjectId) -> Optional[ObjectId]:
        return self.session.execute(
            select(Event.admin_unit_id).where(Event.id == event_id)
        ).scalar_one_or_none()

    def lookup_requestable(
        self,
        admin_unit_id: ObjectId,
        keyword: str,
        limit: int,
        event_id: Optional[ObjectId] = None,
        calendar_id: Optional[ObjectId] = None,
    ) -> List[CalendarRefReadModel]:
        filters = _requestable_filters(admin_unit_id)

        if keyword:
            like = f"%{keyword}%"
            filters.append(or_(Calendar.name.ilike(like), AdminUnit.name.ilike(like)))

        if calendar_id is not None:
            filters.append(Calendar.id == calendar_id)

        if event_id is not None:
            for model in (CalendarEntry, CalendarEntryRequest):
                filters.append(
                    ~exists().where(
                        model.calendar_id == Calendar.id, model.event_id == event_id
                    )
                )

        stmt = (
            self._calendar_refs()
            .where(*filters)
            .order_by(
                func.lower(Calendar.name), func.lower(AdminUnit.name), Calendar.id
            )
            .limit(limit)
        )
        return self._to_calendar_refs(stmt)

    def list_requested_calendars(
        self, admin_unit_id: ObjectId, limit: int
    ) -> List[CalendarRefReadModel]:
        newest = (
            select(
                CalendarEntryRequest.calendar_id,
                func.max(CalendarEntryRequest.id).label("newest_id"),
            )
            .join(Event, Event.id == CalendarEntryRequest.event_id)
            .where(Event.admin_unit_id == admin_unit_id)
            .group_by(CalendarEntryRequest.calendar_id)
            .subquery()
        )
        stmt = (
            self._calendar_refs()
            .join(newest, newest.c.calendar_id == Calendar.id)
            .where(*_requestable_filters(admin_unit_id))
            .order_by(newest.c.newest_id.desc())
            .limit(limit)
        )
        return self._to_calendar_refs(stmt)

    def any_accepts_requests(self, exclude_admin_unit_id: ObjectId) -> bool:
        stmt = (
            select(Calendar.id)
            .join(AdminUnit, AdminUnit.id == Calendar.admin_unit_id)
            .where(*_requestable_filters(exclude_admin_unit_id))
        )
        return self.session.execute(select(stmt.exists())).scalar_one()

    def _calendar_refs(self):
        return select(Calendar.id, Calendar.name, AdminUnit.id, AdminUnit.name).join(
            AdminUnit, AdminUnit.id == Calendar.admin_unit_id
        )

    def _to_calendar_refs(self, stmt) -> List[CalendarRefReadModel]:
        return [
            CalendarRefReadModel(
                id=row[0],
                name=row[1],
                organization=OrganizationRefReadModel(id=row[2], name=row[3]),
            )
            for row in self.session.execute(stmt).all()
        ]

    def _list(self, filters, query) -> Page[CalendarEntryRequestReadModel]:
        if query.review_status is not None:
            filters = [
                *filters,
                CalendarEntryRequest.review_status == int(query.review_status),
            ]

        filters = [*filters, *trackable_filters(CalendarEntryRequest, query.trackable)]
        stmt = (
            _select()
            .where(*filters)
            .order_by(
                *trackable_order(CalendarEntryRequest, query.sort),
                CalendarEntryRequest.created_at.desc(),
                CalendarEntryRequest.id,
            )
        )
        count_stmt = (
            select(CalendarEntryRequest.id)
            .join(CalendarEntryRequest.event)
            .join(CalendarEntryRequest.calendar)
            .where(*filters)
        )
        return paginate(
            self.session, stmt, count_stmt, query.page, lambda row: _to_model(row[0])
        )


def _to_model(request) -> CalendarEntryRequestReadModel:
    calendar = request.calendar

    return CalendarEntryRequestReadModel(
        id=request.id,
        calendar_id=request.calendar_id,
        event_id=request.event_id,
        review_status=CalendarEntryRequestReviewStatus(request.review_status),
        rejection_reason=(
            CalendarEntryRequestRejectionReason(request.rejection_reason)
            if request.rejection_reason
            else None
        ),
        created_at=request.created_at,
        updated_at=request.updated_at,
        event=to_event_ref_read_model(request.event),
        calendar=CalendarRefReadModel(
            id=calendar.id,
            name=calendar.name,
            organization=OrganizationRefReadModel(
                id=calendar.admin_unit.id, name=calendar.admin_unit.name
            ),
        ),
    )
