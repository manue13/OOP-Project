"""Tests T3.1 to T3.7 of the project plan. The current time is fixed, so every run gives the same result.

Author: Student 1
"""

import unittest
from datetime import datetime, timedelta
from decimal import Decimal
from time import perf_counter

from airport_shuttle.accounts.account_service import AccountService
from airport_shuttle.accounts.fleet import Fleet
from airport_shuttle.accounts.users import Driver
from airport_shuttle.accounts.vehicles import Minibus, Minivan, Vehicle
from airport_shuttle.scheduling.exceptions import (
    CapacityExceededException,
    InvalidTripStateException,
    ScheduleConflictException,
)
from airport_shuttle.scheduling.route import Location, Route
from airport_shuttle.scheduling.schedule_manager import ScheduleManager
from airport_shuttle.scheduling.trip import Trip, TripStatus
from tests.evidence import describe, record

NOW = datetime(2027, 1, 10, 9, 0)
DAY = datetime(2027, 1, 15)
FLIGHT = DAY.replace(hour=14, minute=30)


class SchedulingTest(unittest.TestCase):

    def setUp(self) -> None:
        self.fleet = Fleet(AccountService())
        self.first_driver = self.add_driver(1)
        self.second_driver = self.add_driver(2)
        self.minivan = Minivan("AA202TR")
        self.minibus = Minibus("AA303TR")
        self.fleet.add_vehicle(self.minivan)
        self.fleet.add_vehicle(self.minibus)

        self.schedule = ScheduleManager(self.fleet)
        city = Location("CTR", "City Centre", False)
        airport = Location("APT", "Airport", True)
        to_airport = Route("R1", "City Centre to Airport", city)
        to_airport.add_stop(airport, 40, Decimal("12.00"))
        self.schedule.add_route(to_airport)
        from_airport = Route("R2", "Airport to City Centre", airport)
        from_airport.add_stop(city, 40, Decimal("12.00"))
        self.schedule.add_route(from_airport)

    def test_t3_1_reserve_the_last_seat_on_a_minivan(self) -> None:
        trip = self.publish("R1", 11, 30, self.minivan, self.first_driver)
        self.schedule.reserve_seats(trip.id, 6)
        self.schedule.reserve_seats(trip.id, 1)
        self.assertEqual(7, trip.seats_taken)
        self.assertEqual(0, trip.get_seats_left())
        record("T3.1", "Accepted; 7 of 7 taken",
               f"Accepted; {trip.seats_taken} of {trip.vehicle.get_seat_capacity()} taken")

    def test_t3_2_reserve_one_more(self) -> None:
        trip = self.publish("R1", 11, 30, self.minivan, self.first_driver)
        self.schedule.reserve_seats(trip.id, 7)
        with self.assertRaises(CapacityExceededException) as caught:
            self.schedule.reserve_seats(trip.id, 1)
        self.assertEqual(7, trip.seats_taken, "A rejected reservation must not change the seat count")
        record("T3.2", "CapacityExceededException", describe(caught.exception))

    def test_t3_3_give_a_driver_two_overlapping_trips(self) -> None:
        first = self.publish("R1", 11, 30, self.minivan, self.first_driver)
        with self.assertRaises(ScheduleConflictException) as driver_clash:
            self.publish("R2", 12, 9, self.minibus, self.first_driver)
        with self.assertRaises(ScheduleConflictException) as vehicle_clash:
            self.publish("R2", 12, 9, self.minivan, self.second_driver)
        self.assertEqual(1, len(self.schedule.get_trips()), "A rejected trip must not be stored")

        self.schedule.cancel_trip(first.id)
        self.publish("R2", 12, 9, self.minivan, self.first_driver)
        self.assertEqual(2, len(self.schedule.get_trips()), "A cancelled trip frees driver and vehicle")
        record("T3.3", "ScheduleConflictException", f"{describe(driver_clash.exception)} / vehicle: "
               f"{type(vehicle_clash.exception).__name__}")

    def test_t3_4_search_for_a_1430_flight(self) -> None:
        self.publish("R1", 13, 0, self.minibus, self.second_driver)
        self.publish("R1", 11, 51, self.minibus, self.second_driver)
        self.publish("R1", 11, 50, self.minivan, self.first_driver)
        self.publish("R1", 7, 0, self.minivan, self.first_driver)
        self.publish("R2", 15, 14, self.minivan, self.first_driver)
        self.publish("R2", 15, 15, self.minibus, self.second_driver)

        to_flight = self.schedule.find_trips("R1", DAY.date(), FLIGHT, NOW)
        after_landing = self.schedule.find_trips("R2", DAY.date(), FLIGHT, NOW)

        arrivals = [f"{trip.get_arrival():%H:%M}" for trip in to_flight]
        departures = [f"{trip.departure:%H:%M}" for trip in after_landing]
        self.assertEqual(["07:40", "12:30"], arrivals)
        self.assertEqual(["15:15"], departures)
        record("T3.4", "Only trips arriving by 12:30",
               f"Arrivals {', '.join(arrivals)}; 12:31 and 13:40 left out. "
               f"After a 14:30 landing: departure {', '.join(departures)}")

    def test_t3_5_add_a_second_booking_to_a_private_trip(self) -> None:
        trip = self.schedule.create_private_trip("R1", DAY.replace(hour=11, minute=30), self.minivan, NOW)
        self.schedule.reserve_seats(trip.id, 2)
        with self.assertRaises(CapacityExceededException) as caught:
            self.schedule.reserve_seats(trip.id, 1)
        self.assertEqual(2, trip.seats_taken)
        self.assertIs(TripStatus.SCHEDULED, trip.status, "A private trip waits for its driver")
        self.assertEqual([], self.schedule.find_trips("R1", DAY.date(), None, NOW),
                         "Private trips are not searchable")
        record("T3.5", "Rejected", f"{describe(caught.exception)} (5 seats were still empty)")

    def test_t3_6_complete_a_trip_that_has_not_started(self) -> None:
        trip = self.publish("R1", 11, 30, self.minivan, self.first_driver)
        with self.assertRaises(InvalidTripStateException) as caught:
            trip.complete()
        self.assertIs(TripStatus.ASSIGNED, trip.status)
        trip.start()
        trip.complete()
        self.assertIs(TripStatus.COMPLETED, trip.status, "Starting first makes completion valid")
        with self.assertRaises(InvalidTripStateException):
            self.schedule.cancel_trip(trip.id)
        record("T3.6", "InvalidTripStateException", describe(caught.exception))

    def test_t3_7_search_1000_trips(self) -> None:
        trips_per_day = 20
        for i in range(1_000):
            departure = DAY.replace(hour=4) + timedelta(
                days=i // trips_per_day, minutes=45 * (i % trips_per_day))
            self.schedule.publish_trip("R1", departure, self.minivan, self.first_driver, NOW)
        self.assertEqual(1_000, len(self.schedule.get_trips()))

        last_day = timedelta(days=49)
        start = perf_counter()
        found = self.schedule.find_trips("R1", (DAY + last_day).date(), FLIGHT + last_day, NOW)
        elapsed = perf_counter() - start

        self.assertEqual(11, len(found), "Departures every 45 minutes from 04:00 to 11:30")
        self.assertLess(elapsed, 1.0)
        record("T3.7", "Under 1 second", f"{elapsed * 1000:.3f} ms, {len(found)} of 1000 trips found")

    def publish(self, route_id: str, hour: int, minute: int, vehicle: Vehicle, driver: Driver) -> Trip:
        return self.schedule.publish_trip(
            route_id, DAY.replace(hour=hour, minute=minute), vehicle, driver, NOW)

    def add_driver(self, number: int) -> Driver:
        return self.fleet.add_driver("Dritan Test", f"driver{number}@example.com", "Secret123",
                                     f"069000000{number}", f"Road {number}", f"LIC1000{number}")


if __name__ == "__main__":
    unittest.main()
