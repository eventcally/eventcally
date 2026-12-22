import json

import click
from flask import current_app
from flask.cli import AppGroup
from flask_migrate import stamp
from flask_security.confirmable import confirm_user
from sqlalchemy import MetaData, text

from project.application.commands.create_event_command import CreateEventCommand
from project.domain.models.entities.actor import Actor
from project.domain.models.enums.event_attendance_mode import EventAttendanceMode
from project.domain.models.value_objects.event_date_definition_value_object import (
    EventDateDefinitionValueObject,
)
from project.infrastructure.extensions import db
from project.infrastructure.init_data import create_initial_data
from project.infrastructure.models import (
    AdminUnit,
    AdminUnitInvitation,
    AdminUnitMember,
    AdminUnitVerificationRequest,
    AdminUnitVerificationRequestReviewStatus,
    Calendar,
    CalendarEntryRequest,
    CalendarEntryRequestReviewStatus,
    EventReference,
    EventReferenceRequest,
    EventReferenceRequestReviewStatus,
    Location,
    OAuth2Client,
)
from project.infrastructure.seed_helpers import (
    add_user_to_admin_unit_with_roles,
    complete_oauth2_client,
    get_admin_unit_by_id,
    get_event_organizer,
    insert_admin_unit_for_user,
    insert_admin_unit_member_invitation,
    upsert_admin_unit_relation,
    upsert_event_category,
    upsert_event_organizer,
    upsert_event_place,
)
from project.infrastructure.user_datastore import (
    create_user,
    find_user_by_email,
    get_user,
    set_user_accepted_tos,
)
from project.presentation.shared.scopes import scope_list

test_cli = AppGroup("test")


def _get_now_by_minute():
    from datetime import datetime

    from project.shared.dateutils import get_now

    now = get_now()
    return datetime(
        now.year, now.month, now.day, now.hour, now.minute, tzinfo=now.tzinfo
    )


def _get_default_event_place_id(admin_unit_id):
    from sqlalchemy import func

    from project.infrastructure.models import EventPlace

    return (
        EventPlace.query.filter(EventPlace.admin_unit_id == admin_unit_id)
        .order_by(func.lower(EventPlace.name))
        .first()
        .id
    )


def _get_default_organizer_id(admin_unit_id):
    admin_unit = get_admin_unit_by_id(admin_unit_id)
    return get_event_organizer(admin_unit_id, admin_unit.name).id


def _create_user(
    email="test@test.de",
    password="MeinPasswortIstDasBeste",
    confirm=True,
    tos_accepted=True,
):
    user = create_user(email, password)

    if confirm:
        confirm_user(user)

    if tos_accepted:
        set_user_accepted_tos(user)

    db.session.commit()
    return user.id


@test_cli.command("reset")
@click.option("--seed/--no-seed", default=False)
def reset(seed):
    meta = MetaData()
    meta.reflect(db.engine)

    with db.engine.connect() as con:
        with con.begin():
            for table in meta.sorted_tables:
                con.execute(text(f'ALTER TABLE "{table.name}" DISABLE TRIGGER ALL;'))
                con.execute(table.delete())
                con.execute(text(f'ALTER TABLE "{table.name}" ENABLE TRIGGER ALL;'))

    if seed:
        create_initial_data()

    click.echo("Reset done.")


@test_cli.command("drop-all")
def drop_all():
    with db.engine.connect() as conn:
        with conn.begin():
            db.drop_all()
            conn.execute(text("DROP TABLE IF EXISTS alembic_version;"))

    click.echo("Drop all done.")


@test_cli.command("create-all")
def create_all():
    stamp()
    db.create_all()
    click.echo("Create all done.")


@test_cli.command("seed")
def seed():
    create_initial_data()
    click.echo("Seed done.")


def _verify_admin_unit(admin_unit_id):
    from project.infrastructure.seed_helpers import get_admin_unit_by_name

    other_admin_unit = get_admin_unit_by_name("eventcally")

    if other_admin_unit:
        other_admin_unit_id = other_admin_unit.id
    else:
        other_user_id = _create_user("unverified@test.de")
        other_admin_unit_id = _create_admin_unit(other_user_id, "eventcally")

    _create_admin_unit_relation(
        other_admin_unit_id,
        admin_unit_id,
        verify=True,
    )


