BASE = "/bff/manage/organizations/{}/calendars"


def _shell(utils, admin_unit_id):
    """Loads the Vue 3 shell: it carries the CSRF token for the writes."""
    utils.get_ok(f"/manage/admin_unit/{admin_unit_id}/calendars")


def _flashes(client):
    with client.session_transaction() as session:
        return [
            (category, str(message))
            for category, message in session.get("_flashes", [])
        ]


def _other_organization(seeder):
    owner_id = seeder.create_user(email="other@test.de")
    return seeder.create_admin_unit(owner_id, name="Andere Crew")


def _setup(seeder, utils):
    _, admin_unit_id = seeder.setup_base()
    _shell(utils, admin_unit_id)
    return admin_unit_id


def _names(calendar_id, app):
    with app.app_context():
        from project.infrastructure.extensions import db
        from project.infrastructure.models import Calendar

        calendar = db.session.get(Calendar, calendar_id)
        return calendar and (calendar.name, calendar.description, calendar.private)


# access


def test_anonymous_is_401(client, seeder, utils):
    admin_unit_id = seeder.create_admin_unit(seeder.create_user())
    base = BASE.format(admin_unit_id)

    for call in (
        lambda: utils.get_json(f"{base}/list"),
        lambda: utils.get_json(f"{base}/create-form"),
        lambda: utils.get_json(f"{base}/choices"),
        lambda: utils.get_json(f"{base}/1"),
        lambda: utils.post_json(base, {"name": "x"}),
    ):
        assert call().status_code == 401


def test_member_without_rights_is_403(client, seeder, utils):
    owner_id = seeder.create_user("owner@owner")
    admin_unit_id = seeder.create_admin_unit(owner_id, "Other crew")
    seeder.create_admin_unit_member(admin_unit_id, [])
    utils.login()
    calendar_id = seeder.create_calendar(admin_unit_id)
    utils.get_ok("/organizations")
    base = BASE.format(admin_unit_id)

    for url in (
        f"{base}/list",
        f"{base}/create-form",
        f"{base}/choices",
        f"{base}/name-availability?name=x",
        f"{base}/{calendar_id}",
    ):
        assert utils.get_json(url).status_code == 403
    assert utils.post_json(base, {"name": "x"}).status_code == 403
    assert utils.put_json(f"{base}/{calendar_id}", {"name": "x"}).status_code == 403


def test_calendar_of_another_organization_is_404(client, app, seeder, utils):
    admin_unit_id = _setup(seeder, utils)
    other_id = _other_organization(seeder)
    foreign_id = seeder.create_calendar(other_id, "Fremd")
    url = f"{BASE.format(admin_unit_id)}/{foreign_id}"

    assert utils.get_json(url).status_code == 404
    assert utils.put_json(url, {"name": "Neu"}).status_code == 404
    assert utils.post_json(f"{url}/delete", {"name": "Fremd"}).status_code == 404
    assert utils.get_json(f"{BASE.format(admin_unit_id)}/4711").status_code == 404
    assert _names(foreign_id, app) == ("Fremd", None, False)


# forms and list


def test_forms(client, seeder, utils):
    admin_unit_id = _setup(seeder, utils)
    calendar_id = seeder.create_calendar(admin_unit_id, "Sport", private=True)
    base = BASE.format(admin_unit_id)

    create = utils.get_json_ok(f"{base}/create-form").json
    assert create["id"] is None and create["name"] == "" and create["private"] is False

    form = utils.get_json_ok(f"{base}/{calendar_id}").json
    assert (form["id"], form["name"], form["private"]) == (calendar_id, "Sport", True)


def test_list_and_choices(client, seeder, utils):
    admin_unit_id = _setup(seeder, utils)
    seeder.create_calendar(admin_unit_id, "Sport")
    seeder.create_calendar(admin_unit_id, "Geheim", private=True)
    _other_organization(seeder)
    base = BASE.format(admin_unit_id)

    page = utils.get_json_ok(f"{base}/list").json

    assert [(i["name"], i["private"]) for i in page["items"]] == [
        ("Geheim", True),
        ("Sport", False),
    ]
    assert page["can_write"] is True
    public = {i["name"]: i["public_url"] for i in page["items"]}
    assert public["Geheim"] is None and public["Sport"].startswith("/calendars/")
    assert [
        i["name"] for i in utils.get_json_ok(f"{base}/list?keyword=sp").json["items"]
    ] == ["Sport"]
    assert utils.get_json(f"{base}/list?page=9").status_code == 404

    choices = utils.get_json_ok(f"{base}/choices").json["items"]
    assert [(c["name"], c["private"]) for c in choices] == [
        ("Geheim", True),
        ("Sport", False),
    ]


