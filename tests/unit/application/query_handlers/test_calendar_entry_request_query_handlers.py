"""Calendar entry request query handlers — fake repository, no database."""

from unittest.mock import MagicMock

import pytest

from project.application import queries
from project.application.query_handlers import (
    AnyCalendarAcceptsRequestsHandler,
    GetIncomingCalendarEntryRequestHandler,
    GetIncomingCalendarEntryRequestReviewHandler,
    GetOutgoingCalendarEntryRequestHandler,
    ListCalendarEntryRequestSuggestionsHandler,
    ListIncomingCalendarEntryRequestsHandler,
    ListOutgoingCalendarEntryRequestsHandler,
    LookupRequestableCalendarsHandler,
)
from project.application.read_models.calendar_entry_request_read_models import (
    CalendarEntryRequestReadModel,
)
from project.application.read_models.calendar_read_models import CalendarRefReadModel
from project.application.read_models.event_ref_read_model import EventRefReadModel
from project.application.read_models.organization_ref_read_model import (
    OrganizationRefReadModel,
)
from project.domain.errors import UnauthorizedError
from project.domain.models.enums.calendar_entry_request_review_status import (
    CalendarEntryRequestReviewStatus,
)
from tests.unit.application.query_handlers.authz_helpers import ACTOR, authz

MINE = 7
OTHER = 9


def _request(event_org=MINE, calendar_org=OTHER):
    return CalendarEntryRequestReadModel(
        id=1,
        calendar_id=2,
        event_id=3,
        review_status=CalendarEntryRequestReviewStatus.inbox,
        event=EventRefReadModel(
            id=3,
            name="Event",
            admin_unit=OrganizationRefReadModel(id=event_org, name="E"),
        ),
        calendar=CalendarRefReadModel(
            id=2,
            name="Cal",
            organization=OrganizationRefReadModel(id=calendar_org, name="C"),
        ),
    )


def _repo(request=None):
    repo = MagicMock()
    repo.get.return_value = request
    repo.organization_exists.side_effect = lambda i: i == MINE
    repo.event_admin_unit_id.side_effect = lambda i: MINE if i == 3 else None
    return repo


@pytest.mark.parametrize(
    "handler_cls, query_cls, permission, repo_method",
    [
        (
            ListIncomingCalendarEntryRequestsHandler,
            queries.ListIncomingCalendarEntryRequestsQuery,
            "incoming_calendar_entry_requests:read",
            "list_incoming",
        ),
        (
            ListOutgoingCalendarEntryRequestsHandler,
            queries.ListOutgoingCalendarEntryRequestsQuery,
            "outgoing_calendar_entry_requests:read",
            "list_outgoing",
        ),
    ],
)
def test_lists(handler_cls, query_cls, permission, repo_method):
    repo = _repo()
    handler = handler_cls(repo, authz(permission))

    result = handler.handle(query_cls(actor=ACTOR, admin_unit_id=MINE))

    assert result is getattr(repo, repo_method).return_value
    assert handler.handle(query_cls(actor=ACTOR, admin_unit_id=OTHER)) is None
    with pytest.raises(UnauthorizedError):
        handler_cls(repo, authz()).handle(query_cls(actor=ACTOR, admin_unit_id=MINE))


@pytest.mark.parametrize(
    "handler_cls, query_cls, permission, request_model",
    [
        (
            GetIncomingCalendarEntryRequestHandler,
            queries.GetIncomingCalendarEntryRequestQuery,
            "incoming_calendar_entry_requests:read",
            _request(event_org=OTHER, calendar_org=MINE),
        ),
        (
            GetOutgoingCalendarEntryRequestHandler,
            queries.GetOutgoingCalendarEntryRequestQuery,
            "outgoing_calendar_entry_requests:read",
            _request(),
        ),
    ],
)
def test_get(handler_cls, query_cls, permission, request_model):
    query = query_cls(actor=ACTOR, id=1)

    handler = handler_cls(_repo(request_model), authz(permission))
    assert handler.handle(query) == request_model
    assert handler_cls(_repo(), authz(permission)).handle(query) is None
    with pytest.raises(UnauthorizedError):
        handler_cls(_repo(request_model), authz()).handle(query)


