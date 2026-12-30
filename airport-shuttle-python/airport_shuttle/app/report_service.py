"""Revenue and occupancy reports (FR12, UC9).

Author: Student 2
"""

from decimal import Decimal

from airport_shuttle.booking.booking import BookingStatus
from airport_shuttle.booking.booking_directory import BookingDirectory
from airport_shuttle.scheduling.trip import Trip, TripStatus
from airport_shuttle.scheduling.trip_scheduler import TripScheduler


class ReportService:
    """Only reads the other services and changes nothing."""

    def __init__(self, bookings: BookingDirectory, schedule: TripScheduler) -> None:
        self._bookings = bookings
        self._schedule = schedule

    def revenue_report(self) -> Decimal:
        """Total fare of the completed bookings."""
        return sum((booking.fare for booking in self._bookings.get_bookings()
                    if booking.status is BookingStatus.COMPLETED), Decimal("0.00"))

    def occupancy_report(self) -> list[tuple[Trip, int]]:
        """Every trip that is not cancelled, with the percentage of its seats that is taken."""
        return [(trip, round(100 * trip.seats_taken / trip.vehicle.get_seat_capacity()))
                for trip in self._schedule.get_trips() if trip.status is not TripStatus.CANCELLED]
