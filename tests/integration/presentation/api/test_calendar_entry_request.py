import pytest

from tests.integration.seeder import Seeder
from tests.integration.utils import UtilActions


def _foreign(seeder):
    other_id = seeder.create_admin_unit(
        seeder.create_user("other@test.de"), "Other Crew", verified=True
    )
    calendar_id = seeder.create_calendar(
        other_id, "Other Calendar", incoming_reference_requests_allowed=True
    )
    return other_id, calendar_id


def _request(app, db, request_id):
    with app.app_context():
        from project.infrastructure.models import CalendarEntryRequest

        request = db.session.get(CalendarEntryRequest, request_id)
        return request and (
            request.review_status.name,
            request.rejection_reason and request.rejection_reason.name,
        )


def _outgoing(seeder, admin_unit_id):
    _, calendar_id = _foreign(seeder)
    event_id = seeder.create_event(admin_unit_id)
    return seeder.create_calendar_entry_request(calendar_id, event_id)


def _incoming(seeder, admin_unit_id):
    other_id, _ = _foreign(seeder)
    calendar_id = seeder.create_calendar(admin_unit_id, "Own")
    event_id = seeder.create_event(other_id)
    return seeder.create_calendar_entry_request(calendar_id, event_id)


def test_outgoing_list_and_read(client, seeder: Seeder, utils: UtilActions):
    _, admin_unit_id = seeder.setup_api_access()
    request_id = _outgoing(seeder, admin_unit_id)

    url = utils.get_url(
        "api_v1_organization_outgoing_calendar_entry_requests", id=admin_unit_id
    )
    response = utils.get_json_ok(url)
    assert [item["id"] for item in response.json["items"]] == [request_id]

    url = utils.get_url(
        "api_v1_organization_outgoing_calendar_entry_request",
        id=admin_unit_id,
        calendar_entry_request_id=request_id,
    )
    response = utils.get_json_ok(url)
    assert response.json["calendar"]["name"] == "Other Calendar"
    assert response.json["calendar"]["organization"]["name"] == "Other Crew"
    assert response.json["review_status"] == "inbox"


def test_post_and_delete(client, app, db, seeder: Seeder, utils: UtilActions):
    _, admin_unit_id = seeder.setup_api_access()
    _, calendar_id = _foreign(seeder)
    event_id = seeder.create_event(admin_unit_id)
    url = utils.get_url(
        "api_v1_organization_outgoing_calendar_entry_requests", id=admin_unit_id
    )
    data = {"event": {"id": event_id}, "calendar": {"id": calendar_id}}

    response = utils.post_json(url, data)

    utils.assert_response_created(response)
    request_id = response.json["id"]
    assert _request(app, db, request_id) == ("inbox", None)

    url = utils.get_url(
        "api_v1_organization_outgoing_calendar_entry_request",
        id=admin_unit_id,
        calendar_entry_request_id=request_id,
    )
    utils.assert_response_no_content(utils.delete(url))
    assert _request(app, db, request_id) is None


@pytest.mark.parametrize(
    "data_of, status",
    [
        (lambda e, c: {"event": {"id": 4711}, "calendar": {"id": c}}, 422),
        (lambda e, c: {"event": {"id": e}, "calendar": {"id": 4711}}, 400),
        (lambda e, c: {"event": {"id": e}}, 422),
    ],
)
def test_post_invalid(client, seeder: Seeder, utils: UtilActions, data_of, status):
    _, admin_unit_id = seeder.setup_api_access()
    _, calendar_id = _foreign(seeder)
    event_id = seeder.create_event(admin_unit_id)
    url = utils.get_url(
        "api_v1_organization_outgoing_calendar_entry_requests", id=admin_unit_id
    )

    response = utils.post_json(url, data_of(event_id, calendar_id))

    assert response.status_code == status


def test_post_foreign_and_draft_event(client, seeder: Seeder, utils: UtilActions):
    _, admin_unit_id = seeder.setup_api_access()
    other_id, calendar_id = _foreign(seeder)
    foreign_event_id = seeder.create_event(other_id)
    foreign_draft_id = seeder.create_event(other_id, draft=True)
    draft_id = seeder.create_event(admin_unit_id, draft=True)
    url = utils.get_url(
        "api_v1_organization_outgoing_calendar_entry_requests", id=admin_unit_id
    )

    for event_id, status in (
        (foreign_event_id, 404),
        (foreign_draft_id, 404),
        (draft_id, 401),
    ):
        data = {"event": {"id": event_id}, "calendar": {"id": calendar_id}}
        assert utils.post_json(url, data).status_code == status


def test_incoming_list_read_and_verify(
    client, app, db, seeder: Seeder, utils: UtilActions
):
    _, admin_unit_id = seeder.setup_api_access()
    request_id = _incoming(seeder, admin_unit_id)

    url = utils.get_url(
        "api_v1_organization_incoming_calendar_entry_requests", id=admin_unit_id
    )
    response = utils.get_json_ok(url)
    assert [item["id"] for item in response.json["items"]] == [request_id]

    values = dict(id=admin_unit_id, calendar_entry_request_id=request_id)
    url = utils.get_url("api_v1_organization_incoming_calendar_entry_request", **values)
    utils.get_json_ok(url)

    url = utils.get_url(
        "api_v1_organization_incoming_calendar_entry_request_verify", **values
    )
    utils.assert_response_no_content(utils.post_json(url, {}))
    assert _request(app, db, request_id) == ("verified", None)


@pytest.mark.parametrize(
    "data, reason", [({}, None), ({"rejection_reason": "duplicate"}, "duplicate")]
)
def test_reject(client, app, db, seeder: Seeder, utils: UtilActions, data, reason):
    _, admin_unit_id = seeder.setup_api_access()
    request_id = _incoming(seeder, admin_unit_id)
    url = utils.get_url(
        "api_v1_organization_incoming_calendar_entry_request_reject",
        id=admin_unit_id,
        calendar_entry_request_id=request_id,
    )

    utils.assert_response_no_content(utils.post_json(url, data))

    assert _request(app, db, request_id) == ("rejected", reason)


def test_wrong_side_is_404(client, seeder: Seeder, utils: UtilActions):
    _, admin_unit_id = seeder.setup_api_access()
    request_id = _outgoing(seeder, admin_unit_id)
    url = utils.get_url(
        "api_v1_organization_incoming_calendar_entry_request",
        id=admin_unit_id,
        calendar_entry_request_id=request_id,
    )

    utils.assert_response_notFound(utils.get_json(url))


def test_post_unreadable_event_is_404(client, seeder: Seeder, utils: UtilActions):
    _, admin_unit_id = seeder.setup_api_access(admin=False)
    other_id, calendar_id = _foreign(seeder)
    draft_id = seeder.create_event(other_id, draft=True)
    url = utils.get_url(
        "api_v1_organization_outgoing_calendar_entry_requests", id=admin_unit_id
    )

    data = {"event": {"id": draft_id}, "calendar": {"id": calendar_id}}

    assert utils.post_json(url, data).status_code == 404
