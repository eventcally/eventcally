from project.application import commands
from project.domain.abstract_unit_of_work import AbstractUnitOfWork

from .abstract_command_handler import AbstractCommandHandler
from .authorization_utils import ensure_actor_has_permission_for_admin_unit
from .calendar_entry_request_utils import ensure_calendar_entry_request_exists
from .calendar_utils import ensure_calendar_exists
from .event_utils import ensure_event_exists


class WithdrawCalendarEntryRequestHandler(AbstractCommandHandler):
    def handle(
        self,
        cmd: commands.WithdrawCalendarEntryRequestCommand,
        uow: AbstractUnitOfWork,
    ):
        request = ensure_calendar_entry_request_exists(cmd.id, uow)
        event = ensure_event_exists(request.event_id, uow)

        ensure_actor_has_permission_for_admin_unit(
            cmd.actor,
            event.admin_unit_id,
            "outgoing_calendar_entry_requests:write",
            uow,
        )

        # In any status; an entry of an approved request stays.
        calendar = ensure_calendar_exists(request.calendar_id, uow)
        request.delete(cmd.actor, calendar, event.admin_unit_id)
        uow.calendar_entry_requests.remove(request)
