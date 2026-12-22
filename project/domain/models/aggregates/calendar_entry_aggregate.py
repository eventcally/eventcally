from __future__ import annotations

from project.domain import events
from project.domain.models.aggregates.base_aggregate import BaseAggregate
from project.domain.models.aggregates.calendar_aggregate import CalendarAggregate
from project.domain.models.entities.actor import Actor
from project.domain.types.object_id import ObjectId


class CalendarEntryAggregate(BaseAggregate):
    id: ObjectId
    calendar_id: ObjectId
    event_id: ObjectId

    @classmethod
    def create(
        cls,
        actor: Actor,
        calendar: CalendarAggregate,
        event_admin_unit_id: ObjectId,
        event_id: ObjectId,
        via_request: bool = False,
    ) -> CalendarEntryAggregate:
        instance = cls(id=-1, calendar_id=calendar.id, event_id=event_id)

        if not calendar.private:
            instance.domain_events.append(
                events.EventAddedToCalendar(
                    actor=actor,
                    id=-1,
                    calendar_id=calendar.id,
                    calendar_name=calendar.name,
                    calendar_admin_unit_id=calendar.admin_unit_id,
                    event_id=event_id,
                    admin_unit_id=event_admin_unit_id,
                    via_request=via_request,
                )
            )

        return instance

    def delete(
        self, actor: Actor, calendar: CalendarAggregate, event_admin_unit_id: ObjectId
    ):
        if not calendar.private:
            self.domain_events.append(
                events.EventRemovedFromCalendar(
                    actor=actor,
                    id=self.id,
                    calendar_id=calendar.id,
                    calendar_name=calendar.name,
                    calendar_admin_unit_id=calendar.admin_unit_id,
                    event_id=self.event_id,
                    admin_unit_id=event_admin_unit_id,
                )
            )