def test_review_of_unknown_request_is_none():
    handler = GetIncomingCalendarEntryRequestReviewHandler(
        _repo(), MagicMock(), authz(), MagicMock()
    )

    query = queries.GetIncomingCalendarEntryRequestReviewQuery(actor=ACTOR, id=1)
    assert handler.handle(query) is None


def test_review_authorizes_on_the_calendar_organization_and_adds_the_event(mocker):
    request = _request(event_org=OTHER, calendar_org=MINE)
    event_repo, visibility = MagicMock(), MagicMock()
    model = mocker.patch(
        "project.application.query_handlers."
        "get_incoming_calendar_entry_request_review_handler."
        "CalendarEntryRequestReviewReadModel"
    )
    query = queries.GetIncomingCalendarEntryRequestReviewQuery(actor=ACTOR, id=1)
    handler = GetIncomingCalendarEntryRequestReviewHandler(
        _repo(request),
        event_repo,
        authz("incoming_calendar_entry_requests:read"),
        visibility,
    )

    assert handler.handle(query) is model.return_value
    visibility.redact_detail.assert_called_once_with(
        ACTOR, event_repo.get_detail.return_value
    )
    assert model.call_args.kwargs["event"] is visibility.redact_detail.return_value
    assert (
        model.call_args.kwargs["upcoming_dates"]
        is event_repo.list_upcoming_dates.return_value
    )

    with pytest.raises(UnauthorizedError):
        GetIncomingCalendarEntryRequestReviewHandler(
            _repo(request), event_repo, authz(), visibility
        ).handle(query)


class TestLookupRequestableCalendars:
    PERMISSION = "outgoing_calendar_entry_requests:write"

    def test_by_event_uses_the_event_organization(self):
        repo = _repo()
        handler = LookupRequestableCalendarsHandler(repo, authz(self.PERMISSION))

        handler.handle(
            queries.LookupRequestableCalendarsQuery(
                actor=ACTOR, event_id=3, keyword="k"
            )
        )

        repo.lookup_requestable.assert_called_once_with(
            MINE, "k", 10, event_id=3, calendar_id=None
        )

    def test_unknown_event_and_no_organization(self):
        handler = LookupRequestableCalendarsHandler(_repo(), authz(self.PERMISSION))

        for query in (
            queries.LookupRequestableCalendarsQuery(actor=ACTOR, event_id=99),
            queries.LookupRequestableCalendarsQuery(actor=ACTOR),
        ):
            assert handler.handle(query) == []

    def test_without_permission(self):
        handler = LookupRequestableCalendarsHandler(_repo(), authz())

        with pytest.raises(UnauthorizedError):
            handler.handle(
                queries.LookupRequestableCalendarsQuery(actor=ACTOR, admin_unit_id=MINE)
            )


def test_suggestions_need_permission():
    repo = _repo()
    query = queries.ListCalendarEntryRequestSuggestionsQuery(
        actor=ACTOR, admin_unit_id=MINE
    )

    assert ListCalendarEntryRequestSuggestionsHandler(repo, authz()).handle(query) == []

    allowed = authz("outgoing_calendar_entry_requests:write")
    result = ListCalendarEntryRequestSuggestionsHandler(repo, allowed).handle(query)
    assert result is repo.list_requested_calendars.return_value
    repo.list_requested_calendars.assert_called_once_with(MINE, 5)


def test_any_calendar_accepts_requests():
    repo = _repo()

    result = AnyCalendarAcceptsRequestsHandler(repo).handle(
        queries.AnyCalendarAcceptsRequestsQuery(exclude_admin_unit_id=MINE)
    )

    assert result is repo.any_accepts_requests.return_value
