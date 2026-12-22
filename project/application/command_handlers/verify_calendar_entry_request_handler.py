from project.application import commands
from project.domain.abstract_unit_of_work import AbstractUnitOfWork
from project.domain.models.aggregates.calendar_entry_aggregate import (
    CalendarEntryAggregate,
)

from .abstract_command_handler import AbstractCommandHandler
from .authorization_utils import ensure_actor_has_permission_for_admin_unit
from .calendar_entry_request_utils import ensure_calendar_entry_request_exists
from .calendar_utils import ensure_calendar_exists, ensure_event_may_be_added
from .event_utils import ensure_event_exists


class VerifyCalendarEntryRequestHandler(AbstractCommandHandler):
    def handle(
        self,
        cmd: commands.VerifyCalendarEntryRequestCommand,
        uow: AbstractUnitOfWork,
    ):
        request = ensure_calendar_entry_request_exists(cmd.id, uow)
        calendar = ensure_calendar_exists(request.calendar_id, uow)

        ensure_actor_has_permission_for_admin_unit(
            cmd.actor,
            calendar.admin_unit_id,
            "incoming_calendar_entry_requests:write",
            uow,
        )

        event = ensure_event_exists(request.event_id, uow)
        ensure_event_may_be_added(event, calendar.admin_unit_id)

        request.verify(cmd.actor, calendar, event.admin_unit_id)
        uow.calendar_entry_requests.update(request)

        if not uow.calendar_entries.get_by_calendar_and_event(calendar.id, event.id):
            uow.calendar_entries.add(
                CalendarEntryAggregate.create(
                    actor=cmd.actor,
                    calendar=calendar,
                    event_admin_unit_id=event.admin_unit_id,
                    event_id=event.id,
                    via_request=True,
                )
            )
