from project.domain.types import ObjectId

from .base import Command


class VerifyCalendarEntryRequestCommand(Command):
    id: ObjectId
