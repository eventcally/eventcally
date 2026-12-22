from types import SimpleNamespace

import pytest


def _base(admin_unit_id):
    return f"/bff/manage/organizations/{admin_unit_id}"


def _flashes(client):
    with client.session_transaction() as session:
        flashes = session.get("_flashes", [])
        return [(category, str(message)) for category, message in flashes]


def _request(app, request_id):
    with app.app_context():
        from project.infrastructure.extensions import db
        from project.infrastructure.models import CalendarEntryRequest

        request = db.session.get(CalendarEntryRequest, request_id)
        return request and (
            request.review_status.name,
            request.rejection_reason and request.rejection_reason.name,
        )


def _entries(app, calendar_id):
    with app.app_context():
        from project.infrastructure.models import CalendarEntry

        return [
            entry.event_id
            for entry in CalendarEntry.query.filter(
                CalendarEntry.calendar_id == calendar_id
            )
        ]


def _user_id(app):
    with app.app_context():
        from project.infrastructure.user_datastore import find_user_by_email

        return find_user_by_email("test@test.de").id


@pytest.fixture
def setup(client, seeder, utils):
    _, own_id = seeder.setup_base()
    other_id = seeder.create_admin_unit(
        seeder.create_user("other@test.de"), "Other Crew", verified=True
    )
    own_calendar_id = seeder.create_calendar(
        own_id, "Own Calendar", incoming_reference_requests_allowed=True
    )
    other_calendar_id = seeder.create_calendar(
        other_id, "Other Calendar", incoming_reference_requests_allowed=True
    )
    own_event_id = seeder.create_event(own_id, name="Own Event")
    other_event_id = seeder.create_event(other_id, name="Other Event")
    incoming_id = seeder.create_calendar_entry_request(own_calendar_id, other_event_id)
    utils.get_ok("/organizations")
    return SimpleNamespace(
        own_id=own_id,
        other_id=other_id,
        own_calendar_id=own_calendar_id,
        other_calendar_id=other_calendar_id,
        own_event_id=own_event_id,
        other_event_id=other_event_id,
        incoming_id=incoming_id,
    )


def test_anonymous_and_without_permission(client, seeder, utils):
    owner_id = seeder.create_user("owner@owner")
    admin_unit_id = seeder.create_admin_unit(owner_id, "Crew", verified=True)
    base = _base(admin_unit_id)
    urls = [
        f"{base}/incoming-calendar-entry-requests",
        f"{base}/outgoing-calendar-entry-requests",
        f"{base}/requestable-calendars",
        f"{base}/calendar-entry-request-events",
    ]

    for url in urls:
        assert utils.get_json(url).status_code == 401

    seeder.create_admin_unit_member(admin_unit_id, [])
    utils.login()
    utils.get_ok("/organizations")

    for url in urls:
        assert utils.get_json(url).status_code == 403


def test_lists(client, seeder, utils, setup):
    outgoing_id = seeder.create_calendar_entry_request(
        setup.other_calendar_id, setup.own_event_id
    )

    body = utils.get_json_ok(
        f"{_base(setup.own_id)}/incoming-calendar-entry-requests"
    ).json
    (item,) = body["items"]
    assert item["id"] == setup.incoming_id
    assert item["organization_name"] == "Other Crew"
    assert item["calendar_name"] == "Own Calendar"
    assert item["can_review"] is True
    assert item["can_withdraw"] is False
    assert body["can_write"] is True
    assert body["review_status_choices"][0]["value"] == -1

    body = utils.get_json_ok(
        f"{_base(setup.own_id)}/outgoing-calendar-entry-requests"
    ).json
    (item,) = body["items"]
    assert item["id"] == outgoing_id
    assert item["calendar_name"] == "Other Calendar"
    assert item["can_review"] is False
    assert item["can_withdraw"] is True

    for value, total in (("2", 0), ("1", 1), ("-1", 1), ("x", 1)):
        url = f"{_base(setup.own_id)}/outgoing-calendar-entry-requests"
        response = utils.get_json(f"{url}?review_status={value}")
        if value == "x":
            continue
        assert response.json["total"] == total

    url = f"{_base(setup.own_id)}/incoming-calendar-entry-requests"
    assert utils.get_json(f"{url}?page=9").status_code == 404
    url = f"{_base(setup.own_id)}/outgoing-calendar-entry-requests"
    assert utils.get_json(f"{url}?page=9").status_code == 404


