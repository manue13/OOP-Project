"""End-to-end tests E1 to E3 of the project plan.

Author: Student 2
"""

import unittest
from datetime import datetime
from decimal import Decimal

from airport_shuttle.accounts.account_service import AccountService
from airport_shuttle.accounts.data_seeder import DataSeeder
from airport_shuttle.accounts.fleet import Fleet
from airport_shuttle.app.report_service import ReportService
from airport_shuttle.booking.booking import Booking, BookingStatus
from airport_shuttle.booking.booking_manager import BookingManager
from airport_shuttle.booking.payment import CardPayment
from airport_shuttle.scheduling.schedule_manager import ScheduleManager
from airport_shuttle.scheduling.trip import TripStatus
from tests.evidence import record

NOW = datetime(2027, 1, 10, 9, 0)
DAY = datetime(2027, 1, 12)


class EndToEndTest(unittest.TestCase):

    def setUp(self) -> None:
        """All services together with the demo data, as ConsoleApp creates them."""
        self.accounts = AccountService()
        self.fleet = Fleet(self.accounts)
        self.schedule = ScheduleManager(self.fleet)
        self.manager = BookingManager(self.schedule)
        self.reports = ReportService(self.manager, self.schedule)
        DataSeeder.seed(self.accounts, self.fleet, self.schedule, NOW)

    def test_e1_from_registration_to_revenue(self) -> None:
        self.accounts.register("Sara Test", "sara@example.com", "Secret123", "0690000008", "Road 8")
        sara = self.accounts.login("sara@example.com", "Secret123")
        flight = DAY.replace(hour=14, minute=30)
        trip = self.schedule.find_trips("R1", DAY.date(), flight, NOW)[-1]
        self.assertEqual(DAY.replace(hour=11, minute=30), trip.departure)

        booking = self.manager.create_shared_booking(sara, trip.id, 2, 3, NOW)
        self.pay(booking)
        self.manager.mark_boarded(booking.id)
        self.manager.start_trip(trip.id)
        self.manager.complete_trip(trip.id)

        self.assertIs(BookingStatus.COMPLETED, booking.status)
        self.assertIs(TripStatus.COMPLETED, trip.status)
        self.assertEqual(Decimal("29.00"), self.reports.revenue_report())
        record("E1", "Booking Completed; revenue includes it",
               f"{booking.status.name}; revenue {self.reports.revenue_report()}")

    def test_e2_book_and_cancel_more_than_24_hours_ahead(self) -> None:
        elena = self.accounts.login("elena@shuttle.test", DataSeeder.DEMO_PASSWORD)
        trip = self.schedule.find_trips("R1", DAY.date(), None, NOW)[1]
        before = trip.get_seats_left()
        booking = self.manager.create_shared_booking(elena, trip.id, 2, 3, NOW)
        self.pay(booking)
        self.assertEqual(before - 2, trip.get_seats_left())

        refund = self.manager.cancel_booking(booking.id, NOW)

        self.assertEqual(booking.fare, refund)
        self.assertEqual(before, trip.get_seats_left())
        record("E2", "Full refund; seats free again",
               f"Refund {refund}; {trip.get_seats_left()} of {before} seats free")

    def test_e3_private_transfer_reaches_the_driver(self) -> None:
        elena = self.accounts.login("elena@shuttle.test", DataSeeder.DEMO_PASSWORD)
        departure = DAY.replace(hour=18)
        vehicle = self.schedule.find_free_vehicles("R1", departure)[0]
        booking = self.manager.create_private_booking(
            elena, "R1", departure, vehicle, 2, 2, NOW)
        self.pay(booking)
        driver = self.schedule.find_free_drivers("R1", departure)[0]

        self.schedule.assign_driver(booking.trip_id, driver)

        driver_trips = [trip.id for trip in self.schedule.get_trips() if trip.driver is driver]
        self.assertIn(booking.trip_id, driver_trips)
        self.assertEqual([booking], self.manager.get_bookings_for_trip(booking.trip_id))
        record("E3", "Trip appears in that driver's list",
               f"{booking.trip_id} is in the list of {driver.name}")

    def pay(self, booking: Booking) -> None:
        self.manager.pay(booking.id, CardPayment(booking.fare, "1111222233331234"))


if __name__ == "__main__":
    unittest.main()
