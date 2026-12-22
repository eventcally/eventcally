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

_PERMISSION = "outgoing_calendar_entry_requests:write"


class ListCalendarEntryRequestSuggestionsHandler(AbstractQueryHandler):
    def __init__(
        self,
        repo: AbstractCalendarEntryRequestReadRepository,
        authz: ActorAuthorizationService,
    ):
        self.repo = repo
        self.authz = authz

    def handle(self, query: queries.ListCalendarEntryRequestSuggestionsQuery):
        if not self.authz.has_permission_for_admin_unit(
            query.actor, query.admin_unit_id, _PERMISSION
        ):
            return []

        return self.repo.list_requested_calendars(
            query.admin_unit_id, query.max_choices
        )