def test_name_availability(client, seeder, utils):
    admin_unit_id = _setup(seeder, utils)
    calendar_id = seeder.create_calendar(admin_unit_id, "Sport")
    url = f"{BASE.format(admin_unit_id)}/name-availability"

    assert utils.get_json_ok(f"{url}?name=sport").json["name_taken"] is True
    assert utils.get_json_ok(f"{url}?name=Neu").json["name_taken"] is False
    assert (
        utils.get_json_ok(f"{url}?name=sport&exclude_id={calendar_id}").json[
            "name_taken"
        ]
        is False
    )
    assert utils.get_json_ok(url).json["name_taken"] is None


# writes


def test_incoming_requests_flag(client, app, seeder, utils):
    admin_unit_id = _setup(seeder, utils)
    base = BASE.format(admin_unit_id)

    response = utils.post_json(
        base, {"name": "Sport", "incoming_reference_requests_allowed": True}
    )
    calendar_id = response.json["id"]
    form = utils.get_json(f"{base}/{calendar_id}").json
    assert form["incoming_reference_requests_allowed"] is True

    utils.put_json(f"{base}/{calendar_id}", {"name": "Sport"})
    form = utils.get_json(f"{base}/{calendar_id}").json
    assert form["incoming_reference_requests_allowed"] is False


def test_create_update_and_delete(client, app, seeder, utils):
    admin_unit_id = _setup(seeder, utils)
    base = BASE.format(admin_unit_id)

    response = utils.post_json(
        base, {"name": " Sport ", "description": "Text", "private": True}
    )
    assert response.status_code == 201
    calendar_id = response.json["id"]
    assert (
        response.json["redirect_url"] == f"/manage/admin_unit/{admin_unit_id}/calendars"
    )
    assert _names(calendar_id, app) == ("Sport", "Text", True)
    assert _flashes(client)[-1][0] == "success"

    response = utils.put_json(
        f"{base}/{calendar_id}", {"name": "Sport", "description": "", "private": False}
    )
    assert response.status_code == 200
    assert _names(calendar_id, app) == ("Sport", None, False)

    response = utils.post_json(f"{base}/{calendar_id}/delete", {"name": "sport"})
    assert response.status_code == 200
    assert _names(calendar_id, app) is None


def test_create_inline_does_not_flash(client, seeder, utils):
    admin_unit_id = _setup(seeder, utils)

    utils.post_json(BASE.format(admin_unit_id), {"name": "Sport", "inline": True})

    assert _flashes(client) == []


def test_duplicate_name_is_a_field_error(client, seeder, utils):
    admin_unit_id = _setup(seeder, utils)
    base = BASE.format(admin_unit_id)
    other_id = seeder.create_calendar(admin_unit_id, "Zwei")
    seeder.create_calendar(admin_unit_id, "Sport")

    response = utils.post_json(base, {"name": "sport"})
    assert response.status_code == 422
    assert response.json["errors"][0]["loc"] == ["name"]
    assert utils.put_json(f"{base}/{other_id}", {"name": "SPORT"}).status_code == 422


def test_delete_needs_the_name(client, app, seeder, utils):
    admin_unit_id = _setup(seeder, utils)
    calendar_id = seeder.create_calendar(admin_unit_id, "Sport")

    response = utils.post_json(
        f"{BASE.format(admin_unit_id)}/{calendar_id}/delete", {"name": "falsch"}
    )

    assert response.status_code == 422
    assert _names(calendar_id, app) is not None


# calendars of an event


