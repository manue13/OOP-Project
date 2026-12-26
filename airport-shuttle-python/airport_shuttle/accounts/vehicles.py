"""Vehicles of the fleet.

Author: Student 1
"""

from abc import ABC, abstractmethod
from decimal import Decimal

from airport_shuttle.accounts.input_validator import InputValidator


class Vehicle(ABC):
    """Capacity and private rate depend on the type, so subclasses supply them."""

    def __init__(self, plate: str) -> None:
        self._plate = InputValidator.require_plate(plate)
        self._active = True

    @abstractmethod
    def get_seat_capacity(self) -> int:
        """Number of passenger seats, without the driver's seat."""

    @abstractmethod
    def get_private_rate(self) -> Decimal:
        """Price in euro for reserving the whole vehicle for one private transfer."""

    def deactivate(self) -> None:
        self._active = False

    def reactivate(self) -> None:
        self._active = True

    @property
    def plate(self) -> str:
        return self._plate

    @plate.setter
    def plate(self, value: str) -> None:
        self._plate = InputValidator.require_plate(value)

    @property
    def active(self) -> bool:
        return self._active

    def __str__(self) -> str:
        return (f"{self._plate}  {type(self).__name__}, {self.get_seat_capacity()} seats, "
                f"private rate EUR {self.get_private_rate()}{'' if self._active else '  [INACTIVE]'}")


class Sedan(Vehicle):
    """A sedan with 3 passenger seats."""

    def get_seat_capacity(self) -> int:
        return 3

    def get_private_rate(self) -> Decimal:
        return Decimal("30.00")


class Minivan(Vehicle):
    """A minivan with 7 passenger seats."""

    def get_seat_capacity(self) -> int:
        return 7

    def get_private_rate(self) -> Decimal:
        return Decimal("45.00")


class Minibus(Vehicle):
    """A minibus with 16 passenger seats."""

    def get_seat_capacity(self) -> int:
        return 16

    def get_private_rate(self) -> Decimal:
        return Decimal("80.00")
