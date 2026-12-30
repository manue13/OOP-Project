"""The contract between booking and the rest of the system (integration plan, section I).

Author: Student 2
"""

from abc import ABC, abstractmethod

from airport_shuttle.booking.booking import Booking


class BookingDirectory(ABC):
    """What the app package may ask about bookings while a trip runs or is cancelled."""

    @abstractmethod
    def get_bookings(self) -> list[Booking]:
        """All bookings, oldest first."""

    @abstractmethod
    def get_bookings_for_trip(self, trip_id: str) -> list[Booking]:
        """The paid bookings of one trip. Pending and cancelled ones are left out."""

    @abstractmethod
    def mark_boarded(self, booking_id: str) -> None:
        """The passenger is in the vehicle."""

    @abstractmethod
    def mark_no_show(self, booking_id: str) -> None:
        """The passenger did not come."""

    @abstractmethod
    def mark_completed(self, booking_id: str) -> None:
        """The journey has ended."""

    @abstractmethod
    def start_trip(self, trip_id: str) -> None:
        """Starts a trip whose passengers are all marked as boarded or no-show."""

    @abstractmethod
    def complete_trip(self, trip_id: str) -> None:
        """Completes a trip together with its boarded bookings."""

    @abstractmethod
    def cancel_by_operator(self, trip_id: str) -> list[Booking]:
        """Refunds every booking of a cancelled trip in full and returns these bookings."""
