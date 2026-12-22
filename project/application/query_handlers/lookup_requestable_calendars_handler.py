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


class LookupRequestableCalendarsHandler(AbstractQueryHandler):
    def __init__(
        self,
        repo: AbstractCalendarEntryRequestReadRepository,
        authz: ActorAuthorizationService,
    ):
        self.repo = repo
        self.authz = authz

    def handle(self, query: queries.LookupRequestableCalendarsQuery):
        admin_unit_id = query.admin_unit_id

        if query.event_id is not None:
            admin_unit_id = self.repo.event_admin_unit_id(query.event_id)

        if admin_unit_id is None:
            return []

        self.authz.ensure_permission_for_admin_unit(
            query.actor, admin_unit_id, _PERMISSION
        )
        return self.repo.lookup_requestable(
            admin_unit_id,
            query.keyword,
            query.limit,
            event_id=query.event_id,
            calendar_id=query.calendar_id,
        )
