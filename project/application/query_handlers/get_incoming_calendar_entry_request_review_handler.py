from project.application import queries
from project.application.query_handlers.abstract_query_handler import (
    AbstractQueryHandler,
)
from project.application.read_models.calendar_entry_request_read_models import (
    CalendarEntryRequestReviewReadModel,
)
from project.application.read_repositories.abstract_calendar_entry_request_read_repository import (
    AbstractCalendarEntryRequestReadRepository,
)
from project.application.read_repositories.abstract_event_detail_read_repository import (
    AbstractEventDetailReadRepository,
)
from project.application.services.actor_authorization_service import (
    ActorAuthorizationService,
)
from project.application.services.event_visibility_service import EventVisibilityService

_PERMISSION = "incoming_calendar_entry_requests:read"


class GetIncomingCalendarEntryRequestReviewHandler(AbstractQueryHandler):
    def __init__(
        self,
        repo: AbstractCalendarEntryRequestReadRepository,
        event_repo: AbstractEventDetailReadRepository,
        authz: ActorAuthorizationService,
        visibility: EventVisibilityService,
    ):
        self.repo = repo
        self.event_repo = event_repo
        self.authz = authz
        self.visibility = visibility

    def handle(self, query: queries.GetIncomingCalendarEntryRequestReviewQuery):
        request = self.repo.get(query.id)

        if request is None:
            return None

        self.authz.ensure_permission_for_admin_unit(
            query.actor, request.calendar.organization.id, _PERMISSION
        )
        event = self.event_repo.get_detail(request.event_id, None)

        if event is None:  # pragma: no cover
            return None

        event = self.visibility.redact_detail(query.actor, event)
        return CalendarEntryRequestReviewReadModel(
            **{**dict(request), "event": event},
            upcoming_dates=self.event_repo.list_upcoming_dates(request.event_id),
        )
