from types import SimpleNamespace

from dependency_injector.wiring import Provide, inject
from flask import abort, flash, url_for
from flask_babel import gettext

from project.application.commands import (
    RequestCalendarEntryCommand,
    WithdrawCalendarEntryRequestCommand,
)
from project.application.message_bus import MessageBus
from project.application.queries import (
    EventSearchCriteria,
    GetEventDetailQuery,
    GetOutgoingCalendarEntryRequestQuery,
    ListIncomingCalendarEntryRequestsQuery,
    ListOutgoingCalendarEntryRequestsQuery,
    LookupRequestableCalendarsQuery,
    PageRequest,
    SearchEventsQuery,
)
from project.application.query_bus import QueryBus
from project.container import Application
from project.domain.errors.unauthorized_error import UnauthorizedError
from project.domain.models.enums.calendar_entry_request_review_status import (
    CalendarEntryRequestReviewStatus,
)
from project.domain.models.enums.event_public_status import EventPublicStatus
from project.presentation.bff.errors import FieldValidationError
from project.presentation.bff.manage import bff_manage_bp
from project.presentation.bff.manage.events import LOOKUP_PER_PAGE
from project.presentation.bff.manage.organization_form import actor
from project.presentation.bff.manage.schemas import (
    CalendarEntryRequestCreate,
    CalendarEntryRequestForm,
    CalendarEntryRequestListItem,
    CalendarEntryRequestListPage,
    CalendarEntryRequestSaved,
    EventReferenceRequestListParams,
    ManageAudit,
    ManageDeleted,
    ManageDeleteSave,
    ManageIntChoice,
    ManageRef,
    ManageRefList,
    ManageRefParams,
    OutgoingCalendarEntryRequestRead,
    RequestableCalendar,
    RequestableCalendarList,
)
from project.presentation.bff.routing import bff_route
from project.presentation.shared.access import (
    can_request_calendar_entry,
    can_request_calendar_entry_from_admin_unit,
    get_admin_unit_for_manage,
    has_access,
)
from project.presentation.shared.query_results import result_or_404
from project.shared.dateutils import get_today
from project.shared.utils import get_localized_enum_name

_INCOMING_READ = "incoming_calendar_entry_requests:read"
_OUTGOING_READ = "outgoing_calendar_entry_requests:read"
_INCOMING_WRITE = "incoming_calendar_entry_requests:write"
_OUTGOING_WRITE = "outgoing_calendar_entry_requests:write"


def _has(id: int, permission: str) -> bool:
    return has_access(SimpleNamespace(id=id), permission)


def _access_or_forbidden(id: int, permission: str):
    if not _has(id, permission):
        raise UnauthorizedError()


def _review_status_choices() -> list[ManageIntChoice]:
    return [ManageIntChoice(value=-1, label=gettext("All"))] + [
        ManageIntChoice(value=int(status), label=str(get_localized_enum_name(status)))
        for status in CalendarEntryRequestReviewStatus
    ]


def _review_status_or_none(value):
    try:
        return CalendarEntryRequestReviewStatus(int(value))
    except (TypeError, ValueError):
        return None


def _list_page(page, can_write, organization, can_review, can_withdraw):
    if page.is_out_of_range:
        abort(404)

    return CalendarEntryRequestListPage(
        items=[
            CalendarEntryRequestListItem(
                id=r.id,
                event_id=r.event.id,
                event_name=r.event.name,
                calendar_id=r.calendar.id,
                calendar_name=r.calendar.name,
                organization_id=organization(r).id,
                organization_name=organization(r).name,
                review_status=int(r.review_status),
                review_status_label=str(get_localized_enum_name(r.review_status)),
                created_at=r.created_at,
                can_review=can_review(r),
                can_withdraw=can_withdraw,
            )
            for r in page.items
        ],
        page=page.page,
        per_page=page.per_page,
        total=page.total,
        pages=page.pages,
        can_write=can_write,
        review_status_choices=_review_status_choices(),
    )


@bff_route(
    bff_manage_bp,
    "/organizations/<int:id>/incoming-calendar-entry-requests",
    query=EventReferenceRequestListParams,
    response=CalendarEntryRequestListPage,
    summary="List the calendar entry requests to an organization",
)
@inject
def list_incoming_calendar_entry_requests(
    id: int,
    query: EventReferenceRequestListParams,
    query_bus: QueryBus = Provide[Application.cqrs.query_bus],
):
    _access_or_forbidden(id, _INCOMING_READ)
    page = result_or_404(
        query_bus.handle(
            ListIncomingCalendarEntryRequestsQuery(
                admin_unit_id=id,
                review_status=_review_status_or_none(query.review_status),
                page=query.to_page_request(),
            )
        )
    )
    can_write = _has(id, _INCOMING_WRITE)

    return _list_page(
        page,
        can_write,
        lambda r: r.event.admin_unit,
        lambda r: can_write
        and r.review_status != CalendarEntryRequestReviewStatus.verified,
        False,
    )


