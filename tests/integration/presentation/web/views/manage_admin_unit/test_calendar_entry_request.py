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


@pytest.mark.parametrize(
    "endpoint",
    ["incoming_calendar_entry_requests", "outgoing_calendar_entry_requests"],
)
def test_lists_render_shell_and_managebar(
    client, utils: UtilActions, seeder: Seeder, endpoint
):
    _, admin_unit_id = seeder.setup_base()
    calendar_id = seeder.create_calendar(admin_unit_id)
    other_id, _ = _foreign(seeder)
    event_id = seeder.create_event(other_id)
    seeder.create_calendar_entry_request(calendar_id, event_id)

    response = utils.get_ok(
        utils.get_url(f"manage_admin_unit.{endpoint}", id=admin_unit_id)
    )

    assert b'<div id="app"' in response.data
    assert (
        f"/manage/admin_unit/{admin_unit_id}/incoming_calendar_entry_requests".encode()
        in response.data
    )


def test_review_shell(client, utils: UtilActions, seeder: Seeder):
    user_id, admin_unit_id = seeder.setup_base()
    calendar_id = seeder.create_calendar(admin_unit_id)
    other_id, _ = _foreign(seeder)
    event_id = seeder.create_event(other_id)
    second_id = seeder.create_admin_unit(user_id, "Second Crew")
    request_id = seeder.create_calendar_entry_request(calendar_id, event_id)
    endpoint = "manage_admin_unit.incoming_calendar_entry_request_review"

    response = utils.get_ok(
        utils.get_url(endpoint, id=admin_unit_id, calendar_entry_request_id=request_id)
    )
    assert b'<div id="app"' in response.data

    url = utils.get_url(endpoint, id=second_id, calendar_entry_request_id=request_id)
    assert client.get(url).status_code == 401


def test_review_shell_redirects_verified(client, utils: UtilActions, seeder: Seeder):
    _, admin_unit_id = seeder.setup_base()
    calendar_id = seeder.create_calendar(admin_unit_id)
    other_id, _ = _foreign(seeder)
    event_id = seeder.create_event(other_id)
    request_id = seeder.create_calendar_entry_request(
        calendar_id, event_id, review_status=2
    )

    url = utils.get_url(
        "manage_admin_unit.incoming_calendar_entry_request_review",
        id=admin_unit_id,
        calendar_entry_request_id=request_id,
    )
    response = utils.get(url)

    utils.assert_response_redirect(
        response,
        "manage_admin_unit.incoming_calendar_entry_requests",
        id=admin_unit_id,
    )


def test_read_shell(client, utils: UtilActions, seeder: Seeder):
    _, admin_unit_id = seeder.setup_base()
    _, other_calendar_id = _foreign(seeder)
    event_id = seeder.create_event(admin_unit_id)
    request_id = seeder.create_calendar_entry_request(other_calendar_id, event_id)

    response = utils.get_ok(
        utils.get_url(
            "manage_admin_unit.outgoing_calendar_entry_request",
            id=admin_unit_id,
            calendar_entry_request_id=request_id,
        )
    )

    assert b'<div id="app"' in response.data


def test_create_for_event_shell(client, utils: UtilActions, seeder: Seeder):
    _, admin_unit_id = seeder.setup_base()
    _foreign(seeder)
    event_id = seeder.create_event(admin_unit_id)
    draft_id = seeder.create_event(admin_unit_id, draft=True)
    endpoint = "manage_admin_unit.outgoing_calendar_entry_request_create_for_event"

    response = utils.get_ok(
        utils.get_url(endpoint, id=admin_unit_id, event_id=event_id)
    )
    assert b'<div id="app"' in response.data

    url = utils.get_url(endpoint, id=admin_unit_id, event_id=draft_id)
    assert client.get(url).status_code == 401