def _create_admin_unit(user_id, name, verified=False):
    user = get_user(user_id)

    admin_unit = AdminUnit()
    admin_unit.name = name
    admin_unit.short_name = name.lower().replace(" ", "")
    admin_unit.incoming_reference_requests_allowed = True
    admin_unit.incoming_verification_requests_allowed = True
    admin_unit.can_create_other = True
    admin_unit.can_verify_other = True
    admin_unit.can_invite_other = True
    admin_unit.location = Location()
    admin_unit.location.postalCode = "38640"
    admin_unit.location.city = "Goslar"
    insert_admin_unit_for_user(admin_unit, user)
    db.session.commit()

    if verified:
        _verify_admin_unit(admin_unit.id)

    return admin_unit.id


@test_cli.command("admin-unit-create")
@click.argument("user_email")
@click.argument("name", default="Meine Crew")
@click.option("--verified/--no-verified", default=True)
def create_admin_unit(user_email, name, verified):
    user = find_user_by_email(user_email)
    admin_unit_id = _create_admin_unit(user.id, name, verified=verified)
    result = {"admin_unit_id": admin_unit_id}
    click.echo(json.dumps(result))


@test_cli.command("admin-unit-member-invitation-create")
@click.argument("admin_unit_id", type=click.INT)
@click.argument("email")
def create_admin_unit_member_invitation(admin_unit_id, email):
    invitation = insert_admin_unit_member_invitation(admin_unit_id, email, [])
    result = {"invitation_id": invitation.id}
    click.echo(json.dumps(result))


@test_cli.command("admin-unit-member-create")
@click.argument("admin_unit_id", type=click.INT)
@click.argument("user_email")
def create_admin_unit_member(admin_unit_id, user_email):
    user = find_user_by_email(user_email)
    admin_unit = get_admin_unit_by_id(admin_unit_id)
    member = add_user_to_admin_unit_with_roles(user, admin_unit, [])
    db.session.commit()
    result = {"member_id": member.id}
    click.echo(json.dumps(result))


def _get_admin_unit_owner_id(admin_unit_id):
    member = AdminUnitMember.query.filter(
        AdminUnitMember.admin_unit_id == admin_unit_id,
        AdminUnitMember.is_admin,
    ).first()
    return member.user_id if member else None


def _create_event(admin_unit_id):
    command = CreateEventCommand.model_construct()
    command.admin_unit_id = admin_unit_id
    command.actor = Actor(user_id=_get_admin_unit_owner_id(admin_unit_id))
    command.category_ids = {upsert_event_category("Other").id}
    command.name = "Name"
    command.description = "Beschreibung"
    command.event_place_id = _get_default_event_place_id(admin_unit_id)
    command.organizer_id = _get_default_organizer_id(admin_unit_id)
    command.ticket_link = ""
    command.tags = ""
    command.price_info = ""
    command.attendance_mode = EventAttendanceMode.offline

    date_definition = EventDateDefinitionValueObject(
        start=_get_now_by_minute(),
    )
    command.date_definitions = [date_definition]

    message_bus = current_app.container.cqrs.message_bus()
    result = message_bus.handle(command)

    return result.id


@test_cli.command("event-create")
@click.argument("admin_unit_id", type=click.INT)
def create_event(admin_unit_id):
    event_id = _create_event(admin_unit_id)
    result = {"event_id": event_id}
    click.echo(json.dumps(result))


@test_cli.command("event-place-create")
@click.argument("admin_unit_id", type=click.INT)
@click.argument("name")
def create_event_place(admin_unit_id, name):
    event_place = upsert_event_place(admin_unit_id, name)
    db.session.commit()
    result = {"event_place_id": event_place.id}
    click.echo(json.dumps(result))


@test_cli.command("event-organizer-create")
@click.argument("admin_unit_id", type=click.INT)
@click.argument("name")
def create_event_organizer(admin_unit_id, name):
    event_organizer = upsert_event_organizer(admin_unit_id, name)
    db.session.commit()
    result = {"event_organizer_id": event_organizer.id}
    click.echo(json.dumps(result))