@bff_route(
    bff_manage_bp,
    "/organizations/<int:id>/outgoing-calendar-entry-requests",
    query=EventReferenceRequestListParams,
    response=CalendarEntryRequestListPage,
    summary="List the calendar entry requests of an organization's events",
)
@inject
def list_outgoing_calendar_entry_requests(
    id: int,
    query: EventReferenceRequestListParams,
    query_bus: QueryBus = Provide[Application.cqrs.query_bus],
):
    _access_or_forbidden(id, _OUTGOING_READ)
    page = result_or_404(
        query_bus.handle(
            ListOutgoingCalendarEntryRequestsQuery(
                admin_unit_id=id,
                review_status=_review_status_or_none(query.review_status),
                page=query.to_page_request(),
            )
        )
    )
    can_write = _has(id, _OUTGOING_WRITE)

    return _list_page(
        page,
        can_write,
        lambda r: r.calendar.organization,
        lambda r: False,
        can_write,
    )


def _outgoing_or_404(id: int, request_id: int, query_bus: QueryBus):
    request = result_or_404(
        query_bus.handle(GetOutgoingCalendarEntryRequestQuery(id=request_id))
    )

    # Do not reveal the requests of other organizations.
    if request.event.admin_unit.id != id:
        abort(404)

    return request


def _list_url(id: int) -> str:
    return url_for("manage_admin_unit.outgoing_calendar_entry_requests", id=id)


@bff_route(
    bff_manage_bp,
    "/organizations/<int:id>/outgoing-calendar-entry-requests/<int:request_id>",
    response=OutgoingCalendarEntryRequestRead,
    summary="Get an outgoing calendar entry request",
)
@inject
def get_outgoing_calendar_entry_request(
    id: int,
    request_id: int,
    query_bus: QueryBus = Provide[Application.cqrs.query_bus],
):
    _access_or_forbidden(id, _OUTGOING_READ)
    request = _outgoing_or_404(id, request_id, query_bus)

    return OutgoingCalendarEntryRequestRead(
        id=request.id,
        event_id=request.event.id,
        event_name=request.event.name,
        calendar_id=request.calendar.id,
        calendar_name=request.calendar.name,
        organization_id=request.calendar.organization.id,
        organization_name=request.calendar.organization.name,
        review_status=int(request.review_status),
        review_status_label=str(get_localized_enum_name(request.review_status)),
        rejection_reason_label=(
            str(get_localized_enum_name(request.rejection_reason))
            if request.rejection_reason
            else None
        ),
        can_withdraw=_has(id, _OUTGOING_WRITE),
        list_url=_list_url(id),
        audit=ManageAudit(**request.audit.model_dump()) if request.audit else None,
    )


@bff_route(
    bff_manage_bp,
    "/organizations/<int:id>/outgoing-calendar-entry-requests/<int:request_id>/withdraw",
    method="POST",
    body=ManageDeleteSave,
    response=ManageDeleted,
    summary="Withdraw a calendar entry request",
)
@inject
def withdraw_calendar_entry_request(
    id: int,
    request_id: int,
    body: ManageDeleteSave,
    message_bus: MessageBus = Provide[Application.cqrs.message_bus],
    query_bus: QueryBus = Provide[Application.cqrs.query_bus],
):
    _access_or_forbidden(id, _OUTGOING_WRITE)
    _outgoing_or_404(id, request_id, query_bus)
    message_bus.handle_command(
        WithdrawCalendarEntryRequestCommand(actor=actor(), id=request_id)
    )
    message = gettext("Calendar request successfully withdrawn")

    if not body.inline:
        flash(message, "success")

    return ManageDeleted(message=message, redirect_url=_list_url(id))


def requestable_calendar(calendar) -> RequestableCalendar:
    return RequestableCalendar(
        id=calendar.id,
        name=calendar.name,
        organization_id=calendar.organization.id,
        organization_name=calendar.organization.name,
    )


def get_request_success_text(calendar_name: str) -> str:
    return gettext(
        "Request for the calendar %(calendar)s successfully created. You will be notified after the other organization reviews the event.",
        calendar=calendar_name,
    )


def _event_or_error(id: int, event_id: int, query_bus: QueryBus):
    _access_or_forbidden(id, _OUTGOING_WRITE)
    event = result_or_404(query_bus.handle(GetEventDetailQuery(id=event_id)))

    # Do not reveal the events of other organizations.
    if event.admin_unit_id != id:
        abort(404)

    if not can_request_calendar_entry(event):
        raise UnauthorizedError()

    return event


