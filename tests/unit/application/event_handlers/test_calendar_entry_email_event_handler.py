"""Unit tests for CalendarEntryEmailEventHandler."""

from unittest.mock import MagicMock

import pytest

from project.application.event_handlers.calendar_entry_email_event_handler import (
    CalendarEntryEmailEventHandler,
)
from project.domain import events
from project.domain.models.entities.actor import Actor


def _event(event_cls, calendar_admin_unit_id=1, admin_unit_id=2):
    return event_cls(
        actor=Actor(),
        id=4,
        calendar_id=7,
        calendar_name="Cal",
        calendar_admin_unit_id=calendar_admin_unit_id,
        event_id=3,
        admin_unit_id=admin_unit_id,
    )


class TestCalendarEntryEmailEventHandler:
    def _handler(self, org_service, event_read_repo):
        return CalendarEntryEmailEventHandler(
            organization_service=org_service, event_read_repo=event_read_repo
        )

    @pytest.mark.parametrize(
        "event_cls, template",
        [
            (events.EventAddedToCalendar, "event_added_to_calendar_notice"),
            (events.EventRemovedFromCalendar, "event_removed_from_calendar_notice"),
        ],
    )
    def test_sends_mail_to_event_organization(self, uow, event_cls, template):
        org_service = MagicMock()
        event_read_repo = MagicMock()
        organization = MagicMock()
        organization.name = "Calendar Org"
        uow.organizations.get = MagicMock(return_value=organization)
        ev = _event(event_cls)

        self._handler(org_service, event_read_repo).handle(ev, uow)

        event_read_repo.get.assert_called_once_with(3)
        uow.organizations.get.assert_called_once_with(1)
        org_service.send_template_mails_to_members_async.assert_called_once_with(
            uow,
            2,
            "events:write",
            template,
            event=event_read_repo.get.return_value,
            calendar_entry=ev,
            calendar_organization_name="Calendar Org",
        )

    def test_same_organization_sends_nothing(self, uow):
        org_service = MagicMock()
        event_read_repo = MagicMock()

        self._handler(org_service, event_read_repo).handle(
            _event(events.EventAddedToCalendar, 2, 2), uow
        )

        org_service.send_template_mails_to_members_async.assert_not_called()

    def test_missing_event_sends_nothing(self, uow):
        org_service = MagicMock()
        event_read_repo = MagicMock()
        event_read_repo.get.return_value = None

        self._handler(org_service, event_read_repo).handle(
            _event(events.EventAddedToCalendar), uow
        )

        org_service.send_template_mails_to_members_async.assert_not_called()

    def test_missing_calendar_organization_passes_none(self, uow):
        org_service = MagicMock()
        event_read_repo = MagicMock()
        uow.organizations.get = MagicMock(return_value=None)

        self._handler(org_service, event_read_repo).handle(
            _event(events.EventRemovedFromCalendar), uow
        )

        kwargs = org_service.send_template_mails_to_members_async.call_args.kwargs
        assert kwargs["calendar_organization_name"] is None

    def test_added_via_request_sends_no_mail(self, uow):
        org_service = MagicMock()
        ev = _event(events.EventAddedToCalendar).model_copy(
            update={"via_request": True}
        )

        self._handler(org_service, MagicMock()).handle(ev, uow)

        org_service.send_template_mails_to_members_async.assert_not_called()
