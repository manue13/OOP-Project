"""Business-rule failures of the booking package.

Author: Student 2
"""

from airport_shuttle.accounts.exceptions import ShuttleException


class BookingNotAllowedException(ShuttleException):
    """A booking breaks a rule, for example too many seats, too many bags or too late."""


class InvalidPaymentException(ShuttleException):
    """A payment has wrong data or is refused."""


class InvalidBookingStateException(ShuttleException):
    """An action is not allowed in the current state of a booking."""
