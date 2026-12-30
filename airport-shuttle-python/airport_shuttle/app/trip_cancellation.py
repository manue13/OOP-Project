"""Cancelling a whole trip: trip, refunds and messages (FR12, UC9).

Author: Student 2
"""

from airport_shuttle.app.notifier import Notifier
from airport_shuttle.booking.booking import Booking
from airport_shuttle.booking.booking_directory import BookingDirectory
from airport_shuttle.scheduling.trip_scheduler import TripScheduler


class TripCancellation:
    """Runs the three steps in the order of the integration plan."""

    def __init__(self, schedule: TripScheduler, bookings: BookingDirectory,
                 notifier: Notifier) -> None:
        self._schedule = schedule
        self._bookings = bookings
        self._notifier = notifier

    def cancel(self, trip_id: str) -> list[Booking]:
        """Returns the bookings that were refunded."""
        trip = self._schedule.cancel_trip(trip_id)
        cancelled = self._bookings.cancel_by_operator(trip.id)
        for booking in cancelled:
            self._notifier.send(
                booking.passenger,
                f"Your trip on {trip.departure:%Y-%m-%d at %H:%M} was cancelled. "
                f"Booking {booking.id}: EUR {booking.payment.refunded_amount} is refunded.")
        return cancelled
