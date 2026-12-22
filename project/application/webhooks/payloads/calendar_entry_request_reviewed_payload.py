"""Calendar entry request reviewed data model."""

from typing import Optional

from project.application.webhooks.abstract_webhook_mapper_context import (
    AbstractWebhookMapperContext,
)
from project.application.webhooks.payloads.nested.payload_actor import PayloadActor
from project.application.webhooks.payloads.webhook_payload_base import (
    WebhookPayloadBase,
)
from project.domain import events
from project.domain.models.enums.calendar_entry_request_rejection_reason import (
    CalendarEntryRequestRejectionReason,
)
from project.domain.models.enums.calendar_entry_request_review_status import (
    CalendarEntryRequestReviewStatus,
)
from project.domain.types import ObjectId


class CalendarEntryRequestReviewedPayload(WebhookPayloadBase):
    id: ObjectId
    calendar_id: ObjectId
    calendar_name: str
    organization_id: ObjectId
    event_id: ObjectId
    event_organization_id: ObjectId
    review_status: CalendarEntryRequestReviewStatus
    rejection_reason: Optional[CalendarEntryRequestRejectionReason] = None

    @classmethod
    def from_event(
        cls,
        e: events.CalendarEntryRequestReviewed,
        ctx: AbstractWebhookMapperContext,
    ):
        return cls(
            actor=PayloadActor.from_event(e.actor, ctx),
            id=e.id,
            calendar_id=e.calendar_id,
            calendar_name=e.calendar_name,
            organization_id=e.calendar_admin_unit_id,
            event_id=e.event_id,
            event_organization_id=e.admin_unit_id,
            review_status=e.review_status,
            rejection_reason=e.rejection_reason,
        )
