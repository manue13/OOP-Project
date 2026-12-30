"""Standard and peak fares (FR5).

Author: Student 2
"""

from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal

from airport_shuttle.accounts.input_validator import InputValidator


class FarePolicy(ABC):
    """Turns the base fare of the seats into the fare to pay. Luggage is not included."""

    @abstractmethod
    def apply(self, base_fare: Decimal) -> Decimal:
        """Returns the fare, rounded to 2 decimals (NFR3)."""


class StandardFare(FarePolicy):
    """The base fare without a change."""

    def apply(self, base_fare: Decimal) -> Decimal:
        return InputValidator.require_amount(base_fare, "Fare")


class PeakHourFare(FarePolicy):
    """The base fare plus 20%, for departures 06:00-08:59 and 16:00-18:59."""

    PEAK_HOURS = (6, 7, 8, 16, 17, 18)

    def __init__(self, multiplier: Decimal = Decimal("1.20")) -> None:
        self._multiplier = multiplier

    @property
    def multiplier(self) -> Decimal:
        return self._multiplier

    def apply(self, base_fare: Decimal) -> Decimal:
        return InputValidator.require_amount(base_fare * self._multiplier, "Fare")


def choose_fare_policy(departure: datetime) -> FarePolicy:
    """The only place that decides which policy a departure gets."""
    if departure.hour in PeakHourFare.PEAK_HOURS:
        return PeakHourFare()
    return StandardFare()