def test_event_calendars(client, seeder, utils):
    admin_unit_id = _setup(seeder, utils)
    event_id = seeder.create_event(admin_unit_id)
    first = seeder.create_calendar(admin_unit_id, "Erster")
    second = seeder.create_calendar(admin_unit_id, "Zweiter")
    seeder.create_calendar_entry(first, event_id)
    url = f"/bff/manage/organizations/{admin_unit_id}/events/{event_id}/calendars"

    body = utils.get_json_ok(url).json
    assert [c["id"] for c in body["choices"]] == [first, second]
    assert body["selected_ids"] == [first]

    response = utils.put_json(url, {"calendar_ids": [second]})
    assert response.status_code == 200
    assert utils.get_json_ok(url).json["selected_ids"] == [second]


def test_event_calendars_reject_foreign_calendars_and_events(client, seeder, utils):
    admin_unit_id = _setup(seeder, utils)
    other_id = _other_organization(seeder)
    event_id = seeder.create_event(admin_unit_id)
    foreign_calendar = seeder.create_calendar(other_id, "Fremd")
    foreign_draft = seeder.create_event(other_id, name="Fremd", draft=True)
    own_url = f"/bff/manage/organizations/{admin_unit_id}/events/{event_id}/calendars"

    assert (
        utils.put_json(own_url, {"calendar_ids": [foreign_calendar]}).status_code == 422
    )
    url = f"/bff/manage/organizations/{admin_unit_id}/events/{foreign_draft}/calendars"
    assert utils.get_json(url).status_code == 404
    assert utils.put_json(url, {"calendar_ids": []}).status_code == 404


def test_choices_collect_every_page(client, seeder, utils):
    admin_unit_id = _setup(seeder, utils)
    for number in range(101):
        seeder.create_calendar(admin_unit_id, f"Kalender {number:03d}")

    choices = utils.get_json_ok(f"{BASE.format(admin_unit_id)}/choices").json["items"]

    assert len(choices) == 101
    assert choices[-1]["name"] == "Kalender 100"


# notifications


def _install_webhook_app(app, seeder, admin_unit_id, event_types):
    from project.infrastructure.extensions import db
    from project.infrastructure.models import OAuth2Client
    from project.infrastructure.models.webhook import Webhook

    app_id = seeder.insert_default_oauth2_client_app(admin_unit_id=admin_unit_id)
    with app.app_context():
        client = db.session.get(OAuth2Client, app_id)
        client.webhook = Webhook(
            url="https://example.com/hook",
            secret="secret",
            disabled=False,
            event_types=event_types,
        )
        db.session.commit()
    seeder.install_app(app_id, admin_unit_id)


def _webhook_event_types(app):
    from project.infrastructure.models.webhook_event import WebhookEvent

    with app.app_context():
        return sorted(e.event_type for e in WebhookEvent.query.all())


def _notified(app):
    with app.app_context():
        app.test_event_dispatcher.handle_pending_events()
    return [e["recipient"] for e in app.test_email_service.sent_emails]


def _notification_setup(app, seeder, utils, requests_mock, private=False):
    requests_mock.post("https://example.com/hook")
    admin_unit_id = _setup(seeder, utils)
    owner_id = seeder.create_user(email="other@test.de")
    other_id = seeder.create_admin_unit(owner_id, name="Andere Crew", verified=True)
    event_id = seeder.create_event(other_id, name="Fremdes Event")
    calendar_id = seeder.create_calendar(admin_unit_id, "Sport", private=private)
    _install_webhook_app(
        app,
        seeder,
        other_id,
        ["event.added_to_calendar", "event.removed_from_calendar"],
    )
    _install_webhook_app(
        app, seeder, admin_unit_id, ["calendar_entry.created", "calendar_entry.deleted"]
    )
    url = f"/bff/manage/organizations/{admin_unit_id}/events/{event_id}/calendars"
    return admin_unit_id, other_id, calendar_id, url


def test_adding_and_removing_foreign_event_notifies(
    client, app, seeder, utils, requests_mock
):
    _, _, calendar_id, url = _notification_setup(app, seeder, utils, requests_mock)

    assert utils.put_json(url, {"calendar_ids": [calendar_id]}).status_code == 200
    assert _notified(app) == ["other@test.de"]
    assert _webhook_event_types(app) == [
        "calendar_entry.created",
        "event.added_to_calendar",
    ]

    assert utils.put_json(url, {"calendar_ids": []}).status_code == 200
    assert _notified(app) == ["other@test.de", "other@test.de"]
    assert _webhook_event_types(app) == [
        "calendar_entry.created",
        "calendar_entry.deleted",
        "event.added_to_calendar",
        "event.removed_from_calendar",
    ]


