"""Driver screens for trips, passenger lists and boarding (FR11, UC8).

Author: Student 2
"""

from collections.abc import Callable
from typing import TypeVar

from airport_shuttle.accounts.console import ConsoleInput, ConsoleMenu
from airport_shuttle.accounts.exceptions import ResourceUnavailableException
from airport_shuttle.accounts.users import Driver
from airport_shuttle.booking.booking import Booking, BookingStatus
from airport_shuttle.booking.booking_directory import BookingDirectory
from airport_shuttle.scheduling.trip import Trip, TripStatus
from airport_shuttle.scheduling.trip_formatter import TripFormatter
from airport_shuttle.scheduling.trip_scheduler import TripScheduler

T = TypeVar("T")


class DriverMenu(ConsoleMenu):
    """Shows a driver only their own trips. The rules are in BookingManager and Trip."""

    def __init__(self, console: ConsoleInput, bookings: BookingDirectory, schedule: TripScheduler,
                 driver: Driver) -> None:
        super().__init__(console, "DRIVER", "Log out")
        self._bookings = bookings
        self._schedule = schedule
        self._driver = driver
        self.add_option("My trips", self._list_trips)
        self.add_option("Passenger list", self._show_passengers)
        self.add_option("Mark passenger as boarded", self._mark_boarded)
        self.add_option("Mark passenger as no-show", self._mark_no_show)
        self.add_option("Start trip", self._start_trip)
        self.add_option("Complete trip", self._complete_trip)

    def _list_trips(self) -> None:
        self._console.show("--- My trips ---")
        trips = self._own_trips(*TripStatus)
        if not trips:
            self._console.show("  You have no trips.")
        for trip in trips:
            self._console.show(TripFormatter.for_administrator(trip))

    def _show_passengers(self) -> None:
        trip = self._ask_trip(*TripStatus)
        self._console.show(f"--- Passengers of trip {trip.id} ---")
        bookings = self._bookings.get_bookings_for_trip(trip.id)
        if not bookings:
            self._console.show("  Nobody has booked this trip.")
        for booking in bookings:
            self._console.show(self._describe(booking))

    def _mark_boarded(self) -> None:
        booking = self._ask_waiting_booking()
        self._bookings.mark_boarded(booking.id)
        self._console.show(f"  {booking.passenger.name} is on board.")

    def _mark_no_show(self) -> None:
        booking = self._ask_waiting_booking()
        self._bookings.mark_no_show(booking.id)
        self._console.show(f"  {booking.passenger.name} is marked as no-show.")

    def _start_trip(self) -> None:
        trip = self._ask_trip(TripStatus.ASSIGNED)
        self._bookings.start_trip(trip.id)
        self._console.show(f"  Trip {trip.id} has started.")

    def _complete_trip(self) -> None:
        trip = self._ask_trip(TripStatus.IN_PROGRESS)
        self._bookings.complete_trip(trip.id)
        self._console.show(f"  Trip {trip.id} is completed.")

    # ------------------------------------------------------------ helpers

    def _own_trips(self, *statuses: TripStatus) -> list[Trip]:
        return [trip for trip in self._schedule.get_trips()
                if trip.driver is self._driver and trip.status in statuses]

    def _ask_trip(self, *statuses: TripStatus) -> Trip:
        return self._choose("Trip", self._own_trips(*statuses), TripFormatter.for_administrator)

    def _ask_waiting_booking(self) -> Booking:
        trip = self._ask_trip(TripStatus.ASSIGNED)
        waiting = [booking for booking in self._bookings.get_bookings_for_trip(trip.id)
                   if booking.status is BookingStatus.CONFIRMED]
        return self._choose("Waiting passenger", waiting, self._describe)

    def _choose(self, label: str, items: list[T], describe: Callable[[T], str]) -> T:
        if not items:
            raise ResourceUnavailableException(f"No {label.lower()} is available.")
        for number, item in enumerate(items, start=1):
            self._console.show(f"  {number}. {describe(item)}")
        return items[self._console.ask_choice(f"{label} number", 1, len(items)) - 1]

    @staticmethod
    def _describe(booking: Booking) -> str:
        return (f"{booking.id}  {booking.passenger.name}  {booking.passenger.contact.phone}  "
                f"{booking.passenger_count} passenger(s), {booking.luggage.bag_count} bag(s)  "
                f"{booking.status.name}")
