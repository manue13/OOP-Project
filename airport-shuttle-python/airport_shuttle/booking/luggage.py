"""Bags of one booking and their extra charge (FR4).

Author: Student 2
"""

from decimal import Decimal

from airport_shuttle.accounts.input_validator import InputValidator
from airport_shuttle.booking.exceptions import BookingNotAllowedException


class Luggage:
    """The bags of one booking. A booking creates and owns its luggage (composition)."""

    FREE_BAGS_PER_PASSENGER = 1
    MAX_BAGS_PER_PASSENGER = 2
    EXTRA_BAG_PRICE = Decimal("5.00")

    def __init__(self, bag_count: int, passenger_count: int) -> None:
        InputValidator.require_positive(passenger_count, "Number of passengers")
        most = passenger_count * self.MAX_BAGS_PER_PASSENGER
        if not 0 <= bag_count <= most:
            raise BookingNotAllowedException(
                f"{passenger_count} passenger(s) can bring 0 to {most} bags.")
        self._bag_count = bag_count
        self._passenger_count = passenger_count

    @property
    def bag_count(self) -> int:
        return self._bag_count

    def extra_charge(self) -> Decimal:
        """Price of the bags above the free ones."""
        free = self._passenger_count * self.FREE_BAGS_PER_PASSENGER
        extra = max(0, self._bag_count - free)
        return extra * self.EXTRA_BAG_PRICE
