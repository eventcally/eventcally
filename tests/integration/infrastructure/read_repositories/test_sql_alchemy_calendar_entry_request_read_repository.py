"""SqlAlchemyCalendarEntryRequestReadRepository against the database."""

import pytest

from project.application.queries import (
    ListIncomingCalendarEntryRequestsQuery,
    ListOutgoingCalendarEntryRequestsQuery,
)
from project.domain.models.enums.calendar_entry_request_rejection_reason import (
    CalendarEntryRequestRejectionReason,
)
from project.domain.models.enums.calendar_entry_request_review_status import (
    CalendarEntryRequestReviewStatus,
)


@pytest.fixture
def read_repo(app, db):
    def call(method, *args, **kwargs):
        with app.app_context():
            repo = app.container.read_repos.calendar_entry_request_read_repo()

            with app.container.infrastructure.read_session_scope():
                return getattr(repo, method)(*args, **kwargs)

    return call


def _organization(seeder, email, name, verified=True):
    return seeder.create_admin_unit(seeder.create_user(email), name, verified=verified)


def test_lists_and_get(app, db, read_repo, seeder):
    _, admin_unit_id = seeder.setup_base(log_in=False)
    other_id = _organization(seeder, "other@test.de", "Other Crew")
    calendar_id = seeder.create_calendar(admin_unit_id, "Own")
    first_id = seeder.create_calendar_entry_request(
        calendar_id,
        seeder.create_event(other_id, name="First"),
        review_status=3,
        rejection_reason=1,
    )
    second_id = seeder.create_calendar_entry_request(
        calendar_id, seeder.create_event(other_id, name="Second")
    )

    incoming = read_repo(
        "list_incoming",
        ListIncomingCalendarEntryRequestsQuery(admin_unit_id=admin_unit_id),
    )
    assert incoming.total == 2
    assert sorted(item.id for item in incoming.items) == [first_id, second_id]

    outgoing = read_repo(
        "list_outgoing",
        ListOutgoingCalendarEntryRequestsQuery(
            admin_unit_id=other_id,
            review_status=CalendarEntryRequestReviewStatus.rejected,
        ),
    )
    assert [item.id for item in outgoing.items] == [first_id]
    assert outgoing.items[0].event.name == "First"
    assert outgoing.items[0].calendar.organization.name == "Meine Crew"

    request = read_repo("get", first_id)
    assert request.rejection_reason == CalendarEntryRequestRejectionReason.duplicate
    assert request.audit
    assert read_repo("get", second_id).rejection_reason is None
    assert read_repo("get", 4711) is None
    assert read_repo("organization_exists", admin_unit_id) is True
    assert read_repo("organization_exists", 4711) is False
    assert read_repo("event_admin_unit_id", 4711) is None


def test_requestable_calendars(app, db, read_repo, seeder):
    _, admin_unit_id = seeder.setup_base(log_in=False)
    other_id = _organization(seeder, "other@test.de", "Other Crew")
    unverified_id = _organization(seeder, "new@test.de", "New Crew", verified=False)

    def calendar(owner_id, name, **kwargs):
        kwargs.setdefault("incoming_reference_requests_allowed", True)
        return seeder.create_calendar(owner_id, name, **kwargs)

    assert read_repo("any_accepts_requests", admin_unit_id) is False

    calendar(admin_unit_id, "Own")
    calendar(unverified_id, "Unverified")
    calendar(other_id, "Private", private=True)
    calendar(other_id, "Closed", incoming_reference_requests_allowed=False)
    alpha_id = calendar(other_id, "alpha")
    beta_id = calendar(other_id, "Beta")
    event_id = seeder.create_event(admin_unit_id)

    def lookup(**kwargs):
        values = dict(admin_unit_id=admin_unit_id, keyword="", limit=10)
        values.update(kwargs)
        return [c.id for c in read_repo("lookup_requestable", **values)]

    assert read_repo("any_accepts_requests", admin_unit_id) is True
    assert lookup() == [alpha_id, beta_id]
    assert lookup(keyword="bet") == [beta_id]
    assert lookup(keyword="Other Crew") == [alpha_id, beta_id]
    assert lookup(calendar_id=beta_id) == [beta_id]
    assert lookup(limit=1) == [alpha_id]

    seeder.create_calendar_entry(alpha_id, event_id)
    seeder.create_calendar_entry_request(beta_id, event_id)
    assert lookup(event_id=event_id) == []

    suggestions = read_repo("list_requested_calendars", admin_unit_id, 5)
    assert [c.id for c in suggestions] == [beta_id]
