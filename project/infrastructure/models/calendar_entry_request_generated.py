from enum import IntEnum
from flask_security import AsaList
from geoalchemy2 import Geometry
from project.infrastructure.extensions import db
from sqlalchemy import (
    Index,
    Boolean,
    DateTime,
    Column,
    Integer,
    LargeBinary,
    Numeric,
    String,
    Unicode,
    UniqueConstraint,
    ForeignKey,
    UnicodeText,
    CheckConstraint,
    cast,
)
from sqlalchemy.dialects import postgresql
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.mutable import MutableList
from sqlalchemy.orm import backref, deferred, relationship, remote
from sqlalchemy_utils import ColorType
import datetime
from project.infrastructure.dbtypes import IntegerEnum
from sqlalchemy.ext.declarative import declared_attr
from project.infrastructure.models.mixins.trackable_mixin import TrackableMixin


class CalendarEntryRequestReviewStatus(IntEnum):
    inbox = 1
    verified = 2
    rejected = 3


class CalendarEntryRequestRejectionReason(IntEnum):
    duplicate = 1
    untrustworthy = 2
    illegal = 3
    irrelevant = 4


class CalendarEntryRequestGeneratedMixin(TrackableMixin):
    __tablename__ = "calendarentryrequest"
    __table_args__ = (UniqueConstraint("calendar_id", "event_id"),)

    __model_name__ = "calendar_entry_request"
    __model_name_plural__ = "calendar_entry_requests"
    __display_name__ = "Calendar entry request"
    __display_name_plural__ = "Calendar entry requests"

    @declared_attr
    def id(cls):
        return Column(Integer(), primary_key=True)

    @declared_attr
    def review_status(cls):
        return Column(IntegerEnum(CalendarEntryRequestReviewStatus), nullable=True)

    @declared_attr
    def rejection_reason(cls):
        return Column(IntegerEnum(CalendarEntryRequestRejectionReason), nullable=True)

    @declared_attr
    def calendar_id(cls):
        return Column(
            Integer(), ForeignKey("calendar.id", ondelete="CASCADE"), nullable=False
        )

    @declared_attr
    def event_id(cls):
        return Column(
            Integer(), ForeignKey("event.id", ondelete="CASCADE"), nullable=False
        )

    @declared_attr
    def calendar(cls):
        return relationship(
            "Calendar",
            foreign_keys=[cls.calendar_id],
            back_populates="entry_requests",
        )

    @declared_attr
    def event(cls):
        return relationship(
            "Event",
            foreign_keys=[cls.event_id],
            back_populates="calendar_entry_requests",
        )
