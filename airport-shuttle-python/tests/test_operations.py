"""Tests T2.14 and T3.8 of the project plan.

Author: Student 2
"""

import unittest
from datetime import datetime
from decimal import Decimal

from airport_shuttle.accounts.account_service import AccountService
from airport_shuttle.accounts.data_seeder import DataSeeder
from airport_shuttle.accounts.fleet import Fleet
from airport_shuttle.accounts.users import Passenger
from airport_shuttle.app.notifier import Notifier
from airport_shuttle.app.report_service import ReportService
from airport_shuttle.app.trip_cancellation import TripCancellation
from airport_shuttle.booking.booking import Booking, BookingStatus
from airport_shuttle.booking.booking_manager import BookingManager
from airport_shuttle.booking.payment import CardPayment
from airport_shuttle.scheduling.schedule_manager import ScheduleManager
from tests.evidence import record

NOW = datetime(2027, 1, 10, 9, 0)


class RecordingNotifier(Notifier):
    """Keeps the messages in a list, so that the test can count them."""

    def __init__(self) -> None:
        self.sent: list[tuple[Passenger, str]] = []

    def send(self, passenger: Passenger, message: str) -> None:
        self.sent.append((passenger, message))


class OperationsTest(unittest.TestCase):

    def setUp(self) -> None:
        """The demo data, two passengers and the first 11:30 departure."""
        accounts = AccountService()
        fleet = Fleet(accounts)
        self.schedule = ScheduleManager(fleet)
        DataSeeder.seed(accounts, fleet, self.schedule, NOW)
        self.manager = BookingManager(self.schedule)
        self.elena = accounts.login("elena@shuttle.test", DataSeeder.DEMO_PASSWORD)
        self.arben = accounts.register("Arben Test", "arben@example.com", "Secret123",
                                       "0690000009", "Road 9")
        self.trip = next(trip for trip in self.schedule.get_trips() if trip.departure.hour == 11)

    def test_t2_14_revenue_counts_only_completed_bookings(self) -> None:
        completed = self.book_and_pay(self.elena, seats=2, bags=3)
        refunded = self.book_and_pay(self.arben, seats=2, bags=0)
        self.manager.cancel_booking(refunded.id, NOW)
        self.manager.mark_boarded(completed.id)
        self.manager.start_trip(self.trip.id)
        self.manager.complete_trip(self.trip.id)

        revenue = ReportService(self.manager, self.schedule).revenue_report()
        self.assertEqual(Decimal("24.00"), refunded.payment.refunded_amount)
        self.assertEqual(Decimal("29.00"), revenue)
        record("T2.14", "Revenue counts only the completed one (29.00)", revenue)

    def test_t3_8_cancel_a_trip_with_2_bookings(self) -> None:
        bookings = [self.book_and_pay(self.elena, seats=2, bags=3),
                    self.book_and_pay(self.arben, seats=1, bags=0)]
        notifier = RecordingNotifier()

        cancelled = TripCancellation(self.schedule, self.manager, notifier).cancel(self.trip.id)

        self.assertEqual(bookings, cancelled)
        for booking in bookings:
            self.assertIs(BookingStatus.CANCELLED, booking.status)
            self.assertEqual(booking.fare, booking.payment.refunded_amount)
        self.assertEqual([self.elena, self.arben], [passenger for passenger, _ in notifier.sent])
        self.assertEqual(0, self.trip.seats_taken)
        record("T3.8", "2 full refunds, 2 notifications",
               f"{len(cancelled)} full refunds, {len(notifier.sent)} notifications")

    def book_and_pay(self, passenger: Passenger, seats: int, bags: int) -> Booking:
        booking = self.manager.create_shared_booking(passenger, self.trip.id, seats, bags, NOW)
        self.manager.pay(booking.id, CardPayment(booking.fare, "1111222233331234"))
        return booking


if __name__ == "__main__":
    unittest.main()
