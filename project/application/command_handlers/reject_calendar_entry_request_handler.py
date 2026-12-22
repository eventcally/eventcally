from project.application import commands
from project.domain.abstract_unit_of_work import AbstractUnitOfWork

from .abstract_command_handler import AbstractCommandHandler
from .authorization_utils import ensure_actor_has_permission_for_admin_unit
from .calendar_entry_request_utils import ensure_calendar_entry_request_exists
from .calendar_utils import ensure_calendar_exists
from .event_utils import ensure_event_exists


class RejectCalendarEntryRequestHandler(AbstractCommandHandler):
    def handle(
        self,
        cmd: commands.RejectCalendarEntryRequestCommand,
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
        request.reject(cmd.actor, calendar, event.admin_unit_id, cmd.rejection_reason)
        uow.calendar_entry_requests.update(request)
