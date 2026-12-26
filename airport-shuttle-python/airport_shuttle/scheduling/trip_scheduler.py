"""The contract between scheduling and the rest of the system (integration plan, section I).

Author: Student 1
"""

from abc import ABC, abstractmethod
from datetime import date, datetime

from airport_shuttle.accounts.vehicles import Vehicle
from airport_shuttle.scheduling.route import Route
from airport_shuttle.scheduling.trip import PrivateTrip, Trip


class TripScheduler(ABC):
    """What the booking and app packages may ask of the schedule."""

    @abstractmethod
    def get_routes(self) -> list[Route]:
        """All routes."""

    @abstractmethod
    def get_trips(self) -> list[Trip]:
        """All trips, earliest first."""

    @abstractmethod
    def find_trip(self, trip_id: str) -> Trip:
        """One trip by id."""

    @abstractmethod
    def find_trips(self, route_id: str, day: date, flight_time: datetime | None,
                   now: datetime) -> list[Trip]:
        """Published departures of a route on one date that have not left yet, earliest first.

        flight_time is the take-off or landing time, or None to list every departure of the day.
        now is passed in so that results can be repeated in tests.
        """

    @abstractmethod
    def find_free_vehicles(self, route_id: str, departure: datetime) -> list[Vehicle]:
        """Active vehicles without another trip during that journey."""

    @abstractmethod
    def create_private_trip(self, route_id: str, departure: datetime, vehicle: Vehicle,
                            now: datetime) -> PrivateTrip:
        """Creates a private trip without a driver. An administrator assigns the driver later.

        If the payment then fails, the caller must also cancel the trip so the vehicle is free again.
        """

    @abstractmethod
    def reserve_seats(self, trip_id: str, seats: int) -> None:
        """Takes seats on a trip."""

    @abstractmethod
    def release_seats(self, trip_id: str, seats: int) -> None:
        """Gives seats back."""

    @abstractmethod
    def cancel_trip(self, trip_id: str) -> Trip:
        """Changes the trip only. The caller then cancels its bookings and notifies the passengers."""