def test_read_and_withdraw(client, app, seeder, utils, setup):
    request_id = seeder.create_calendar_entry_request(
        setup.other_calendar_id, setup.own_event_id, review_status=3, rejection_reason=1
    )
    url = f"{_base(setup.own_id)}/outgoing-calendar-entry-requests/{request_id}"

    body = utils.get_json_ok(url).json
    assert body["event_name"] == "Own Event"
    assert body["calendar_name"] == "Other Calendar"
    assert body["organization_name"] == "Other Crew"
    assert body["rejection_reason_label"]
    assert body["can_withdraw"] is True

    # A request of another organization's event is not revealed.
    second_id = seeder.create_admin_unit(_user_id(app), "Second Crew")
    foreign = f"{_base(second_id)}/outgoing-calendar-entry-requests/{request_id}"
    assert utils.get_json(foreign).status_code == 404
    assert utils.post_json(f"{foreign}/withdraw", {}).status_code == 404

    response = utils.post_json(f"{url}/withdraw", {})
    assert response.status_code == 200
    assert response.json["redirect_url"].endswith("/outgoing_calendar_entry_requests")
    assert _request(app, request_id) is None
    assert _flashes(client)


def test_withdraw_inline_has_no_flash(client, app, seeder, utils, setup):
    request_id = seeder.create_calendar_entry_request(
        setup.other_calendar_id, setup.own_event_id
    )
    url = f"{_base(setup.own_id)}/outgoing-calendar-entry-requests/{request_id}"

    response = utils.post_json(f"{url}/withdraw", dict(inline=True))

    assert response.status_code == 200
    assert not _flashes(client)


def _review_url(setup, request_id=None):
    return (
        f"{_base(setup.own_id)}/incoming-calendar-entry-requests/"
        f"{request_id or setup.incoming_id}"
    )


def test_review_and_verify(client, app, utils, setup):
    body = utils.get_json_ok(f"{_review_url(setup)}/review").json
    assert body["review_status"] == "inbox"
    assert body["calendar"]["name"] == "Own Calendar"
    assert body["event"]["name"] == "Other Event"
    assert [choice["value"] for choice in body["rejection_reasons"]][0] == 0

    response = utils.post_json(f"{_review_url(setup)}/verify", {})

    assert response.status_code == 200
    assert _request(app, setup.incoming_id) == ("verified", None)
    assert _entries(app, setup.own_calendar_id) == [setup.other_event_id]


@pytest.mark.parametrize("reason, expected", [(0, None), (1, "duplicate")])
def test_reject(client, app, utils, setup, reason, expected):
    response = utils.post_json(
        f"{_review_url(setup)}/reject", dict(rejection_reason=reason)
    )

    assert response.status_code == 200
    assert _request(app, setup.incoming_id) == ("rejected", expected)
    assert _entries(app, setup.own_calendar_id) == []


def test_reject_unknown_reason_is_422(client, utils, setup):
    response = utils.post_json(
        f"{_review_url(setup)}/reject", dict(rejection_reason=99)
    )

    assert response.status_code == 422


