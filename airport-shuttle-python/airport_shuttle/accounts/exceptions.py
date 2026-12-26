"""Business-rule failures of the accounts package.

Author: Student 1
"""


class ShuttleException(Exception):
    """Shared base of every business-rule failure.

    Menus catch this one type, show the message and keep running (NFR2).
    """


class InvalidUserDataException(ShuttleException):
    """Entered data is malformed, missing or duplicated."""


class AuthenticationException(ShuttleException):
    """A login attempt is refused."""


class ResourceUnavailableException(ShuttleException):
    """A driver, vehicle, route or trip does not exist or is not active."""
