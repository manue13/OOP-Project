"""Creates, pays, cancels and tracks bookings (FR4, FR6, FR7, FR11).

Author: Student 2
"""

from datetime import datetime, timedelta
from decimal import Decimal

from airport_shuttle.accounts.exceptions import ResourceUnavailableException, ShuttleException
from airport_shuttle.accounts.input_validator import InputValidator
from airport_shuttle.accounts.users import Passenger
from airport_shuttle.accounts.vehicles import Vehicle
from airport_shuttle.booking.booking import (
    Booking,
    BookingStatus,
    PrivateTransferBooking,
    SharedShuttleBooking,
)
from airport_shuttle.booking.booking_directory import BookingDirectory
from airport_shuttle.booking.exceptions import (
    BookingNotAllowedException,
    InvalidBookingStateException,
    InvalidPaymentException,
)
from airport_shuttle.booking.fare_policy import choose_fare_policy
from airport_shuttle.booking.payment import Payment
from airport_shuttle.scheduling.trip import TripStatus
from airport_shuttle.scheduling.trip_scheduler import TripScheduler


class BookingManager(BookingDirectory):
    """Keeps all bookings, and keeps the seats of the trips in step with them."""

    BOOK_UNTIL = timedelta(hours=2)
    _NOT_TRAVELLING = (BookingStatus.PENDING, BookingStatus.CANCELLED)

    def __init__(self, schedule: TripScheduler) -> None:
        self._schedule = InputValidator.require_present(schedule, "Schedule")
        self._bookings: dict[str, Booking] = {}

    # ------------------------------------------------------------ book

    def create_shared_booking(self, passenger: Passenger, trip_id: str, seat_count: int,
                              bag_count: int, now: datetime) -> Booking:
        """Reserves seats on a published departure. The booking is Pending until it is paid."""
        trip = self._schedule.find_trip(trip_id)
        if not trip.is_public():
            raise BookingNotAllowedException(f"Trip {trip.id} is a private transfer.")
        self._require_in_time(trip.departure, now)
        booking = SharedShuttleBooking(
            self._next_booking_id(), passenger, trip.id, trip.departure, seat_count, bag_count,
            trip.route.get_seat_fare(), choose_fare_policy(trip.departure))
        self._schedule.reserve_seats(trip.id, seat_count)
        self._bookings[booking.id] = booking
        return booking

    def create_private_booking(self, passenger: Passenger, route_id: str, departure: datetime,
                               vehicle: Vehicle, passenger_count: int, bag_count: int,
                               now: datetime) -> Booking:
        """Creates a private trip and reserves it. If a check fails, the vehicle is free again."""
        self._require_in_time(departure, now)
        trip = self._schedule.create_private_trip(route_id, departure, vehicle, now)
        try:
            booking = PrivateTransferBooking(
                self._next_booking_id(), passenger, trip.id, departure, passenger_count, bag_count,
                vehicle.get_private_rate(), choose_fare_policy(departure))
            self._schedule.reserve_seats(trip.id, passenger_count)
        except ShuttleException:
            self._schedule.cancel_trip(trip.id)
            raise
        self._bookings[booking.id] = booking
        return booking

    # ------------------------------------------------------------ pay

    def pay(self, booking_id: str, payment: Payment) -> None:
        """Takes the payment and confirms. If it fails, the seats are released (NFR4)."""
        booking = self._require_pending(booking_id)
        try:
            if payment.amount != booking.fare:
                raise InvalidPaymentException(f"The amount must be EUR {booking.fare}.")
            payment.process()
            booking.confirm(payment)
        except InvalidPaymentException:
            self.reject_booking(booking.id)
            raise

    def reject_booking(self, booking_id: str) -> None:
        """Ends a booking that was not paid."""
        booking = self._require_pending(booking_id)
        booking.reject()
        self._free_seats(booking)

    # ------------------------------------------------------------ cancel

    def cancel_booking(self, booking_id: str, now: datetime) -> Decimal:
        """Cancelled by the passenger. Returns the refund."""
        booking = self.find_booking(booking_id)
        booking.refund_due(now)  # raises if cancelling is not allowed, before any seat changes
        self._free_seats(booking)
        return booking.cancel(now)

    def cancel_by_operator(self, trip_id: str) -> list[Booking]:
        trip = self._schedule.find_trip(trip_id)
        if trip.status is not TripStatus.CANCELLED:
            raise BookingNotAllowedException(f"Cancel trip {trip.id} first.")
        cancelled = [booking for booking in self.get_bookings_for_trip(trip.id)
                     if booking.status in (BookingStatus.CONFIRMED, BookingStatus.BOARDED)]
        for booking in cancelled:
            booking.cancel_by_operator()
            self._schedule.release_seats(trip.id, booking.passenger_count)
        return cancelled

    # ------------------------------------------------------------ run the trip

    def mark_boarded(self, booking_id: str) -> None:
        self.find_booking(booking_id).board()

    def mark_no_show(self, booking_id: str) -> None:
        self.find_booking(booking_id).mark_no_show()

    def mark_completed(self, booking_id: str) -> None:
        self.find_booking(booking_id).complete()

    def start_trip(self, trip_id: str) -> None:
        """Starts the trip once every passenger is marked as boarded or no-show."""
        trip = self._schedule.find_trip(trip_id)
        waiting = [booking.passenger.name for booking in self.get_bookings_for_trip(trip.id)
                   if booking.status is BookingStatus.CONFIRMED]
        if waiting:
            raise InvalidBookingStateException(
                f"First mark as boarded or no-show: {', '.join(waiting)}.")
        trip.start()

    def complete_trip(self, trip_id: str) -> None:
        """Completes the trip and the bookings of everyone who boarded."""
        trip = self._schedule.find_trip(trip_id)
        trip.complete()
        for booking in self.get_bookings_for_trip(trip.id):
            if booking.status is BookingStatus.BOARDED:
                self.mark_completed(booking.id)

    # ------------------------------------------------------------ find

    def find_booking(self, booking_id: str) -> Booking:
        clean_id = InputValidator.require_text(booking_id, "Booking id").upper()
        if clean_id not in self._bookings:
            raise ResourceUnavailableException(f"No booking has the id {clean_id}.")
        return self._bookings[clean_id]

    def get_bookings(self) -> list[Booking]:
        return list(self._bookings.values())

    def get_bookings_of(self, passenger: Passenger) -> list[Booking]:
        return [booking for booking in self._bookings.values() if booking.passenger is passenger]

    def get_bookings_for_trip(self, trip_id: str) -> list[Booking]:
        trip = self._schedule.find_trip(trip_id)
        return [booking for booking in self._bookings.values()
                if booking.trip_id == trip.id and booking.status not in self._NOT_TRAVELLING]

    # ------------------------------------------------------------ helpers

    def _free_seats(self, booking: Booking) -> None:
        """Gives the seats back. A private trip is cancelled too, or its vehicle stays blocked."""
        self._schedule.release_seats(booking.trip_id, booking.passenger_count)
        if not self._schedule.find_trip(booking.trip_id).is_public():
            self._schedule.cancel_trip(booking.trip_id)

    def _require_pending(self, booking_id: str) -> Booking:
        booking = self.find_booking(booking_id)
        if booking.status is not BookingStatus.PENDING:
            raise InvalidBookingStateException(
                f"Booking {booking.id} is {booking.status.name}, so it cannot be paid.")
        return booking

    def _require_in_time(self, departure: datetime, now: datetime) -> None:
        if departure - now < self.BOOK_UNTIL:
            raise BookingNotAllowedException(
                "A ride must be booked at least 2 hours before departure.")

    def _next_booking_id(self) -> str:
        """Bookings are never deleted, so the count gives an unused number."""
        return f"B{len(self._bookings) + 1:04d}"
