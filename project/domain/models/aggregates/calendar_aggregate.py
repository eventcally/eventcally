from __future__ import annotations

from typing import Optional

from pydantic import field_validator

from project.domain.events.calendar_created import CalendarCreated
from project.domain.events.calendar_deleted import CalendarDeleted
from project.domain.events.calendar_updated import CalendarUpdated
from project.domain.models.aggregates.base_aggregate import BaseAggregate
from project.domain.models.entities.actor import Actor
from project.domain.types import unset
from project.domain.types.object_id import ObjectId
from project.domain.types.text import TrimmedText
from project.domain.types.unsetable import NullableUnsetable, Unsetable


class CalendarAggregate(BaseAggregate):
    id: ObjectId
    admin_unit_id: ObjectId
    name: TrimmedText
    description: Optional[str] = None
    private: bool = False
    incoming_reference_requests_allowed: bool = False

    @field_validator("name")
    @classmethod
    def _name_must_not_be_empty(cls, value: str) -> str:
        if not value:
            raise ValueError("Name must not be empty")
        return value

    @classmethod
    def create(
        cls,
        actor: Actor,
        admin_unit_id: ObjectId,
        name: str,
        description: Optional[str] = None,
        private: bool = False,
        incoming_reference_requests_allowed: bool = False,
    ) -> CalendarAggregate:
        instance = cls(
            id=-1,
            admin_unit_id=admin_unit_id,
            name=name,
            description=description,
            private=private,
            incoming_reference_requests_allowed=incoming_reference_requests_allowed,
        )

        instance.domain_events.append(
            CalendarCreated(
                actor=actor,
                id=-1,
                admin_unit_id=instance.admin_unit_id,
                name=instance.name,
                description=instance.description,
                private=instance.private,
                incoming_reference_requests_allowed=(
                    instance.incoming_reference_requests_allowed
                ),
            )
        )
        return instance

    def update(
        self,
        actor: Actor,
        name: Unsetable[str] = unset,
        description: NullableUnsetable[str] = unset,
        private: Unsetable[bool] = unset,
        incoming_reference_requests_allowed: Unsetable[bool] = unset,
    ):
        event = CalendarUpdated(
            actor=actor, id=self.id, admin_unit_id=self.admin_unit_id
        )

        self._update_field_with_value("name", name, event)
        self._update_field_with_value("description", description, event)
        self._update_field_with_value("private", private, event)
        self._update_field_with_value(
            "incoming_reference_requests_allowed",
            incoming_reference_requests_allowed,
            event,
        )

        self.validate_self()

        if event.has_changed_values():
            self.domain_events.append(event)

    def delete(self, actor: Actor):
        self.domain_events.append(
            CalendarDeleted(actor=actor, id=self.id, admin_unit_id=self.admin_unit_id)
        )
