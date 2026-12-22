from flask import abort, g, make_response
from flask_apispec import doc, marshal_with, use_kwargs

from project.application.commands import (
    RequestCalendarEntryCommand,
    VerifyCalendarEntryRequestCommand,
    WithdrawCalendarEntryRequestCommand,
)
from project.application.queries import (
    GetEventDetailQuery,
    GetIncomingCalendarEntryRequestQuery,
    GetOutgoingCalendarEntryRequestQuery,
    ListIncomingCalendarEntryRequestsQuery,
    ListOutgoingCalendarEntryRequestsQuery,
    ResourceKind,
)
from project.domain.errors.unauthorized_error import UnauthorizedError
from project.presentation.api import add_api_resource
from project.presentation.api.calendar_entry_request.schemas import (
    CalendarEntryRequestCreateRequestPlainSchema,
    CalendarEntryRequestIdSchema,
    CalendarEntryRequestListRequestSchema,
    CalendarEntryRequestListResponseSchema,
    CalendarEntryRequestPostRequestSchema,
    CalendarEntryRequestRejectRequestPlainSchema,
    CalendarEntryRequestRejectRequestSchema,
    CalendarEntryRequestSchema,
)
from project.presentation.api.resources import (
    BaseResource,
    require_organization_api_access,
)
from project.presentation.shared.access import can_request_calendar_entry
from project.presentation.shared.query_args import (
    page_request_from_kwargs,
    trackable_criteria_from_kwargs,
    trackable_sort_from_kwargs,
)
from project.presentation.shared.query_results import (
    abort_if_page_out_of_range,
    result_or_404,
)

_TAGS = ["Organizations", "Calendar Entry Requests"]


def _list(resource, query_cls, id, kwargs):
    query = query_cls(
        admin_unit_id=id,
        trackable=trackable_criteria_from_kwargs(kwargs),
        sort=trackable_sort_from_kwargs(kwargs),
        page=page_request_from_kwargs(kwargs),
    )
    page = result_or_404(resource.query_bus.handle(query))
    abort_if_page_out_of_range(page)
    return page


class OrganizationOutgoingCalendarEntryRequestListResource(BaseResource):
    @doc(summary="List outgoing calendar entry requests", tags=_TAGS)
    @use_kwargs(CalendarEntryRequestListRequestSchema, location=("query"))
    @marshal_with(CalendarEntryRequestListResponseSchema)
    @require_organization_api_access(
        "organization.outgoing_calendar_entry_requests:read"
    )
    def get(self, id, **kwargs):
        return _list(self, ListOutgoingCalendarEntryRequestsQuery, id, kwargs)

    @doc(summary="Add calendar entry request", tags=_TAGS)
    @use_kwargs(CalendarEntryRequestPostRequestSchema, location="json", apply=False)
    @marshal_with(CalendarEntryRequestIdSchema, 201)
    @require_organization_api_access(
        "organization.outgoing_calendar_entry_requests:write"
    )
    def post(self, id):
        data = self.load_command(CalendarEntryRequestCreateRequestPlainSchema)
        try:
            event = result_or_404(
                self.query_bus.handle(GetEventDetailQuery(id=data["event_id"]))
            )
        except UnauthorizedError:
            abort(404)

        if event.admin_unit_id != g.manage_admin_unit.id:
            abort(404)

        if not can_request_calendar_entry(event):
            abort(401)

        cmd = RequestCalendarEntryCommand(
            actor=self.app_context_provider.get_current_actor(),
            calendar_id=data["calendar_id"],
            event_id=event.id,
        )
        cmd_result = self.message_bus.handle_command(cmd)

        return {"id": cmd_result.id}, 201


class OrganizationOutgoingCalendarEntryRequestResource(BaseResource):
    @doc(summary="Get outgoing calendar entry request", tags=_TAGS)
    @marshal_with(CalendarEntryRequestSchema)
    @require_organization_api_access(
        "organization.outgoing_calendar_entry_requests:read",
        ResourceKind.calendar_entry_request,
        item_arg="calendar_entry_request_id",
    )
    def get(self, id, calendar_entry_request_id):
        return result_or_404(
            self.query_bus.handle(
                GetOutgoingCalendarEntryRequestQuery(id=calendar_entry_request_id)
            )
        )

    @doc(summary="Withdraw calendar entry request", tags=_TAGS)
    @marshal_with(None, 204)
    @require_organization_api_access(
        "organization.outgoing_calendar_entry_requests:write",
        ResourceKind.calendar_entry_request,
        item_arg="calendar_entry_request_id",
    )
    def delete(self, id, calendar_entry_request_id):
        cmd = WithdrawCalendarEntryRequestCommand(
            id=calendar_entry_request_id,
            actor=self.app_context_provider.get_current_actor(),
        )
        self.message_bus.handle_command(cmd)
        return make_response("", 204)


