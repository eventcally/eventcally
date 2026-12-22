from enum import IntEnum


class CalendarEntryRequestReviewStatus(IntEnum):
    inbox = 1
    verified = 2
    rejected = 3
