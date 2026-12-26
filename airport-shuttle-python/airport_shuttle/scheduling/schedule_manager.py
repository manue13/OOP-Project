"""Routes, trips, search and clash checks (FR8, FR9, FR10).

Author: Student 1
"""

from datetime import date, datetime, timedelta
from decimal import Decimal

from airport_shuttle.accounts.exceptions import InvalidUserDataException, ResourceUnavailableException
from airport_shuttle.accounts.fleet import FleetDirectory
from airport_shuttle.accounts.input_validator import InputValidator
from airport_shuttle.accounts.users import Driver
from airport_shuttle.accounts.vehicles import Vehicle
from airport_shuttle.scheduling.exceptions import ScheduleConflictException
from airport_shuttle.scheduling.route import Route
from airport_shuttle.scheduling.trip import PrivateTrip, ShuttleTrip, Trip, TripStatus
from airport_shuttle.scheduling.trip_scheduler import TripScheduler


class ScheduleManager(TripScheduler):
    """The only class that sees all trips, so every clash check is made here."""

    BEFORE_TAKE_OFF = timedelta(hours=2)
    AFTER_LANDING = timedelta(minutes=45)

    def __init__(self, fleet: FleetDirectory) -> None:
        self._fleet = InputValidator.require_present(fleet, "Fleet")
        self._routes: dict[str, Route] = {}
        self._trips: dict[str, Trip] = {}

    # ------------------------------------------------------------ routes

    def add_route(self, route: Route) -> None:
        InputValidator.require_present(route, "Route")
        self.require_unused_route_id(route.id)
        route.lock()
        self._routes[route.id] = route

    def rename_route(self, route_id: str, name: str) -> None:
        self.find_route(route_id).name = name

    def change_seat_fare(self, route_id: str, location_code: str, seat_fare: Decimal) -> None:
        self.find_route(route_id).change_seat_fare(location_code, seat_fare)

    def remove_route(self, route_id: str) -> None:
        route = self.find_route(route_id)
        if any(trip.route is route for trip in self._trips.values()):
            raise ScheduleConflictException(f"Route {route.id} has trips and cannot be removed.")
        del self._routes[route.id]

    def require_unused_route_id(self, route_id: str) -> str:
        clean_id = InputValidator.require_text(route_id, "Route id").upper()
        if clean_id in self._routes:
            raise InvalidUserDataException(f"Route {clean_id} already exists.")
        return clean_id

    def find_route(self, route_id: str) -> Route:
        clean_id = InputValidator.require_text(route_id, "Route id").upper()
        if clean_id not in self._routes:
            raise ResourceUnavailableException(f"No route has the id {clean_id}.")
        return self._routes[clean_id]

    def get_routes(self) -> list[Route]:
        return list(self._routes.values())

    # ------------------------------------------------------------ trips

    def publish_trip(self, route_id: str, departure: datetime, vehicle: Vehicle, driver: Driver,
                     now: datetime) -> ShuttleTrip:
        """Publishes a shared departure with its vehicle and driver (UC7)."""
        self.require_future(departure, now)
        trip = ShuttleTrip(self._next_trip_id(), self.find_route(route_id), departure, vehicle)
        self._require_vehicle_free(vehicle, trip)
        self._require_driver_free(driver, trip)
        trip.assign_driver(driver)
        self._trips[trip.id] = trip
        return trip

    def create_private_trip(self, route_id: str, departure: datetime, vehicle: Vehicle,
                            now: datetime) -> PrivateTrip:
        self.require_future(departure, now)
        trip = PrivateTrip(self._next_trip_id(), self.find_route(route_id), departure, vehicle)
        self._require_vehicle_free(vehicle, trip)
        self._trips[trip.id] = trip
        return trip

    def assign_driver(self, trip_id: str, driver: Driver) -> None:
        """Gives a trip its first driver or replaces the current one."""
        trip = self.find_trip(trip_id)
        self._require_driver_free(driver, trip)
        trip.assign_driver(driver)

    def change_vehicle(self, trip_id: str, vehicle: Vehicle) -> None:
        trip = self.find_trip(trip_id)
        self._require_vehicle_free(vehicle, trip)
        trip.change_vehicle(vehicle)

    def cancel_trip(self, trip_id: str) -> Trip:
        trip = self.find_trip(trip_id)
        trip.cancel()
        return trip

    def reserve_seats(self, trip_id: str, seats: int) -> None:
        self.find_trip(trip_id).reserve_seats(seats)

    def release_seats(self, trip_id: str, seats: int) -> None:
        self.find_trip(trip_id).release_seats(seats)

    def find_trip(self, trip_id: str) -> Trip:
        clean_id = InputValidator.require_text(trip_id, "Trip id").upper()
        if clean_id not in self._trips:
            raise ResourceUnavailableException(f"No trip has the id {clean_id}.")
        return self._trips[clean_id]

    def get_trips(self) -> list[Trip]:
        return sorted(self._trips.values(), key=lambda trip: trip.departure)

    # ------------------------------------------------------------ search

    def find_trips(self, route_id: str, day: date, flight_time: datetime | None,
                   now: datetime) -> list[Trip]:
        route = self.find_route(route_id)
        found = [trip for trip in self._trips.values()
                 if trip.is_public()
                 and trip.route is route
                 and trip.status.is_before_start()
                 and trip.departure.date() == day
                 and trip.departure > now
                 and self._suits_flight(trip, flight_time)]
        return sorted(found, key=lambda trip: trip.departure)

    @staticmethod
    def _suits_flight(trip: Trip, flight_time: datetime | None) -> bool:
        if flight_time is None:
            return True
        if trip.route.is_to_airport():
            return trip.get_arrival() <= flight_time - ScheduleManager.BEFORE_TAKE_OFF
        return trip.departure >= flight_time + ScheduleManager.AFTER_LANDING

    # ------------------------------------------------------------ clash checks

    def find_free_vehicles(self, route_id: str, departure: datetime) -> list[Vehicle]:
        end = departure + self.find_route(route_id).get_duration()
        busy = [trip.vehicle for trip in self._trips_during(departure, end)]
        return [vehicle for vehicle in self._fleet.get_active_vehicles() if vehicle not in busy]

    def find_free_drivers(self, route_id: str, departure: datetime) -> list[Driver]:
        end = departure + self.find_route(route_id).get_duration()
        busy = [trip.driver for trip in self._trips_during(departure, end)]
        return [driver for driver in self._fleet.get_active_drivers() if driver not in busy]

    @staticmethod
    def require_future(departure: datetime, now: datetime) -> None:
        InputValidator.require_present(departure, "Departure")
        if departure <= now:
            raise InvalidUserDataException("The departure must be in the future.")

    def _trips_during(self, start: datetime, end: datetime) -> list[Trip]:
        return [trip for trip in self._trips.values()
                if trip.status is not TripStatus.CANCELLED and trip.overlaps(start, end)]

    def _require_vehicle_free(self, vehicle: Vehicle, planned: Trip) -> None:
        InputValidator.require_present(vehicle, "Vehicle")
        if vehicle not in self._fleet.get_active_vehicles():
            raise ResourceUnavailableException(f"Vehicle {vehicle.plate} is not active in the fleet.")
        for trip in self._trips_during(planned.departure, planned.get_arrival()):
            if trip is not planned and trip.vehicle is vehicle:
                raise ScheduleConflictException(f"Vehicle {vehicle.plate} is already used by "
                                            f"{self._describe_period(trip)}.")

    def _require_driver_free(self, driver: Driver, planned: Trip) -> None:
        InputValidator.require_present(driver, "Driver")
        if driver not in self._fleet.get_active_drivers():
            raise ResourceUnavailableException(f"Driver {driver.name} is not active in the fleet.")
        for trip in self._trips_during(planned.departure, planned.get_arrival()):
            if trip is not planned and trip.driver is driver:
                raise ScheduleConflictException(f"Driver {driver.name} already drives "
                                            f"{self._describe_period(trip)}.")

    @staticmethod
    def _describe_period(trip: Trip) -> str:
        return f"trip {trip.id} from {trip.departure:%Y-%m-%d %H:%M} to {trip.get_arrival():%Y-%m-%d %H:%M}"

    def _next_trip_id(self) -> str:
        """Trips are never deleted, so the count gives an unused number."""
        return f"T{len(self._trips) + 1:04d}"
