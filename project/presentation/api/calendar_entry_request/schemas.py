from marshmallow import fields, post_load
from marshmallow_enum import EnumField

from project.application.commands import RejectCalendarEntryRequestCommand
from project.domain.models.enums.calendar_entry_request_rejection_reason import (
    CalendarEntryRequestRejectionReason,
)
from project.domain.models.enums.calendar_entry_request_review_status import (
    CalendarEntryRequestReviewStatus,
)
from project.presentation.api.calendar.schemas import CalendarRefSchema
from project.presentation.api.event.schemas import (
    EventRefSchema,
    EventWriteIdPlainSchema,
    EventWriteIdSchema,
)
from project.presentation.api.organization.schemas import OrganizationRefSchema
from project.presentation.api.schemas import (
    IdSchemaMixin,
    PaginationRequestSchema,
    PaginationResponseSchema,
    PlainBaseSchema,
    TrackableRequestSchemaMixin,
    TrackableSchemaMixin,
    WriteIdPlainSchema,
)


class CalendarEntryRequestModelSchema(PlainBaseSchema):
    pass


class CalendarEntryRequestIdSchema(CalendarEntryRequestModelSchema, IdSchemaMixin):
    pass


class CalendarEntryRequestCalendarSchema(CalendarRefSchema):
    organization = fields.Nested(OrganizationRefSchema)


class CalendarEntryRequestSchema(CalendarEntryRequestIdSchema, TrackableSchemaMixin):
    review_status = EnumField(CalendarEntryRequestReviewStatus)
    rejection_reason = EnumField(CalendarEntryRequestRejectionReason)
    event = fields.Nested(EventRefSchema)
    calendar = fields.Nested(CalendarEntryRequestCalendarSchema)


class CalendarEntryRequestListRequestSchema(
    PaginationRequestSchema, TrackableRequestSchemaMixin
):
    pass


class CalendarEntryRequestListResponseSchema(PaginationResponseSchema):
    items = fields.List(
        fields.Nested(CalendarEntryRequestSchema),
        metadata={"description": "Calendar entry requests"},
    )


class CalendarEntryRequestPostRequestSchema(CalendarEntryRequestModelSchema):
    """Documents the request body."""

    event = fields.Nested(
        EventWriteIdSchema,
        required=True,
        metadata={"description": "Published event of your organization"},
    )
    calendar = fields.Nested(
        WriteIdPlainSchema,
        required=True,
        metadata={
            "description": "Public calendar of another organization that accepts "
            "requests."
        },
    )


class CalendarEntryRequestCreateRequestPlainSchema(PlainBaseSchema):
    """Loads the ids of `CalendarEntryRequestPostRequestSchema`."""

    event = fields.Nested(EventWriteIdPlainSchema, attribute="event_id", required=True)
    calendar = fields.Nested(WriteIdPlainSchema, attribute="calendar_id", required=True)


class CalendarEntryRequestRejectRequestSchema(CalendarEntryRequestModelSchema):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.make_post_schema()

    rejection_reason = EnumField(CalendarEntryRequestRejectionReason)


class CalendarEntryRequestRejectRequestPlainSchema(PlainBaseSchema):
    rejection_reason = EnumField(
        CalendarEntryRequestRejectionReason, allow_none=True, load_default=None
    )

    @post_load
    def make_instance(self, data, **kwargs):
        data["id"] = self.context.get("id")
        data["actor"] = self.context.get("actor")
        return RejectCalendarEntryRequestCommand(**data)
