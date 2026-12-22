from project.domain.types import ObjectId

from .base import CommandResult, CommandWithResult


class RequestCalendarEntryCommandResult(CommandResult):
    id: ObjectId


class RequestCalendarEntryCommand(CommandWithResult[RequestCalendarEntryCommandResult]):
    calendar_id: ObjectId
    event_id: ObjectId
