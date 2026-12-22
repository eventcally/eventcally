"""Calendar updated data model."""

from project.application.webhooks.abstract_webhook_mapper_context import (
    AbstractWebhookMapperContext,
)
from project.application.webhooks.payloads.nested.payload_actor import PayloadActor
from project.application.webhooks.payloads.webhook_payload_base import (
    WebhookPayloadBase,
)
from project.domain import events
from project.domain.types import OptionalChangedValue
from project.domain.types.changed_value import OptionalChangedOptionalValue
from project.domain.types.optional_changed_value_field_factory import (
    OptionalChangedValueField,
)


class CalendarUpdatedPayload(WebhookPayloadBase):
    id: int
    organization_id: int
    name: OptionalChangedValue[str] = OptionalChangedValueField()
    description: OptionalChangedOptionalValue[str] = OptionalChangedValueField()
    private: OptionalChangedValue[bool] = OptionalChangedValueField()
    incoming_reference_requests_allowed: OptionalChangedValue[bool] = (
        OptionalChangedValueField()
    )

    @classmethod
    def from_event(cls, e: events.CalendarUpdated, ctx: AbstractWebhookMapperContext):
        return cls(
            actor=PayloadActor.from_event(e.actor, ctx),
            id=e.id,
            organization_id=e.admin_unit_id,
            name=e.name,
            description=e.description,
            private=e.private,
            incoming_reference_requests_allowed=e.incoming_reference_requests_allowed,
        )
