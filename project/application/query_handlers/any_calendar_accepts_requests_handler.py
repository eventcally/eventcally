from project.application import queries
from project.application.query_handlers.abstract_query_handler import (
    AbstractQueryHandler,
)
from project.application.read_repositories.abstract_calendar_entry_request_read_repository import (
    AbstractCalendarEntryRequestReadRepository,
)


class AnyCalendarAcceptsRequestsHandler(AbstractQueryHandler):
    def __init__(self, repo: AbstractCalendarEntryRequestReadRepository):
        self.repo = repo

    def handle(self, query: queries.AnyCalendarAcceptsRequestsQuery):
        return self.repo.any_accepts_requests(query.exclude_admin_unit_id)