def _insert_default_oauth2_client(user_id):
    client = OAuth2Client()
    client.user_id = user_id
    complete_oauth2_client(client)

    metadata = dict()
    metadata["client_name"] = "Mein Client"
    metadata["scope"] = " ".join(scope_list)
    metadata["redirect_uris"] = ["/"]
    client.set_client_metadata(metadata)

    db.session.add(client)
    db.session.commit()

    return client


@test_cli.command("oauth2-client-create")
@click.argument("user_id", type=click.INT)
def create_oauth2_client(user_id):
    oauth2_client = _insert_default_oauth2_client(user_id)
    result = {
        "oauth2_client_id": oauth2_client.id,
        "oauth2_client_client_id": oauth2_client.client_id,
        "oauth2_client_secret": oauth2_client.client_secret,
        "oauth2_client_scope": oauth2_client.scope,
    }
    click.echo(json.dumps(result))


def _create_reference_request(event_id, admin_unit_id):
    reference_request = EventReferenceRequest()
    reference_request.event_id = event_id
    reference_request.admin_unit_id = admin_unit_id
    reference_request.review_status = EventReferenceRequestReviewStatus.inbox
    db.session.add(reference_request)
    db.session.commit()
    return reference_request.id


@test_cli.command("reference-request-create")
@click.argument("event_id", type=click.INT)
@click.argument("admin_unit_id", type=click.INT)
def create_reference_request(event_id, admin_unit_id):
    reference_request_id = _create_reference_request(event_id, admin_unit_id)
    result = {"reference_request_id": reference_request_id}
    click.echo(json.dumps(result))


def _create_incoming_reference_request(admin_unit_id):
    other_user_id = _create_user("other@test.de")
    other_admin_unit_id = _create_admin_unit(other_user_id, "Other Crew")
    event_id = _create_event(other_admin_unit_id)
    reference_request_id = _create_reference_request(event_id, admin_unit_id)
    return (other_user_id, other_admin_unit_id, event_id, reference_request_id)


@test_cli.command("reference-request-create-incoming")
@click.argument("admin_unit_id", type=click.INT)
def create_incoming_reference_request(admin_unit_id):
    (
        other_user_id,
        other_admin_unit_id,
        event_id,
        reference_request_id,
    ) = _create_incoming_reference_request(admin_unit_id)
    result = {
        "other_user_id": other_user_id,
        "other_admin_unit_id": other_admin_unit_id,
        "event_id": event_id,
        "reference_request_id": reference_request_id,
    }
    click.echo(json.dumps(result))


def _create_calendar(admin_unit_id, name, incoming_requests=True):
    calendar = Calendar()
    calendar.admin_unit_id = admin_unit_id
    calendar.name = name
    calendar.private = False
    calendar.incoming_reference_requests_allowed = incoming_requests
    db.session.add(calendar)
    db.session.commit()
    return calendar.id


@test_cli.command("calendar-create")
@click.argument("admin_unit_id", type=click.INT)
@click.argument("name")
def create_calendar(admin_unit_id, name):
    calendar_id = _create_calendar(admin_unit_id, name)
    click.echo(json.dumps({"calendar_id": calendar_id}))


@test_cli.command("calendar-entry-request-create-incoming")
@click.argument("admin_unit_id", type=click.INT)
def create_incoming_calendar_entry_request(admin_unit_id):
    calendar_id = _create_calendar(admin_unit_id, "My Calendar")
    other_user_id = _create_user("other@test.de")
    # Only verified organizations can ask (and have public events).
    other_admin_unit_id = _create_admin_unit(other_user_id, "Other Crew", verified=True)
    event_id = _create_event(other_admin_unit_id)

    request = CalendarEntryRequest()
    request.calendar_id = calendar_id
    request.event_id = event_id
    request.review_status = CalendarEntryRequestReviewStatus.inbox
    db.session.add(request)
    db.session.commit()

    result = {
        "calendar_id": calendar_id,
        "other_admin_unit_id": other_admin_unit_id,
        "event_id": event_id,
        "calendar_entry_request_id": request.id,
    }
    click.echo(json.dumps(result))


def _create_admin_unit_verification_request(source_admin_unit_id, target_admin_unit_id):
    target_admin_unit = get_admin_unit_by_id(target_admin_unit_id)
    target_admin_unit.can_verify_other = True
    target_admin_unit.incoming_verification_requests_allowed = True

    request = AdminUnitVerificationRequest()
    request.source_admin_unit_id = source_admin_unit_id
    request.target_admin_unit_id = target_admin_unit_id
    request.review_status = AdminUnitVerificationRequestReviewStatus.inbox
    db.session.add(request)
    db.session.commit()
    request_id = request.id
    return request_id


