from project.domain.types import (
    ObjectId,
    OptionalChangedOptionalValue,
    OptionalChangedValue,
)
from project.domain.types.optional_changed_value_field_factory import (
    OptionalChangedValueField,
)

from .base import Event


class CalendarUpdated(Event):
    id: ObjectId
    admin_unit_id: ObjectId
    name: OptionalChangedValue[str] = OptionalChangedValueField()
    description: OptionalChangedOptionalValue[str] = OptionalChangedValueField()
    private: OptionalChangedValue[bool] = OptionalChangedValueField()
    incoming_reference_requests_allowed: OptionalChangedValue[bool] = (
        OptionalChangedValueField()
    )
