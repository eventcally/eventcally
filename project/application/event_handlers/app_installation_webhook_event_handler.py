from project.application.webhooks.abstract_webhook_mapper_context import (
    AbstractWebhookMapperContext,
)
from project.application.webhooks.app_installation_webhooks import (
    get_app_installation_webhook_info_by_event_type,
)
from project.domain import events
from project.domain.abstract_unit_of_work import AbstractUnitOfWork
from project.domain.models.aggregates.webhook_delivery_aggregate import (
    WebhookDeliveryAggregate,
)
from project.domain.models.aggregates.webhook_event_aggregate import (
    WebhookEventAggregate,
)
from project.domain.models.entities.actor import Actor

from .abstract_event_handler import AbstractEventHandler

_EVENT_WEBHOOKS: dict[type, list[tuple[str, str]]] = {
    events.EventCreated: [("event.created", "admin_unit_id")],
    events.EventUpdated: [("event.updated", "admin_unit_id")],
    events.EventDeleted: [("event.deleted", "admin_unit_id")],
    events.EventOrganizerCreated: [("event_organizer.created", "admin_unit_id")],
    events.EventOrganizerUpdated: [("event_organizer.updated", "admin_unit_id")],
    events.EventOrganizerDeleted: [("event_organizer.deleted", "admin_unit_id")],
    events.EventPlaceCreated: [("event_place.created", "admin_unit_id")],
    events.EventPlaceUpdated: [("event_place.updated", "admin_unit_id")],
    events.EventPlaceDeleted: [("event_place.deleted", "admin_unit_id")],
    events.CalendarCreated: [("calendar.created", "admin_unit_id")],
    events.CalendarUpdated: [("calendar.updated", "admin_unit_id")],
    events.CalendarDeleted: [("calendar.deleted", "admin_unit_id")],
    events.EventAddedToCalendar: [
        ("event.added_to_calendar", "admin_unit_id"),
        ("calendar_entry.created", "calendar_admin_unit_id"),
    ],
    events.EventRemovedFromCalendar: [
        ("event.removed_from_calendar", "admin_unit_id"),
        ("calendar_entry.deleted", "calendar_admin_unit_id"),
    ],
    events.CalendarEntryRequestCreated: [
        ("calendar_entry_request.created", "calendar_admin_unit_id")
    ],
    events.CalendarEntryRequestReviewed: [
        ("calendar_entry_request.reviewed", "admin_unit_id")
    ],
    events.CalendarEntryRequestDeleted: [
        ("calendar_entry_request.deleted", "calendar_admin_unit_id")
    ],
}


class AppInstallationWebhookEventHandler(AbstractEventHandler):
    def __init__(self, mapper_context: AbstractWebhookMapperContext):
        super().__init__()
        self.mapper_context = mapper_context

    def handle(self, event: events.Event, uow: AbstractUnitOfWork):
        for event_type, organization_attr in _EVENT_WEBHOOKS.get(type(event), []):
            self._send(event, event_type, getattr(event, organization_attr), uow)

    def _send(
        self,
        event: events.Event,
        event_type: str,
        admin_unit_id: int,
        uow: AbstractUnitOfWork,
    ):
        webhook_info = get_app_installation_webhook_info_by_event_type(event_type)
        installations = uow.organization_app_installations.get_all_with_webhook(
            admin_unit_id, webhook_info.permissions, webhook_info.event_type
        )

        if not installations:
            return

        payload_data = webhook_info.payload_cls.from_event(event, self.mapper_context)
        actor = Actor()

        webhook_event = WebhookEventAggregate.create(
            actor,
            event_type=webhook_info.event_type,
            timestamp=event.timestamp,
            payload=payload_data.model_dump(mode="json"),
        )
        uow.webhook_events.add(webhook_event)

        for installation in installations:
            webhook_delivery = WebhookDeliveryAggregate.create(
                actor,
                webhook_event_id=webhook_event.id,
                app_id=installation.app_id,
                app_installation_id=installation.id,
            )
            uow.webhook_deliveries.add(webhook_delivery)
