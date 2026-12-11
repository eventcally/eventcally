"""Event added to calendar data model."""

from project.application.webhooks.abstract_webhook_mapper_context import (
    AbstractWebhookMapperContext,
)
from project.application.webhooks.payloads.nested.payload_actor import PayloadActor
from project.application.webhooks.payloads.webhook_payload_base import (
    WebhookPayloadBase,
)
from project.domain import events
from project.domain.types import ObjectId


class EventAddedToCalendarPayload(WebhookPayloadBase):
    id: ObjectId
    organization_id: ObjectId
    calendar_id: ObjectId
    calendar_name: str
    calendar_organization_id: ObjectId

    @classmethod
    def from_event(
        cls, e: events.EventAddedToCalendar, ctx: AbstractWebhookMapperContext
    ):
        return cls(
            actor=PayloadActor.from_event(e.actor, ctx),
            id=e.event_id,
            organization_id=e.admin_unit_id,
            calendar_id=e.calendar_id,
            calendar_name=e.calendar_name,
            calendar_organization_id=e.calendar_admin_unit_id,
        )