def _create_incoming_admin_unit_verification_request(admin_unit_id):
    other_user_id = _create_user("other@test.de")
    other_admin_unit_id = _create_admin_unit(
        other_user_id, "Other Crew", verified=False
    )
    request_id = _create_admin_unit_verification_request(
        other_admin_unit_id, admin_unit_id
    )
    return (other_user_id, other_admin_unit_id, request_id)


@test_cli.command("verification-request-create-incoming")
@click.argument("admin_unit_id", type=click.INT)
def create_incoming_admin_unit_verification_request(admin_unit_id):
    (
        other_user_id,
        other_admin_unit_id,
        verification_request_id,
    ) = _create_incoming_admin_unit_verification_request(admin_unit_id)
    result = {
        "other_user_id": other_user_id,
        "other_admin_unit_id": other_admin_unit_id,
        "verification_request_id": verification_request_id,
    }
    click.echo(json.dumps(result))


def _create_reference(event_id, admin_unit_id):
    reference = EventReference()
    reference.event_id = event_id
    reference.admin_unit_id = admin_unit_id
    db.session.add(reference)
    db.session.commit()
    return reference.id


def _create_incoming_reference(admin_unit_id):
    other_user_id = _create_user("other@test.de")
    other_admin_unit_id = _create_admin_unit(other_user_id, "Other Crew")
    event_id = _create_event(other_admin_unit_id)
    reference_id = _create_reference(event_id, admin_unit_id)
    return (other_user_id, other_admin_unit_id, event_id, reference_id)


@test_cli.command("reference-create-incoming")
@click.argument("admin_unit_id", type=click.INT)
def create_incoming_request(admin_unit_id):
    (
        other_user_id,
        other_admin_unit_id,
        event_id,
        reference_id,
    ) = _create_incoming_reference(admin_unit_id)
    result = {
        "other_user_id": other_user_id,
        "other_admin_unit_id": other_admin_unit_id,
        "event_id": event_id,
        "reference_id": reference_id,
    }
    click.echo(json.dumps(result))


def _create_admin_unit_relation(
    admin_unit_id,
    target_admin_unit_id,
    auto_verify_event_reference_requests=False,
    verify=False,
):
    relation = upsert_admin_unit_relation(admin_unit_id, target_admin_unit_id)
    relation.auto_verify_event_reference_requests = auto_verify_event_reference_requests
    relation.verify = verify
    db.session.commit()
    return relation.id


def _create_any_admin_unit_relation(admin_unit_id):
    other_user_id = _create_user("other@test.de")
    other_admin_unit_id = _create_admin_unit(other_user_id, "Other Crew")
    relation_id = _create_admin_unit_relation(admin_unit_id, other_admin_unit_id)
    return (other_user_id, other_admin_unit_id, relation_id)


@test_cli.command("admin-unit-relation-create")
@click.argument("admin_unit_id", type=click.INT)
def create_admin_unit_relation(admin_unit_id):
    (
        other_user_id,
        other_admin_unit_id,
        relation_id,
    ) = _create_any_admin_unit_relation(admin_unit_id)
    result = {
        "other_user_id": other_user_id,
        "other_admin_unit_id": other_admin_unit_id,
        "relation_id": relation_id,
    }
    click.echo(json.dumps(result))


def _create_admin_unit_invitation(
    admin_unit_id,
    email="invited@test.de",
    admin_unit_name="Invited Organization",
):
    invitation = AdminUnitInvitation()
    invitation.admin_unit_id = admin_unit_id
    invitation.email = email
    invitation.admin_unit_name = admin_unit_name
    db.session.add(invitation)
    db.session.commit()
    return invitation.id


@test_cli.command("admin-unit-organization-invitation-create")
@click.argument("admin_unit_id", type=click.INT)
@click.argument("email")
def create_admin_unit_organization_invitation(admin_unit_id, email):
    invitation_id = _create_admin_unit_invitation(admin_unit_id, email)
    result = {
        "invitation_id": invitation_id,
    }
    click.echo(json.dumps(result))
