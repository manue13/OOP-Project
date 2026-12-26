"""Trips and their states (FR10).

Author: Student 1
"""

from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum

from airport_shuttle.accounts.exceptions import InvalidUserDataException, ResourceUnavailableException
from airport_shuttle.accounts.input_validator import InputValidator
from airport_shuttle.accounts.users import Driver
from airport_shuttle.accounts.vehicles import Vehicle
from airport_shuttle.scheduling.exceptions import CapacityExceededException, InvalidTripStateException
from airport_shuttle.scheduling.route import Route


class TripStatus(Enum):
    """States of a trip. SCHEDULED has no driver yet; ASSIGNED is ready to start."""

    SCHEDULED = "Scheduled"
    ASSIGNED = "Assigned"
    IN_PROGRESS = "In progress"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"

    def is_before_start(self) -> bool:
        """Seats, driver and vehicle can only change before the trip starts."""
        return self in (TripStatus.SCHEDULED, TripStatus.ASSIGNED)


class Trip(ABC):
    """One dated journey on a route.

    It refers to a vehicle and a driver that also exist without it (aggregation).
    assign_driver(), change_vehicle() and cancel() are called by ScheduleManager, which checks
    for clashes first.
    """

    def __init__(self, trip_id: str, route: Route, departure: datetime, vehicle: Vehicle) -> None:
        self._id = InputValidator.require_text(trip_id, "Trip id")
        self._route = InputValidator.require_present(route, "Route")
        self._departure = InputValidator.require_present(departure, "Departure")
        self._vehicle = InputValidator.require_present(vehicle, "Vehicle")
        self._driver: Driver | None = None
        self._status = TripStatus.SCHEDULED
        self._seats_taken = 0

    @abstractmethod
    def can_accept(self, n: int) -> bool:
        """Tells whether there is room for a new reservation of n seats. Each trip type has its own rule."""

    @abstractmethod
    def is_public(self) -> bool:
        """Tells whether passengers may find this trip in a search."""

    def assign_driver(self, driver: Driver) -> None:
        self._require_before_start("assign a driver")
        self._driver = InputValidator.require_present(driver, "Driver")
        self._status = TripStatus.ASSIGNED

    def change_vehicle(self, vehicle: Vehicle) -> None:
        self._require_before_start("change the vehicle")
        InputValidator.require_present(vehicle, "Vehicle")
        if vehicle.get_seat_capacity() < self._seats_taken:
            raise CapacityExceededException(
                f"Vehicle {vehicle.plate} has only {vehicle.get_seat_capacity()} seats, "
                f"but {self._seats_taken} are taken.")
        self._vehicle = vehicle

    def reserve_seats(self, n: int) -> None:
        """Takes n seats, or changes nothing and raises."""
        InputValidator.require_positive(n, "Number of seats")
        self._require_before_start("reserve seats")
        if not self.can_accept(n):
            raise CapacityExceededException(self._refusal_message(n))
        self._seats_taken += n

    def release_seats(self, n: int) -> None:
        """Gives n seats back. Allowed after cancellation too, so bookings can be closed afterwards."""
        InputValidator.require_positive(n, "Number of seats")
        if self._status is not TripStatus.CANCELLED:
            self._require_before_start("release seats")
        if n > self._seats_taken:
            raise InvalidUserDataException(
                f"Cannot release {n} seat(s): only {self._seats_taken} are taken.")
        self._seats_taken -= n

    def start(self) -> None:
        if self._status is not TripStatus.ASSIGNED or self._driver is None:
            raise self._invalid_state("start")
        if not self._driver.active or not self._vehicle.active:
            raise ResourceUnavailableException(
                f"Trip {self._id} cannot start because its driver or vehicle is deactivated.")
        self._status = TripStatus.IN_PROGRESS

    def complete(self) -> None:
        if self._status is not TripStatus.IN_PROGRESS:
            raise self._invalid_state("complete")
        self._status = TripStatus.COMPLETED

    def cancel(self) -> None:
        if self._status in (TripStatus.COMPLETED, TripStatus.CANCELLED):
            raise self._invalid_state("cancel")
        self._status = TripStatus.CANCELLED

    def overlaps(self, start: datetime, end: datetime) -> bool:
        """Two periods overlap when each one starts before the other ends."""
        return self._departure < end and start < self.get_arrival()

    def get_arrival(self) -> datetime:
        return self._departure + self._route.get_duration()

    def get_seats_left(self) -> int:
        return self._vehicle.get_seat_capacity() - self._seats_taken

    @property
    def id(self) -> str:
        return self._id

    @property
    def route(self) -> Route:
        return self._route

    @property
    def departure(self) -> datetime:
        return self._departure

    @property
    def vehicle(self) -> Vehicle:
        return self._vehicle

    @property
    def driver(self) -> Driver | None:
        """None until a driver is assigned."""
        return self._driver

    @property
    def status(self) -> TripStatus:
        return self._status

    @property
    def seats_taken(self) -> int:
        return self._seats_taken

    def _refusal_message(self, n: int) -> str:
        return (f"Trip {self._id} cannot accept {n} more seat(s): "
                f"{self._seats_taken} of {self._vehicle.get_seat_capacity()} are taken.")

    def _require_before_start(self, action: str) -> None:
        if not self._status.is_before_start():
            raise self._invalid_state(action)

    def _invalid_state(self, action: str) -> InvalidTripStateException:
        return InvalidTripStateException(
            f"Cannot {action}: trip {self._id} is {self._status.name}.")


class ShuttleTrip(Trip):
    """A published departure whose seats are sold one by one to different passengers."""

    def can_accept(self, n: int) -> bool:
        return 0 < n <= self.get_seats_left()

    def is_public(self) -> bool:
        return True


class PrivateTrip(Trip):
    """A whole vehicle reserved for one party. It accepts no second reservation, even with empty seats."""

    def __init__(self, trip_id: str, route: Route, departure: datetime, vehicle: Vehicle) -> None:
        super().__init__(trip_id, route, departure, vehicle)
        self._reserved = False

    def can_accept(self, n: int) -> bool:
        return not self._reserved and 0 < n <= self.vehicle.get_seat_capacity()

    def is_public(self) -> bool:
        return False

    def reserve_seats(self, n: int) -> None:
        super().reserve_seats(n)
        self._reserved = True

    def release_seats(self, n: int) -> None:
        super().release_seats(n)
        self._reserved = self.seats_taken > 0

    @property
    def reserved(self) -> bool:
        return self._reserved

    def _refusal_message(self, n: int) -> str:
        if self._reserved:
            return f"Trip {self.id} is a private transfer that is already reserved."
        return super()._refusal_message(n)
