from __future__ import annotations

from typing import Optional

from sqlalchemy.event import listens_for

from project.domain.models.aggregates.calendar_entry_request_aggregate import (
    CalendarEntryRequestAggregate,
)
from project.infrastructure.extensions import db
from project.infrastructure.models.calendar_entry_request_generated import (
    CalendarEntryRequestGeneratedMixin,
    CalendarEntryRequestReviewStatus,
)


class CalendarEntryRequest(db.Model, CalendarEntryRequestGeneratedMixin):
    @classmethod
    def from_aggregate(
        cls, aggregate: CalendarEntryRequestAggregate
    ) -> CalendarEntryRequest:
        model = cls()
        model.fill_from_aggregate(aggregate)
        return model

    def fill_from_aggregate(self, aggregate: CalendarEntryRequestAggregate):
        self.id = aggregate.id if aggregate.id and aggregate.id > 0 else None
        self.calendar_id = aggregate.calendar_id
        self.event_id = aggregate.event_id
        self.review_status = aggregate.review_status
        self.rejection_reason = aggregate.rejection_reason

    @classmethod
    def to_aggregate(
        cls, model: Optional[CalendarEntryRequest]
    ) -> Optional[CalendarEntryRequestAggregate]:
        if model is None:  # pragma: no cover
            return None

        return CalendarEntryRequestAggregate(
            id=model.id,
            calendar_id=model.calendar_id,
            event_id=model.event_id,
            review_status=(model.review_status.value if model.review_status else None),
            rejection_reason=(
                model.rejection_reason.value if model.rejection_reason else None
            ),
        )


@listens_for(CalendarEntryRequest, "before_insert")
@listens_for(CalendarEntryRequest, "before_update")
def before_saving_calendar_entry_request(mapper, connect, self):
    if self.review_status != CalendarEntryRequestReviewStatus.rejected:
        self.rejection_reason = None