def test_private_calendar_notifies_nobody(client, app, seeder, utils, requests_mock):
    _, _, calendar_id, url = _notification_setup(
        app, seeder, utils, requests_mock, private=True
    )

    assert utils.put_json(url, {"calendar_ids": [calendar_id]}).status_code == 200
    assert utils.put_json(url, {"calendar_ids": []}).status_code == 200

    assert _notified(app) == []
    assert _webhook_event_types(app) == []


def test_own_event_in_own_calendar_sends_webhooks_but_no_mail(
    client, app, seeder, utils, requests_mock
):
    requests_mock.post("https://example.com/hook")
    admin_unit_id = _setup(seeder, utils)
    event_id = seeder.create_event(admin_unit_id)
    calendar_id = seeder.create_calendar(admin_unit_id, "Sport")
    _install_webhook_app(
        app,
        seeder,
        admin_unit_id,
        ["event.added_to_calendar", "calendar_entry.created"],
    )
    url = f"/bff/manage/organizations/{admin_unit_id}/events/{event_id}/calendars"

    assert utils.put_json(url, {"calendar_ids": [calendar_id]}).status_code == 200

    assert _notified(app) == []
    assert _webhook_event_types(app) == [
        "calendar_entry.created",
        "event.added_to_calendar",
    ]


CALENDAR_WEBHOOKS = ["calendar.created", "calendar.updated", "calendar.deleted"]


def _sent(app):
    with app.app_context():
        app.test_event_dispatcher.handle_pending_events()
    return _webhook_event_types(app)


def test_calendar_crud_sends_webhooks(client, app, seeder, utils, requests_mock):
    requests_mock.post("https://example.com/hook")
    admin_unit_id = _setup(seeder, utils)
    _install_webhook_app(app, seeder, admin_unit_id, CALENDAR_WEBHOOKS)
    base = BASE.format(admin_unit_id)

    response = utils.post_json(base, {"name": "Sport", "private": True})
    assert response.status_code == 201
    calendar_id = response.json["id"]
    assert _sent(app) == ["calendar.created"]

    # the payload carries the real id, not -1
    from project.infrastructure.models.webhook_event import WebhookEvent

    with app.app_context():
        payload = WebhookEvent.query.one().payload
    assert payload["id"] == calendar_id
    assert payload["organization_id"] == admin_unit_id

    # unchanged values send nothing
    response = utils.put_json(
        f"{base}/{calendar_id}", {"name": "Sport", "description": "", "private": True}
    )
    assert response.status_code == 200
    assert _sent(app) == ["calendar.created"]

    response = utils.put_json(
        f"{base}/{calendar_id}", {"name": "Sport", "description": "", "private": False}
    )
    assert response.status_code == 200
    assert _sent(app) == ["calendar.created", "calendar.updated"]

    response = utils.post_json(f"{base}/{calendar_id}/delete", {"name": "Sport"})
    assert response.status_code == 200
    assert _sent(app) == [
        "calendar.created",
        "calendar.deleted",
        "calendar.updated",
    ]


def test_deleting_a_calendar_with_entries_sends_only_calendar_deleted(
    client, app, seeder, utils, requests_mock
):
    requests_mock.post("https://example.com/hook")
    admin_unit_id = _setup(seeder, utils)
    event_id = seeder.create_event(admin_unit_id)
    calendar_id = seeder.create_calendar(admin_unit_id, "Sport")
    _install_webhook_app(
        app,
        seeder,
        admin_unit_id,
        CALENDAR_WEBHOOKS + ["calendar_entry.deleted", "event.removed_from_calendar"],
    )
    url = f"/bff/manage/organizations/{admin_unit_id}/events/{event_id}/calendars"
    assert utils.put_json(url, {"calendar_ids": [calendar_id]}).status_code == 200

    response = utils.post_json(
        f"{BASE.format(admin_unit_id)}/{calendar_id}/delete", {"name": "Sport"}
    )

    assert response.status_code == 200
    assert _sent(app) == ["calendar.deleted"]
