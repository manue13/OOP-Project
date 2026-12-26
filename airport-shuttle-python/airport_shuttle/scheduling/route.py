"""Places, stops and routes (FR8).

Author: Student 1
"""

from datetime import timedelta
from decimal import Decimal

from airport_shuttle.accounts.exceptions import InvalidUserDataException
from airport_shuttle.accounts.input_validator import InputValidator
from airport_shuttle.scheduling.exceptions import ScheduleConflictException


class Location:
    """A place where the shuttle stops. Two locations are equal when their codes are equal."""

    def __init__(self, code: str, name: str, is_airport: bool) -> None:
        self._code = InputValidator.require_text(code, "Location code").upper()
        self._name = InputValidator.require_text(name, "Location name")
        self._is_airport = is_airport

    @property
    def code(self) -> str:
        return self._code

    @property
    def name(self) -> str:
        return self._name

    @property
    def is_airport(self) -> bool:
        return self._is_airport

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Location) and self._code == other._code

    def __hash__(self) -> int:
        return hash(self._code)

    def __str__(self) -> str:
        return self._name


class RouteStop:
    """One stop of a route. Only Route creates stops, and they do not exist without it (composition)."""

    def __init__(self, location: Location, minutes_from_start: int, seat_fare: Decimal) -> None:
        self._location = InputValidator.require_present(location, "Location")
        if minutes_from_start < 0:
            raise InvalidUserDataException("Minutes from start must be zero or more.")
        self._minutes_from_start = minutes_from_start
        self._seat_fare = InputValidator.require_amount(seat_fare, "Seat fare")

    @property
    def location(self) -> Location:
        return self._location

    @property
    def minutes_from_start(self) -> int:
        return self._minutes_from_start

    @property
    def seat_fare(self) -> Decimal:
        """Standard price of one seat from the first stop to this stop."""
        return self._seat_fare

    @seat_fare.setter
    def seat_fare(self, value: Decimal) -> None:
        self._seat_fare = InputValidator.require_amount(value, "Seat fare")

    def __str__(self) -> str:
        return f"{self._location} (+{self._minutes_from_start} min, EUR {self._seat_fare})"


class Route:
    """An ordered list of stops with travel times and seat fares.

    The stops are fixed once the route is in the schedule, because a new travel time would change
    the arrival time of departures whose clash checks have already passed.
    """

    def __init__(self, route_id: str, name: str, start: Location) -> None:
        self._id = InputValidator.require_text(route_id, "Route id").upper()
        self._name = InputValidator.require_text(name, "Route name")
        self._stops = [RouteStop(start, 0, Decimal("0"))]
        self._locked = False

    def add_stop(self, location: Location, minutes_from_start: int, seat_fare: Decimal) -> None:
        if self._locked:
            raise ScheduleConflictException(f"The stops of route {self._id} can no longer be changed.")
        stop = RouteStop(location, minutes_from_start, seat_fare)
        if any(existing.location == location for existing in self._stops):
            raise InvalidUserDataException(f"{location} is already a stop of this route.")
        if minutes_from_start <= self._stops[-1].minutes_from_start:
            raise InvalidUserDataException("Each stop must be later than the stop before it.")
        self._stops.append(stop)

    def lock(self) -> None:
        """Checks that the route is complete and fixes its stops. Called when it joins the schedule."""
        if len(self._stops) < 2:
            raise InvalidUserDataException("A route needs at least two stops.")
        if self.is_to_airport() == self.is_from_airport():
            raise InvalidUserDataException("A route must either start or end at an airport.")
        self._locked = True

    def change_seat_fare(self, location_code: str, seat_fare: Decimal) -> None:
        code = location_code.strip().upper()
        for stop in self._stops[1:]:
            if stop.location.code == code:
                stop.seat_fare = seat_fare
                return
        raise InvalidUserDataException(f"This route has no later stop with the code {code}.")

    def get_duration(self) -> timedelta:
        """Travel time from the first stop to the last."""
        return timedelta(minutes=self._stops[-1].minutes_from_start)

    def get_seat_fare(self) -> Decimal:
        """Standard price of one seat for the whole route."""
        return self._stops[-1].seat_fare

    def is_to_airport(self) -> bool:
        return self._stops[-1].location.is_airport

    def is_from_airport(self) -> bool:
        return self._stops[0].location.is_airport

    @property
    def id(self) -> str:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        self._name = InputValidator.require_text(value, "Route name")

    @property
    def stops(self) -> tuple[RouteStop, ...]:
        return tuple(self._stops)

    def __str__(self) -> str:
        return f"{self._id}  {self._name}: {' > '.join(str(stop) for stop in self._stops)}"
