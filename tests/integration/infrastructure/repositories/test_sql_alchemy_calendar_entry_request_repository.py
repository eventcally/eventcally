from project.domain.events.calendar_entry_request_created import (
    CalendarEntryRequestCreated,
)
from project.domain.models.aggregates.calendar_entry_request_aggregate import (
    CalendarEntryRequestAggregate,
)
from project.domain.models.entities.actor import Actor
from project.domain.models.enums.calendar_entry_request_rejection_reason import (
    CalendarEntryRequestRejectionReason,
)
from project.domain.models.enums.calendar_entry_request_review_status import (
    CalendarEntryRequestReviewStatus,
)
from project.infrastructure.repositories.sql_alchemy_calendar_entry_request_repository import (
    SqlAlchemyCalendarEntryRequestRepository,
)
from project.infrastructure.repositories.sql_alchemy_calendar_repository import (
    SqlAlchemyCalendarRepository,
)


def test_add_get_update_remove(app, db, seeder):
    user_id, admin_unit_id = seeder.setup_base(log_in=False)
    other_admin_unit_id = seeder.create_admin_unit(
        seeder.create_user("other@test.de"), "Other Crew"
    )
    calendar_id = seeder.create_calendar(other_admin_unit_id)
    event_id = seeder.create_event(admin_unit_id)
    actor = Actor(user_id=user_id)

    with app.app_context():
        repo = SqlAlchemyCalendarEntryRequestRepository(db.session)
        calendar = SqlAlchemyCalendarRepository(db.session).get(calendar_id)
        request = CalendarEntryRequestAggregate.create(
            actor, calendar, admin_unit_id, event_id
        )

        repo.add(request)
        db.session.commit()

        created = request.get_first_domain_event_by_type(CalendarEntryRequestCreated)
        assert created.id == request.id
        loaded = repo.get(request.id)
        assert (loaded.calendar_id, loaded.event_id) == (calendar_id, event_id)
        assert loaded.review_status == CalendarEntryRequestReviewStatus.inbox
        assert repo.get_by_calendar_and_event(calendar_id, event_id).id == request.id
        assert repo.get_by_calendar_and_event(calendar_id, 4711) is None

        loaded.reject(
            actor,
            calendar,
            admin_unit_id,
            CalendarEntryRequestRejectionReason.duplicate,
        )
        repo.update(loaded)
        db.session.commit()
        loaded = repo.get(request.id)
        assert loaded.review_status == CalendarEntryRequestReviewStatus.rejected
        assert loaded.rejection_reason == CalendarEntryRequestRejectionReason.duplicate

        repo.remove(loaded)
        db.session.commit()
        assert repo.get(request.id) is None
        assert repo.get(4711) is None
