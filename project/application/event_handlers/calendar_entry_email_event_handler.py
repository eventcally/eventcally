from project.application.read_repositories.abstract_event_read_repository import (
    AbstractEventReadRepository,
)
from project.application.services.organization_application_service import (
    OrganizationApplicationService,
)
from project.domain import events
from project.domain.abstract_unit_of_work import AbstractUnitOfWork

from .abstract_event_handler import AbstractEventHandler

_TEMPLATES: dict[type, str] = {
    events.EventAddedToCalendar: "event_added_to_calendar_notice",
    events.EventRemovedFromCalendar: "event_removed_from_calendar_notice",
}


class CalendarEntryEmailEventHandler(AbstractEventHandler):
    def __init__(
        self,
        organization_service: OrganizationApplicationService,
        event_read_repo: AbstractEventReadRepository,
    ):
        super().__init__()
        self.organization_service = organization_service
        self.event_read_repo = event_read_repo

    def handle(
        self,
        event: events.EventAddedToCalendar | events.EventRemovedFromCalendar,
        uow: AbstractUnitOfWork,
    ):
        if event.calendar_admin_unit_id == event.admin_unit_id:
            return

        # The review mail of the calendar request covers this.
        if getattr(event, "via_request", False):
            return

        event_read_model = self.event_read_repo.get(event.event_id)
        if not event_read_model:
            return

        calendar_organization = uow.organizations.get(event.calendar_admin_unit_id)

        self.organization_service.send_template_mails_to_members_async(
            uow,
            event.admin_unit_id,
            "events:write",
            _TEMPLATES[type(event)],
            event=event_read_model,
            calendar_entry=event,
            calendar_organization_name=(
                calendar_organization.name if calendar_organization else None
            ),
        )
