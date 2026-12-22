from project.domain.types import ObjectId

from .base import Command


class WithdrawCalendarEntryRequestCommand(Command):
    id: ObjectId
