"""Search screen for passengers (FR9).

Author: Student 1
"""

from collections.abc import Callable
from datetime import date, datetime

from airport_shuttle.accounts.console import ConsoleInput
from airport_shuttle.scheduling.schedule_manager import ScheduleManager
from airport_shuttle.scheduling.trip_formatter import TripFormatter


class TripSearchMenu:
    """Searches departures by route, date and flight time."""

    def __init__(self, console: ConsoleInput, schedule: ScheduleManager,
                 clock: Callable[[], datetime]) -> None:
        self._console = console
        self._schedule = schedule
        self._clock = clock

    def search(self) -> None:
        self._console.show("--- Search departures ---")
        for route in self._schedule.get_routes():
            self._console.show(str(route))
        route = self._console.ask("Route id", self._schedule.find_route)
        day = self._console.ask_date("Travel date")
        flight = self._ask_flight("Take-off" if route.is_to_airport() else "Landing", day)
        found = self._schedule.find_trips(route.id, day, flight, self._clock())
        if not found:
            self._console.show("  No departure matches. Try another date or a private transfer.")
        for trip in found:
            self._console.show(TripFormatter.for_passenger(trip))

    def _ask_flight(self, event: str, travel_date: date) -> datetime | None:
        """A flight just after midnight belongs to the day after the ride, so its date is asked too."""
        flight_time = self._console.ask(
            f"{event} time (HH:MM, or Enter to see all)",
            lambda answer: ConsoleInput.parse_time(answer) if answer.strip() else None)
        if flight_time is None:
            return None
        flight_date = self._console.ask_or_keep(
            f"{event} date", travel_date.isoformat(),
            lambda answer: ConsoleInput.parse_date(answer).isoformat())
        return datetime.combine(date.fromisoformat(flight_date), flight_time)
