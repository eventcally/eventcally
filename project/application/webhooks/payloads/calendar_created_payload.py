"""Calendar created data model."""

from typing import Optional

from project.application.webhooks.abstract_webhook_mapper_context import (
    AbstractWebhookMapperContext,
)
from project.application.webhooks.payloads.nested.payload_actor import PayloadActor
from project.application.webhooks.payloads.webhook_payload_base import (
    WebhookPayloadBase,
)
from project.domain import events


class CalendarCreatedPayload(WebhookPayloadBase):
    id: int
    organization_id: int
    name: str
    description: Optional[str] = None
    private: bool
    incoming_reference_requests_allowed: bool

    @classmethod
    def from_event(cls, e: events.CalendarCreated, ctx: AbstractWebhookMapperContext):
        return cls(
            actor=PayloadActor.from_event(e.actor, ctx),
            id=e.id,
            organization_id=e.admin_unit_id,
            name=e.name,
            description=e.description,
            private=e.private,
            incoming_reference_requests_allowed=e.incoming_reference_requests_allowed,
        )