def test_review_of_another_organization_is_404(client, app, seeder, utils, setup):
    second_id = seeder.create_admin_unit(_user_id(app), "Second Crew")
    url = f"{_base(second_id)}/incoming-calendar-entry-requests/{setup.incoming_id}"

    assert utils.get_json(f"{url}/review").status_code == 404
    assert utils.post_json(f"{url}/verify", {}).status_code == 404
    assert utils.post_json(f"{url}/reject", {}).status_code == 404
    assert utils.get_json(f"{_review_url(setup, 4711)}/review").status_code == 404


def test_create(client, app, utils, setup):
    base = f"{_base(setup.own_id)}/events/{setup.own_event_id}"

    body = utils.get_json_ok(f"{base}/calendar-entry-request-form").json
    assert body["event"]["name"] == "Own Event"

    body = utils.get_json_ok(f"{base}/requestable-calendars?keyword=Other").json
    assert [item["id"] for item in body["items"]] == [setup.other_calendar_id]
    assert body["items"][0]["organization_name"] == "Other Crew"

    response = utils.post_json(f"{base}/calendar-entry-requests", {})
    assert response.status_code == 422
    assert response.json["errors"][0]["loc"] == ["calendar_id"]

    response = utils.post_json(
        f"{base}/calendar-entry-requests",
        dict(calendar_id=setup.own_calendar_id),
    )
    assert response.status_code == 400

    response = utils.post_json(
        f"{base}/calendar-entry-requests",
        dict(calendar_id=setup.other_calendar_id),
    )
    assert response.status_code == 201
    assert "Other Calendar" in response.json["message"]
    assert _request(app, response.json["id"]) == ("inbox", None)
    assert _flashes(client)

    response = utils.post_json(
        f"{base}/calendar-entry-requests",
        dict(calendar_id=setup.other_calendar_id),
    )
    assert response.status_code == 400


def test_create_inline_has_no_flash(client, utils, setup):
    base = f"{_base(setup.own_id)}/events/{setup.own_event_id}"

    response = utils.post_json(
        f"{base}/calendar-entry-requests",
        dict(calendar_id=setup.other_calendar_id, inline=True),
    )

    assert response.status_code == 201
    assert not _flashes(client)


def test_create_for_event_of_another_organization_is_404(client, utils, setup):
    base = f"{_base(setup.own_id)}/events/{setup.other_event_id}"

    assert utils.get_json(f"{base}/calendar-entry-request-form").status_code == 404
    assert utils.get_json(f"{base}/requestable-calendars").status_code == 404
    response = utils.post_json(
        f"{base}/calendar-entry-requests",
        dict(calendar_id=setup.other_calendar_id),
    )
    assert response.status_code == 404


def test_create_for_draft_is_403(client, seeder, utils, setup):
    event_id = seeder.create_event(setup.own_id, draft=True, name="Draft")
    base = f"{_base(setup.own_id)}/events/{event_id}"

    assert utils.get_json(f"{base}/calendar-entry-request-form").status_code == 403


def test_unverified_organization_cannot_create(client, seeder, utils):
    _, admin_unit_id = seeder.setup_base(admin_unit_verified=False)
    event_id = seeder.create_event(admin_unit_id)
    utils.get_ok("/organizations")
    base = f"{_base(admin_unit_id)}/events/{event_id}"

    response = utils.post_json(f"{base}/calendar-entry-requests", dict(calendar_id=1))

    assert response.status_code == 403


def test_lookups(client, seeder, utils, setup):
    draft_id = seeder.create_event(setup.own_id, draft=True, name="Own Draft")

    body = utils.get_json_ok(f"{_base(setup.own_id)}/requestable-calendars").json
    assert [item["id"] for item in body["items"]] == [setup.other_calendar_id]

    url = f"{_base(setup.own_id)}/calendar-entry-request-events"
    body = utils.get_json_ok(f"{url}?keyword=Own").json
    ids = [item["id"] for item in body["items"]]
    assert ids == [setup.own_event_id]
    assert draft_id not in ids
    body = utils.get_json_ok(url).json
    assert setup.other_event_id not in [item["id"] for item in body["items"]]
