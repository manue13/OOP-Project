"""Administrator screens for routes and trips (FR8, FR10, UC7).

Cancelling a trip is not offered here. It also refunds bookings and notifies passengers, so the
action belongs to Student 2's application menu, which calls TripScheduler.cancel_trip().

Author: Student 1
"""

from collections.abc import Callable
from datetime import datetime
from typing import TypeVar

from airport_shuttle.accounts.console import ConsoleInput, ConsoleMenu
from airport_shuttle.accounts.exceptions import InvalidUserDataException, ResourceUnavailableException
from airport_shuttle.accounts.input_validator import InputValidator
from airport_shuttle.scheduling.route import Location, Route
from airport_shuttle.scheduling.schedule_manager import ScheduleManager
from airport_shuttle.scheduling.trip import Trip
from airport_shuttle.scheduling.trip_formatter import TripFormatter

T = TypeVar("T")


class ScheduleMenu(ConsoleMenu):
    """Manages routes and publishes departures."""

    def __init__(self, console: ConsoleInput, schedule: ScheduleManager,
                 clock: Callable[[], datetime]) -> None:
        super().__init__(console, "SCHEDULE", "Back")
        self._schedule = schedule
        self._clock = clock
        self.add_option("List routes", self._list_routes)
        self.add_option("Add route", self._add_route)
        self.add_option("Edit route name or fare", self._edit_route)
        self.add_option("Remove unused route", self._remove_route)
        self.add_option("List trips", self._list_trips)
        self.add_option("Publish shuttle departure", self._publish_trip)
        self.add_option("Create private transfer", self._create_private_trip)
        self.add_option("Assign or change driver", self._assign_driver)
        self.add_option("Change vehicle", self._change_vehicle)

    def _list_routes(self) -> None:
        self._console.show("--- Routes ---")
        for route in self._schedule.get_routes():
            self._console.show(str(route))

    def _add_route(self) -> None:
        route_id = self._console.ask("Route id, for example R3",
                                     self._schedule.require_unused_route_id)
        name = self._ask_text("Route name")
        route = Route(route_id, name, self._ask_location("First stop"))
        while True:
            self._add_stop(route)
            if not self._console.ask_yes_no("Add another stop?"):
                break
        self._schedule.add_route(route)
        self._console.show(f"  Route added: {route}")

    def _add_stop(self, route: Route) -> None:
        location = self._ask_location("Next stop")
        minutes = self._console.ask_number("Minutes from the first stop")
        fare = self._console.ask_amount("Seat fare from the first stop in EUR")
        try:
            route.add_stop(location, minutes, fare)
        except InvalidUserDataException as error:
            self._console.show(f"  ! {error} This stop was not added.")

    def _ask_location(self, label: str) -> Location:
        """Reuses a stop that another route already has, so one code never gets two names."""
        code = self._ask_text(f"{label} code, for example CTR").upper()
        for route in self._schedule.get_routes():
            for stop in route.stops:
                if stop.location.code == code:
                    return stop.location
        name = self._ask_text(f"{label} name")
        return Location(code, name, self._console.ask_yes_no("Is it an airport?"))

    def _edit_route(self) -> None:
        route = self._ask_route()
        name = self._console.ask_or_keep(
            "Route name", route.name,
            lambda answer: InputValidator.require_text(answer, "Route name"))
        self._schedule.rename_route(route.id, name)
        if self._console.ask_yes_no("Change the fare to a stop?"):
            code = self._ask_text("Stop code")
            fare = self._console.ask_amount("New seat fare in EUR")
            self._schedule.change_seat_fare(route.id, code, fare)
        self._console.show(f"  Route saved: {route}")

    def _remove_route(self) -> None:
        route = self._ask_route()
        self._schedule.remove_route(route.id)
        self._console.show(f"  Route {route.id} removed.")

    def _list_trips(self) -> None:
        self._console.show("--- Trips ---")
        for trip in self._schedule.get_trips():
            self._console.show(TripFormatter.for_administrator(trip))

    def _publish_trip(self) -> None:
        route = self._ask_route()
        departure = self._ask_departure()
        vehicle = self._choose("Vehicle", self._schedule.find_free_vehicles(route.id, departure))
        driver = self._choose("Driver", self._schedule.find_free_drivers(route.id, departure))
        trip = self._schedule.publish_trip(route.id, departure, vehicle, driver, self._clock())
        self._console.show(f"  Published: {TripFormatter.for_administrator(trip)}")

    def _create_private_trip(self) -> None:
        route = self._ask_route()
        departure = self._ask_departure()
        vehicle = self._choose("Vehicle", self._schedule.find_free_vehicles(route.id, departure))
        trip = self._schedule.create_private_trip(route.id, departure, vehicle, self._clock())
        self._console.show(f"  Created: {TripFormatter.for_administrator(trip)}")

    def _assign_driver(self) -> None:
        trip = self._ask_trip()
        free = self._schedule.find_free_drivers(trip.route.id, trip.departure)
        self._schedule.assign_driver(trip.id, self._choose("Driver", free))
        self._console.show(f"  Saved: {TripFormatter.for_administrator(trip)}")

    def _change_vehicle(self) -> None:
        trip = self._ask_trip()
        free = self._schedule.find_free_vehicles(trip.route.id, trip.departure)
        self._schedule.change_vehicle(trip.id, self._choose("Vehicle", free))
        self._console.show(f"  Saved: {TripFormatter.for_administrator(trip)}")

    def _ask_text(self, question: str) -> str:
        return self._console.ask(question,
                                 lambda answer: InputValidator.require_text(answer, "This value"))

    def _ask_route(self) -> Route:
        self._list_routes()
        return self._console.ask("Route id", self._schedule.find_route)

    def _ask_trip(self) -> Trip:
        self._list_trips()
        return self._console.ask("Trip id", self._schedule.find_trip)

    def _ask_departure(self) -> datetime:
        departure = datetime.combine(self._console.ask_date("Departure date"),
                                     self._console.ask_time("Departure time"))
        self._schedule.require_future(departure, self._clock())
        return departure

    def _choose(self, label: str, free: list[T]) -> T:
        """Only free resources are listed, so the administrator sees a clash before choosing."""
        if not free:
            raise ResourceUnavailableException(f"No free {label.lower()} at that time.")
        self._console.show("Free at that time:")
        for number, item in enumerate(free, start=1):
            self._console.show(f"  {number}. {item}")
        return free[self._console.ask_choice(f"{label} number", 1, len(free)) - 1]
