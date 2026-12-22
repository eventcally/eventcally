from project.application import commands
from project.domain.abstract_unit_of_work import AbstractUnitOfWork
from project.domain.errors import ConstraintError, DuplicateError, NotFoundError
from project.domain.models.aggregates.calendar_entry_request_aggregate import (
    CalendarEntryRequestAggregate,
)
from project.domain.models.enums.event_public_status import EventPublicStatus
from project.domain.translation import dummy_gettext

from .abstract_command_handler import AbstractCommandHandler
from .authorization_utils import ensure_actor_has_permission_for_admin_unit
from .calendar_utils import ensure_calendar_exists
from .event_utils import ensure_event_exists


class RequestCalendarEntryHandler(AbstractCommandHandler):
    def handle(
        self, cmd: commands.RequestCalendarEntryCommand, uow: AbstractUnitOfWork
    ) -> commands.RequestCalendarEntryCommandResult:
        event = ensure_event_exists(cmd.event_id, uow)

        ensure_actor_has_permission_for_admin_unit(
            cmd.actor,
            event.admin_unit_id,
            "outgoing_calendar_entry_requests:write",
            uow,
        )

        if event.public_status != EventPublicStatus.published:
            raise ConstraintError(
                dummy_gettext("Only published events can be requested")
            )

        calendar = ensure_calendar_exists(cmd.calendar_id, uow)
        own = calendar.admin_unit_id == event.admin_unit_id

        # A private calendar of another organization is never revealed.
        if calendar.private and not own:
            raise NotFoundError(dummy_gettext("Calendar not found"))

        if own or not calendar.incoming_reference_requests_allowed:
            raise ConstraintError(
                dummy_gettext("This calendar does not accept requests")
            )

        if uow.calendar_entries.get_by_calendar_and_event(calendar.id, event.id):
            raise DuplicateError(dummy_gettext("The event is already in this calendar"))

        if uow.calendar_entry_requests.get_by_calendar_and_event(calendar.id, event.id):
            raise DuplicateError(
                dummy_gettext("The event has already been requested for this calendar")
            )

        request = CalendarEntryRequestAggregate.create(
            actor=cmd.actor,
            calendar=calendar,
            event_admin_unit_id=event.admin_unit_id,
            event_id=event.id,
        )
        uow.calendar_entry_requests.add(request)

        return commands.RequestCalendarEntryCommandResult(id=request.id)
