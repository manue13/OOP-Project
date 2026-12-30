"""Passenger screens for booking, paying and cancelling (UC4, UC5, UC6).

Author: Student 2
"""

from collections.abc import Callable
from datetime import datetime
from typing import TypeVar

from airport_shuttle.accounts.console import ConsoleInput, ConsoleMenu, InputCancelled
from airport_shuttle.accounts.exceptions import ResourceUnavailableException
from airport_shuttle.accounts.users import Passenger
from airport_shuttle.booking.booking import Booking
from airport_shuttle.booking.booking_manager import BookingManager
from airport_shuttle.booking.exceptions import InvalidPaymentException
from airport_shuttle.booking.payment import CardPayment, CashPayment, Payment
from airport_shuttle.scheduling.route import Route
from airport_shuttle.scheduling.trip_formatter import TripFormatter
from airport_shuttle.scheduling.trip_scheduler import TripScheduler

T = TypeVar("T")


class BookingMenu(ConsoleMenu):
    """Asks the questions and shows the answers. Every rule is in BookingManager."""

    def __init__(self, console: ConsoleInput, bookings: BookingManager, schedule: TripScheduler,
                 passenger: Passenger, clock: Callable[[], datetime]) -> None:
        super().__init__(console, "BOOKINGS", "Back")
        self._bookings = bookings
        self._schedule = schedule
        self._passenger = passenger
        self._clock = clock
        self.add_option("Book a shared shuttle", self._book_shared)
        self.add_option("Book a private transfer", self._book_private)
        self.add_option("My bookings", self._list_bookings)
        self.add_option("Cancel a booking", self._cancel_booking)

    # ------------------------------------------------------------ book

    def _book_shared(self) -> None:
        route = self._ask_route()
        day = self._console.ask_date("Travel date")
        trips = self._schedule.find_trips(route.id, day, None, self._clock())
        trip = self._choose("Departure", trips, TripFormatter.for_passenger)
        seats = self._console.ask_number("Number of seats")
        bags = self._console.ask_number("Number of bags")
        booking = self._bookings.create_shared_booking(
            self._passenger, trip.id, seats, bags, self._clock())
        self._pay(booking)

    def _book_private(self) -> None:
        route = self._ask_route()
        departure = datetime.combine(self._console.ask_date("Departure date"),
                                     self._console.ask_time("Departure time"))
        vehicles = self._schedule.find_free_vehicles(route.id, departure)
        vehicle = self._choose("Vehicle", vehicles, str)
        people = self._console.ask_number("Number of passengers")
        bags = self._console.ask_number("Number of bags")
        booking = self._bookings.create_private_booking(
            self._passenger, route.id, departure, vehicle, people, bags, self._clock())
        self._pay(booking)

    # ------------------------------------------------------------ pay

    def _pay(self, booking: Booking) -> None:
        """Shows the fare and takes the payment. Without a payment the seats are released."""
        self._console.show(f"  Total: EUR {booking.fare} "
                           f"(luggage: EUR {booking.luggage.extra_charge()})")
        try:
            payment = self._ask_payment(booking)
        except InputCancelled:
            self._bookings.reject_booking(booking.id)
            raise
        try:
            self._bookings.pay(booking.id, payment)
        except InvalidPaymentException:
            self._console.show("  The payment failed, so the seats were released.")
            raise
        self._console.show(f"  Booking {booking.id} is confirmed. Have a good trip!")

    def _ask_payment(self, booking: Booking) -> Payment:
        method = self._console.ask_choice("Pay by: 1 Card, 2 Cash", 1, 2)
        if method == 1:
            return self._console.ask("Card number (16 digits)",
                                     lambda answer: CardPayment(booking.fare, answer))
        return self._console.ask("Cash received by (staff name)",
                                 lambda answer: CashPayment(booking.fare, answer))

    # ------------------------------------------------------------ view and cancel

    def _list_bookings(self) -> None:
        self._console.show("--- My bookings ---")
        bookings = self._bookings.get_bookings_of(self._passenger)
        if not bookings:
            self._console.show("  You have no bookings yet.")
        for booking in bookings:
            self._console.show(self._describe(booking))

    def _cancel_booking(self) -> None:
        self._list_bookings()
        if not self._bookings.get_bookings_of(self._passenger):
            return
        booking = self._console.ask("Booking id", self._find_own_booking)
        refund = booking.refund_due(self._clock())
        if not self._console.ask_yes_no(f"You will get back EUR {refund}. Cancel the booking?"):
            self._console.show("  The booking was kept.")
            return
        refund = self._bookings.cancel_booking(booking.id, self._clock())
        self._console.show(f"  Booking {booking.id} is cancelled. Refund: EUR {refund}.")

    # ------------------------------------------------------------ helpers

    def _ask_route(self) -> Route:
        return self._choose("Route", self._schedule.get_routes(), str)

    def _choose(self, label: str, items: list[T], describe: Callable[[T], str]) -> T:
        if not items:
            raise ResourceUnavailableException(f"No {label.lower()} is available.")
        for number, item in enumerate(items, start=1):
            self._console.show(f"  {number}. {describe(item)}")
        return items[self._console.ask_choice(f"{label} number", 1, len(items)) - 1]

    def _find_own_booking(self, booking_id: str) -> Booking:
        """Another passenger's booking gives the same message as an unknown one."""
        for booking in self._bookings.get_bookings_of(self._passenger):
            if booking.id == booking_id.strip().upper():
                return booking
        raise ResourceUnavailableException("You have no booking with this id.")

    @staticmethod
    def _describe(booking: Booking) -> str:
        return (f"{booking.id}  trip {booking.trip_id}  {booking.departure:%Y-%m-%d %H:%M}  "
                f"{booking.passenger_count} passenger(s), {booking.luggage.bag_count} bag(s)  "
                f"EUR {booking.fare}  {booking.status.name}")