@bff_route(
    bff_manage_bp,
    "/organizations/<int:id>/events/<int:event_id>/calendar-entry-request-form",
    response=CalendarEntryRequestForm,
    summary="Get the form to request a calendar entry of an event",
)
@inject
def get_calendar_entry_request_form(
    id: int,
    event_id: int,
    query_bus: QueryBus = Provide[Application.cqrs.query_bus],
):
    event = _event_or_error(id, event_id, query_bus)
    return CalendarEntryRequestForm(
        event=ManageRef(id=event.id, name=event.name), list_url=_list_url(id)
    )


@bff_route(
    bff_manage_bp,
    "/organizations/<int:id>/events/<int:event_id>/requestable-calendars",
    query=ManageRefParams,
    response=RequestableCalendarList,
    summary="Look up the calendars an event can be requested for",
)
@inject
def lookup_requestable_calendars_of_event(
    id: int,
    event_id: int,
    query: ManageRefParams,
    query_bus: QueryBus = Provide[Application.cqrs.query_bus],
):
    _event_or_error(id, event_id, query_bus)
    calendars = query_bus.handle(
        LookupRequestableCalendarsQuery(
            event_id=event_id, keyword=query.keyword or "", limit=LOOKUP_PER_PAGE
        )
    )
    return RequestableCalendarList(items=[requestable_calendar(c) for c in calendars])


@bff_route(
    bff_manage_bp,
    "/organizations/<int:id>/requestable-calendars",
    query=ManageRefParams,
    response=RequestableCalendarList,
    summary="Look up the calendars a new event can be requested for",
)
@inject
def lookup_requestable_calendars(
    id: int,
    query: ManageRefParams,
    query_bus: QueryBus = Provide[Application.cqrs.query_bus],
):
    _access_or_forbidden(id, _OUTGOING_WRITE)
    calendars = query_bus.handle(
        LookupRequestableCalendarsQuery(
            admin_unit_id=id, keyword=query.keyword or "", limit=LOOKUP_PER_PAGE
        )
    )
    return RequestableCalendarList(items=[requestable_calendar(c) for c in calendars])


@bff_route(
    bff_manage_bp,
    "/organizations/<int:id>/calendar-entry-request-events",
    query=ManageRefParams,
    response=ManageRefList,
    summary="Look up the published upcoming events that can be suggested",
)
@inject
def lookup_calendar_entry_request_events(
    id: int,
    query: ManageRefParams,
    query_bus: QueryBus = Provide[Application.cqrs.query_bus],
):
    _access_or_forbidden(id, _OUTGOING_WRITE)
    page = query_bus.handle(
        SearchEventsQuery(
            criteria=EventSearchCriteria(
                admin_unit_id=id,
                name=query.keyword or None,
                public_status=[EventPublicStatus.published],
                date_from=get_today(),
            ),
            page=PageRequest(page=1, per_page=LOOKUP_PER_PAGE),
        )
    )
    return ManageRefList(items=[ManageRef(id=e.id, name=e.name) for e in page.items])


@bff_route(
    bff_manage_bp,
    "/organizations/<int:id>/events/<int:event_id>/calendar-entry-requests",
    method="POST",
    body=CalendarEntryRequestCreate,
    response=CalendarEntryRequestSaved,
    status=201,
    summary="Request a calendar entry of an event",
)
@inject
def create_calendar_entry_request(
    id: int,
    event_id: int,
    body: CalendarEntryRequestCreate,
    message_bus: MessageBus = Provide[Application.cqrs.message_bus],
    query_bus: QueryBus = Provide[Application.cqrs.query_bus],
):
    _access_or_forbidden(id, _OUTGOING_WRITE)
    event = result_or_404(query_bus.handle(GetEventDetailQuery(id=event_id)))

    if event.admin_unit_id != id:
        abort(404)

    if not can_request_calendar_entry_from_admin_unit(get_admin_unit_for_manage(id)):
        raise UnauthorizedError()

    if body.calendar_id is None:
        raise FieldValidationError(["calendar_id"], gettext("This field is required."))

    # The command refuses what cannot be requested.
    result = message_bus.handle_command(
        RequestCalendarEntryCommand(
            actor=actor(), calendar_id=body.calendar_id, event_id=event_id
        )
    )
    request = result_or_404(
        query_bus.handle(GetOutgoingCalendarEntryRequestQuery(id=result.id))
    )
    message = get_request_success_text(request.calendar.name)

    if not body.inline:
        flash(message, "success")

    return CalendarEntryRequestSaved(
        id=result.id, message=message, redirect_url=_list_url(id)
    )
