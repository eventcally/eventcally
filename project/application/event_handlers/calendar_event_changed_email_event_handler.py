from project.application.read_repositories.abstract_event_read_repository import (
    AbstractEventReadRepository,
)
from project.application.services.event_change_summary_service import (
    EventChangeSummaryService,
)
from project.application.services.organization_application_service import (
    OrganizationApplicationService,
)
from project.domain import events
from project.domain.abstract_unit_of_work import AbstractUnitOfWork
from project.domain.models.enums.event_public_status import EventPublicStatus

from .abstract_event_handler import AbstractEventHandler


class CalendarEventChangedEmailEventHandler(AbstractEventHandler):
    """Tells organizations that an event of another organization in one of their
    calendars changed: one mail per organization."""

    def __init__(
        self,
        organization_service: OrganizationApplicationService,
        event_read_repo: AbstractEventReadRepository,
        change_summary_service: EventChangeSummaryService,
    ):
        super().__init__()
        self.organization_service = organization_service
        self.event_read_repo = event_read_repo
        self.change_summary_service = change_summary_service

    def handle(self, event: events.EventUpdated, uow: AbstractUnitOfWork):
        event_instance = uow.events.get(event.id)

        if not event_instance:  # pragma: no cover
            return

        if not self.change_summary_service.has_significant_changes(event):
            return

        # Other organizations may not read drafts.
        if event_instance.public_status not in (
            EventPublicStatus.published,
            EventPublicStatus.planned,
        ):
            return

        calendars_by_organization = self._foreign_calendars(event_instance, uow)

        if not calendars_by_organization:
            return

        event_read_model = self.event_read_repo.get(event_instance.id)
        changes = self.change_summary_service.build(event)

        for admin_unit_id, calendars in calendars_by_organization.items():
            self.organization_service.send_template_mails_to_members_async(
                uow,
                admin_unit_id,
                "calendars:write",
                "calendar_event_changed_notice",
                event=event_read_model,
                calendars=calendars,
                changes=changes,
            )

    def _foreign_calendars(self, event_instance, uow: AbstractUnitOfWork) -> dict:
        # Referencing organizations get `referenced_event_changed_notice` already.
        referencing = {
            reference.admin_unit_id
            for reference in uow.event_references.get_by_event_id(event_instance.id)
        }
        result: dict = {}

        for entry in uow.calendar_entries.get_by_event_id(event_instance.id):
            calendar = uow.calendars.get(entry.calendar_id)
            admin_unit_id = calendar.admin_unit_id

            if (
                admin_unit_id != event_instance.admin_unit_id
                and admin_unit_id not in referencing
            ):
                result.setdefault(admin_unit_id, []).append(calendar)

        return result
