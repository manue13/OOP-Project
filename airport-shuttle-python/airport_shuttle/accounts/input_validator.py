"""Reusable validation rules (NFR2).

Author: Student 1
"""

import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import TypeVar

from airport_shuttle.accounts.exceptions import InvalidUserDataException

T = TypeVar("T")


class InputValidator:
    """Every method returns the cleaned value or raises InvalidUserDataException with a clear message."""

    MAX_TEXT_LENGTH = 100
    MIN_PASSWORD_LENGTH = 8
    MAX_PASSWORD_LENGTH = 128
    _NAME = re.compile(r"[^\W\d_](?:[^\W\d_]|[ .'’-])*")
    _EMAIL = re.compile(
        r"[a-z0-9_%+-]+(\.[a-z0-9_%+-]+)*"
        r"@([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}"
    )
    _PHONE = re.compile(r"\+?[0-9]{7,15}")
    _PLATE = re.compile(r"[A-Z0-9]{4,10}")
    _LICENCE = re.compile(r"[A-Z0-9]{5,20}")

    @staticmethod
    def require_text(value: str | None, field_name: str) -> str:
        if value is None or not value.strip():
            raise InvalidUserDataException(f"{field_name} must not be empty.")
        text = value.strip()
        if len(text) > InputValidator.MAX_TEXT_LENGTH:
            raise InvalidUserDataException(
                f"{field_name} must have at most {InputValidator.MAX_TEXT_LENGTH} characters.")
        return text

    @staticmethod
    def require_name(value: str | None) -> str:
        name = InputValidator.require_text(value, "Name")
        if not InputValidator._NAME.fullmatch(name):
            raise InvalidUserDataException(
                "Name must start with a letter and contain only letters, spaces, dots, "
                "hyphens or apostrophes.")
        return name

    @staticmethod
    def require_email(value: str | None) -> str:
        """Emails are stored in lower case, so upper and lower case count as the same account."""
        email = InputValidator.require_text(value, "Email").lower()
        if not InputValidator._EMAIL.fullmatch(email):
            raise InvalidUserDataException("Email must look like name@example.com.")
        return email

    @staticmethod
    def require_phone(value: str | None) -> str:
        phone = re.sub(r"[ ()/-]", "", InputValidator.require_text(value, "Phone"))
        if not InputValidator._PHONE.fullmatch(phone):
            raise InvalidUserDataException(
                "Phone must have 7 to 15 digits, with an optional + in front.")
        return phone

    @staticmethod
    def require_password(value: str | None) -> str:
        low, high = InputValidator.MIN_PASSWORD_LENGTH, InputValidator.MAX_PASSWORD_LENGTH
        if (value is None or not low <= len(value) <= high
                or not any(char.isalpha() for char in value)
                or not any(char.isdigit() for char in value)):
            raise InvalidUserDataException(
                f"Password must have {low} to {high} characters, "
                "with at least one letter and one digit.")
        return value

    @staticmethod
    def require_plate(value: str | None) -> str:
        """Plates are stored without spaces or hyphens: "AA 101 TR" equals "aa-101-tr"."""
        plate = InputValidator._normalise_code(value, "Plate")
        if not InputValidator._PLATE.fullmatch(plate):
            raise InvalidUserDataException("Plate must have 4 to 10 letters or digits.")
        return plate

    @staticmethod
    def require_licence(value: str | None) -> str:
        licence = InputValidator._normalise_code(value, "Licence number")
        if not InputValidator._LICENCE.fullmatch(licence):
            raise InvalidUserDataException("Licence number must have 5 to 20 letters or digits.")
        return licence

    @staticmethod
    def require_positive(value: int, field_name: str) -> int:
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise InvalidUserDataException(f"{field_name} must be a whole number greater than zero.")
        return value

    @staticmethod
    def require_amount(value: Decimal, field_name: str) -> Decimal:
        """Money is a Decimal with two places. Floats are refused because they are not exact."""
        if not isinstance(value, Decimal) or not value.is_finite() or value < 0:
            raise InvalidUserDataException(f"{field_name} must be zero or more.")
        try:
            return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        except InvalidOperation:
            raise InvalidUserDataException(f"{field_name} is too large.") from None

    @staticmethod
    def require_present(value: T | None, field_name: str) -> T:
        if value is None:
            raise InvalidUserDataException(f"{field_name} is required.")
        return value

    @staticmethod
    def _normalise_code(value: str | None, field_name: str) -> str:
        return re.sub(r"[ -]", "", InputValidator.require_text(value, field_name)).upper()
