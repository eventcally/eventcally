from project.application import queries
from project.application.query_handlers.abstract_query_handler import (
    AbstractQueryHandler,
)
from project.application.read_repositories.abstract_calendar_entry_request_read_repository import (
    AbstractCalendarEntryRequestReadRepository,
)
from project.application.services.actor_authorization_service import (
    ActorAuthorizationService,
)

_PERMISSION = "incoming_calendar_entry_requests:read"


class GetIncomingCalendarEntryRequestHandler(AbstractQueryHandler):
    def __init__(
        self,
        repo: AbstractCalendarEntryRequestReadRepository,
        authz: ActorAuthorizationService,
    ):
        self.repo = repo
        self.authz = authz

    def handle(self, query: queries.GetIncomingCalendarEntryRequestQuery):
        result = self.repo.get(query.id)

        if result is None:
            return None

        self.authz.ensure_permission_for_admin_unit(
            query.actor, result.calendar.organization.id, _PERMISSION
        )
        return result
