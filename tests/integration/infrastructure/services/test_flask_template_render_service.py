from datetime import datetime, timezone

import pytest


def test_render_template(app):
    with app.app_context():
        from project.infrastructure.services.flask_template_render_service import (
            FlaskTemplateRenderService,
        )

        report = {
            "contact_name": "John Doe",
            "contact_email": "john.doe@example.com",
            "message": "This is a sample event report.",
        }
        event = {"id": 1}

        service = FlaskTemplateRenderService()
        result = service.render_template(
            "email/event_report_notice.txt", report=report, event=event
        )
        assert "John Doe" in result


def _referenced_event_changed_context():
    from project.application.read_models.event_change_summary_read_model import (
        EventChangeSummaryReadModel,
    )
    from project.application.read_models.event_read_model import (
        AdminUnitReadModel,
        EventDateDefinitionReadModel,
        EventReadModel,
        OrganizerReadModel,
    )
    from project.domain.models.enums.event_attendance_mode import EventAttendanceMode
    from project.domain.models.enums.event_status import EventStatus
    from project.domain.types.changed_value import ChangedValue

    event = EventReadModel(
        id=1,
        name="New Name",
        is_recurring=False,
        admin_unit=AdminUnitReadModel(id=1, name="Organization"),
        organizer=OrganizerReadModel(id=2, name="New Organizer"),
        min_start_definition=EventDateDefinitionReadModel(
            start=datetime(2026, 2, 1, 10, 0, tzinfo=timezone.utc)
        ),
    )
    changes = EventChangeSummaryReadModel(
        name=ChangedValue(old="Old Name", new="New Name"),
        status=ChangedValue(old=EventStatus.scheduled, new=EventStatus.cancelled),
        attendance_mode=ChangedValue(
            old=EventAttendanceMode.online, new=EventAttendanceMode.offline
        ),
        booked_up=ChangedValue(old=None, new=True),
        organizer=ChangedValue(old=None, new="New Organizer"),
        event_place=ChangedValue(old="Old Place", new="New Place"),
        date_definitions=ChangedValue(
            old=[
                EventDateDefinitionReadModel(
                    start=datetime(2026, 1, 1, 10, 0, tzinfo=timezone.utc)
                )
            ],
            new=[
                EventDateDefinitionReadModel(
                    start=datetime(2026, 2, 1, 10, 0, tzinfo=timezone.utc)
                ),
                EventDateDefinitionReadModel(
                    start=datetime(2026, 2, 8, 10, 0, tzinfo=timezone.utc),
                    recurrence_rule="RRULE:FREQ=WEEKLY",
                ),
            ],
        ),
    )

    class _Reference:
        id = 7
        admin_unit_id = 1

    return {"event": event, "reference": _Reference(), "changes": changes}


def test_render_referenced_event_changed_notice_with_changes(app):
    with app.app_context():
        from project.infrastructure.services.flask_template_render_service import (
            FlaskTemplateRenderService,
        )

        service = FlaskTemplateRenderService()
        context = _referenced_event_changed_context()

        body = service.render_template_with_locale(
            "en", "email/referenced_event_changed_notice.txt", **context
        )
        html = service.render_template_with_locale(
            "en", "email/referenced_event_changed_notice.html", **context
        )

    for result in (body, html):
        assert "What changed" in result
        # Names, not ids
        assert "Old Place -> New Place" in result or "Old Place" in result
        assert "New Organizer" in result
        # A deleted / unset old side renders as a placeholder, never as None
        assert "None" not in result
        # Enums and booleans are translated, not dumped
        assert "EventStatus.cancelled" not in str(result)
        # Full date lists, old and new
        assert "Dates (previously)" in result
        assert "Dates (new)" in result

    # The plain text variant must not leak markup from the shared macros
    assert "<ul>" not in body
    assert "<li>" not in body


def test_render_referenced_event_changed_notice_without_changes(app):
    with app.app_context():
        from project.infrastructure.services.flask_template_render_service import (
            FlaskTemplateRenderService,
        )

        service = FlaskTemplateRenderService()
        context = _referenced_event_changed_context()
        context["changes"] = None

        body = service.render_template_with_locale(
            "en", "email/referenced_event_changed_notice.txt", **context
        )
        html = service.render_template_with_locale(
            "en", "email/referenced_event_changed_notice.html", **context
        )

    for result in (body, html):
        assert "A referenced event was changed." in result
        assert "What changed" not in result


@pytest.mark.parametrize(
    "name, sentence",
    [
        ("event_added_to_calendar_notice", "was added to the calendar"),
        ("event_removed_from_calendar_notice", "was removed from the calendar"),
    ],
)
def test_render_calendar_entry_notices(app, name, sentence):
    with app.app_context():
        from project.domain import events
        from project.domain.models.entities.actor import Actor
        from project.infrastructure.services.flask_template_render_service import (
            FlaskTemplateRenderService,
        )

        service = FlaskTemplateRenderService()
        context = _referenced_event_changed_context()
        context["calendar_entry"] = events.EventAddedToCalendar(
            actor=Actor(),
            id=4,
            calendar_id=7,
            calendar_name="Sport",
            calendar_admin_unit_id=1,
            event_id=1,
            admin_unit_id=2,
        )
        context["calendar_organization_name"] = "Sportverein"

        for extension in ("txt", "html"):
            result = service.render_template_with_locale(
                "en", f"email/{name}.{extension}", **context
            )

            assert sentence in result
            assert "Sport" in result
            assert "Sportverein" in result
            assert "/calendars/7" in result


@pytest.mark.parametrize(
    "name, sentence, url",
    [
        (
            "calendar_entry_request_notice",
            "new request to add an event",
            "/manage/admin_unit/1/incoming_calendar_entry_request/4/review",
        ),
        (
            "calendar_entry_request_review_status_notice",
            "Sport",
            "/manage/admin_unit/2/outgoing_calendar_entry_request/4",
        ),
        (
            "calendar_event_changed_notice",
            "Sport",
            "/calendars/7",
        ),
    ],
)
def test_render_calendar_entry_request_notices(app, name, sentence, url):
    with app.app_context():
        from project.domain import events
        from project.domain.models.entities.actor import Actor
        from project.domain.models.enums.calendar_entry_request_rejection_reason import (
            CalendarEntryRequestRejectionReason,
        )
        from project.domain.models.enums.calendar_entry_request_review_status import (
            CalendarEntryRequestReviewStatus,
        )
        from project.infrastructure.services.flask_template_render_service import (
            FlaskTemplateRenderService,
        )

        service = FlaskTemplateRenderService()
        context = _referenced_event_changed_context()
        context["request"] = events.CalendarEntryRequestReviewed(
            actor=Actor(),
            id=4,
            calendar_id=7,
            calendar_name="Sport",
            calendar_admin_unit_id=1,
            event_id=1,
            admin_unit_id=2,
            review_status=CalendarEntryRequestReviewStatus.rejected,
            rejection_reason=CalendarEntryRequestRejectionReason.duplicate,
        )
        context["calendars"] = [{"id": 7, "name": "Sport"}]

        for extension in ("txt", "html"):
            result = service.render_template_with_locale(
                "en", f"email/{name}.{extension}", **context
            )

            assert sentence in result
            assert url in result