class OrganizationIncomingCalendarEntryRequestListResource(BaseResource):
    @doc(summary="List incoming calendar entry requests", tags=_TAGS)
    @use_kwargs(CalendarEntryRequestListRequestSchema, location=("query"))
    @marshal_with(CalendarEntryRequestListResponseSchema)
    @require_organization_api_access(
        "organization.incoming_calendar_entry_requests:read"
    )
    def get(self, id, **kwargs):
        return _list(self, ListIncomingCalendarEntryRequestsQuery, id, kwargs)


class OrganizationIncomingCalendarEntryRequestResource(BaseResource):
    @doc(summary="Get incoming calendar entry request", tags=_TAGS)
    @marshal_with(CalendarEntryRequestSchema)
    @require_organization_api_access(
        "organization.incoming_calendar_entry_requests:read",
        ResourceKind.calendar_entry_request_target,
        item_arg="calendar_entry_request_id",
    )
    def get(self, id, calendar_entry_request_id):
        return result_or_404(
            self.query_bus.handle(
                GetIncomingCalendarEntryRequestQuery(id=calendar_entry_request_id)
            )
        )


class OrganizationIncomingCalendarEntryRequestVerifyResource(BaseResource):
    @doc(summary="Verify calendar entry request", tags=_TAGS)
    @marshal_with(None, 204)
    @require_organization_api_access(
        "organization.incoming_calendar_entry_requests:write",
        ResourceKind.calendar_entry_request_target,
        item_arg="calendar_entry_request_id",
    )
    def post(self, id, calendar_entry_request_id):
        cmd = VerifyCalendarEntryRequestCommand(
            id=calendar_entry_request_id,
            actor=self.app_context_provider.get_current_actor(),
        )
        self.message_bus.handle_command(cmd)
        return make_response("", 204)


class OrganizationIncomingCalendarEntryRequestRejectResource(BaseResource):
    @doc(summary="Reject calendar entry request", tags=_TAGS)
    @use_kwargs(CalendarEntryRequestRejectRequestSchema, location="json", apply=False)
    @marshal_with(None, 204)
    @require_organization_api_access(
        "organization.incoming_calendar_entry_requests:write",
        ResourceKind.calendar_entry_request_target,
        item_arg="calendar_entry_request_id",
    )
    def post(self, id, calendar_entry_request_id):
        cmd = self.load_command(CalendarEntryRequestRejectRequestPlainSchema)
        self.message_bus.handle_command(cmd)
        return make_response("", 204)


_OUTGOING = "/organizations/<int:id>/outgoing-calendar-entry-requests"
_INCOMING = "/organizations/<int:id>/incoming-calendar-entry-requests"
_ITEM = "/<int:calendar_entry_request_id>"

add_api_resource(
    OrganizationOutgoingCalendarEntryRequestListResource,
    _OUTGOING,
    "api_v1_organization_outgoing_calendar_entry_requests",
)
add_api_resource(
    OrganizationOutgoingCalendarEntryRequestResource,
    _OUTGOING + _ITEM,
    "api_v1_organization_outgoing_calendar_entry_request",
)
add_api_resource(
    OrganizationIncomingCalendarEntryRequestListResource,
    _INCOMING,
    "api_v1_organization_incoming_calendar_entry_requests",
)
add_api_resource(
    OrganizationIncomingCalendarEntryRequestResource,
    _INCOMING + _ITEM,
    "api_v1_organization_incoming_calendar_entry_request",
)
add_api_resource(
    OrganizationIncomingCalendarEntryRequestVerifyResource,
    _INCOMING + _ITEM + "/verify",
    "api_v1_organization_incoming_calendar_entry_request_verify",
)
add_api_resource(
    OrganizationIncomingCalendarEntryRequestRejectResource,
    _INCOMING + _ITEM + "/reject",
    "api_v1_organization_incoming_calendar_entry_request_reject",
)
