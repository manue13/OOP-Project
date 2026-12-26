"""Business-rule failures of the scheduling package.

Author: Student 1
"""

from airport_shuttle.accounts.exceptions import ShuttleException


class CapacityExceededException(ShuttleException):
    """A trip cannot accept the requested number of seats."""


class ScheduleConflictException(ShuttleException):
    """A change would make the timetable inconsistent, for example two overlapping trips."""


class InvalidTripStateException(ShuttleException):
    """An action is not allowed in the current state of a trip."""
