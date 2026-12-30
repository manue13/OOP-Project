"""Tests T2.1 to T2.13 of the project plan. The current time is fixed, so every run gives the same result.

Author: Student 2
"""

import unittest
from datetime import datetime, timedelta
from decimal import Decimal

from airport_shuttle.accounts.account_service import AccountService
from airport_shuttle.accounts.fleet import Fleet
from airport_shuttle.accounts.vehicles import Minivan
from airport_shuttle.booking.booking import Booking, BookingStatus
from airport_shuttle.booking.booking_manager import BookingManager
from airport_shuttle.booking.exceptions import (
    BookingNotAllowedException,
    InvalidBookingStateException,
    InvalidPaymentException,
)
from airport_shuttle.booking.payment import CardPayment, CashPayment
from airport_shuttle.scheduling.route import Location, Route
from airport_shuttle.scheduling.schedule_manager import ScheduleManager
from tests.evidence import describe, record

NOW = datetime(2027, 1, 10, 9, 0)
DAY = datetime(2027, 1, 15)
GOOD_CARD = "1111222233331234"
REFUSED_CARD = "1111222233330000"


class BookingTest(unittest.TestCase):

    def setUp(self) -> None:
        """Runs before every test: one passenger and two departures, at 07:00 and 11:30."""
        accounts = AccountService()
        fleet = Fleet(accounts)
        self.elena = accounts.register("Elena Test", "elena@example.com", "Secret123",
                                       "0690000000", "Road 1")
        driver = fleet.add_driver("Dritan Test", "dritan@example.com", "Secret123",
                                  "0690000001", "Road 2", "LIC10001")
        minivan = Minivan("AA202TR")
        fleet.add_vehicle(minivan)

        schedule = ScheduleManager(fleet)
        route = Route("R1", "City Centre to Airport", Location("CTR", "City Centre", False))
        route.add_stop(Location("APT", "Airport", True), 40, Decimal("12.00"))
        schedule.add_route(route)
        self.early_trip = schedule.publish_trip("R1", DAY.replace(hour=7), minivan, driver, NOW)
        self.trip = schedule.publish_trip(
            "R1", DAY.replace(hour=11, minute=30), minivan, driver, NOW)
        self.manager = BookingManager(schedule)

    def test_t2_1_standard_fare(self) -> None:
        booking = self.book(self.trip, seats=2, bags=3)
        self.assertEqual(Decimal("29.00"), booking.fare)
        record("T2.1", "29.00", booking.fare)

    def test_t2_2_peak_fare(self) -> None:
        booking = self.book(self.early_trip, seats=2, bags=3)
        self.assertEqual(Decimal("33.80"), booking.fare)
        record("T2.2", "33.80", booking.fare)

    def test_t2_3_book_0_or_7_seats(self) -> None:
        for seats in (0, 7):
            with self.assertRaises(BookingNotAllowedException) as caught:
                self.book(self.trip, seats=seats, bags=0)
        self.assertEqual(0, self.trip.seats_taken)
        record("T2.3", "BookingNotAllowedException", describe(caught.exception))

    def test_t2_4_book_1h59_before_departure(self) -> None:
        late = self.trip.departure - timedelta(hours=1, minutes=59)
        with self.assertRaises(BookingNotAllowedException) as caught:
            self.manager.create_shared_booking(self.elena, self.trip.id, 2, 3, late)
        record("T2.4", "BookingNotAllowedException", describe(caught.exception))

    def test_t2_5_cancel_exactly_24_hours_before(self) -> None:
        booking = self.book_and_pay()
        refund = self.manager.cancel_booking(booking.id, booking.departure - timedelta(hours=24))
        self.assertEqual(Decimal("29.00"), refund)
        self.assertEqual(0, self.trip.seats_taken)
        record("T2.5", "Refund 29.00", f"Refund {refund}")

    def test_t2_6_cancel_23h59_before(self) -> None:
        booking = self.book_and_pay()
        refund = self.manager.cancel_booking(
            booking.id, booking.departure - timedelta(hours=23, minutes=59))
        self.assertEqual(Decimal("14.50"), refund)
        record("T2.6", "Refund 14.50", f"Refund {refund}")

    def test_t2_7_card_payment_fails(self) -> None:
        booking = self.book(self.trip, seats=2, bags=3)
        self.assertEqual(2, self.trip.seats_taken)
        with self.assertRaises(InvalidPaymentException) as caught:
            self.manager.pay(booking.id, CardPayment(booking.fare, REFUSED_CARD))
        self.assertIs(BookingStatus.CANCELLED, booking.status)
        self.assertEqual(0, self.trip.seats_taken)
        record("T2.7", "Not confirmed; seats released",
               f"{describe(caught.exception)} {booking.status.name}; {self.trip.seats_taken} seats taken")

    def test_t2_8_cancel_a_cancelled_booking(self) -> None:
        booking = self.book_and_pay()
        self.manager.cancel_booking(booking.id, NOW)
        with self.assertRaises(InvalidBookingStateException) as caught:
            self.manager.cancel_booking(booking.id, NOW)
        record("T2.8", "InvalidBookingStateException", describe(caught.exception))

    def test_t2_9_card_payment_succeeds(self) -> None:
        booking = self.book_and_pay()
        self.assertIs(BookingStatus.CONFIRMED, booking.status)
        self.assertEqual("**** **** **** 1234", booking.payment.masked_card_no)
        record("T2.9", "Booking Confirmed", booking.status.name)

    def test_t2_10_pay_by_cash(self) -> None:
        booking = self.book(self.trip, seats=2, bags=3)
        self.manager.pay(booking.id, CashPayment(booking.fare, "Alma Admin"))
        self.assertIs(BookingStatus.CONFIRMED, booking.status)
        self.assertEqual("Alma Admin", booking.payment.received_by)
        record("T2.10", "Receiver recorded; booking Confirmed",
               f"{booking.payment.received_by}; {booking.status.name}")

    def test_t2_11_list_passengers_for_a_trip(self) -> None:
        confirmed = self.book_and_pay()
        self.book(self.trip, seats=1, bags=0)  # not paid
        cancelled = self.book_and_pay()
        self.manager.cancel_booking(cancelled.id, NOW)
        other_trip = self.book(self.early_trip, seats=1, bags=0)
        self.manager.pay(other_trip.id, CardPayment(other_trip.fare, GOOD_CARD))

        found = self.manager.get_bookings_for_trip(self.trip.id)
        self.assertEqual([confirmed], found)
        record("T2.11", "Only that trip's confirmed passengers",
               f"{len(found)} of {len(self.manager.get_bookings())} bookings listed")

    def test_t2_12_mark_an_absent_passenger(self) -> None:
        booking = self.book_and_pay()
        self.manager.mark_no_show(booking.id)
        self.assertIs(BookingStatus.NO_SHOW, booking.status)
        record("T2.12", "Booking is No-show", booking.status.name)

    def test_t2_13_board_a_cancelled_booking(self) -> None:
        booking = self.book_and_pay()
        self.manager.cancel_booking(booking.id, NOW)
        with self.assertRaises(InvalidBookingStateException) as caught:
            self.manager.mark_boarded(booking.id)
        record("T2.13", "InvalidBookingStateException", describe(caught.exception))

    def book(self, trip, seats: int, bags: int) -> Booking:
        return self.manager.create_shared_booking(self.elena, trip.id, seats, bags, NOW)

    def book_and_pay(self) -> Booking:
        """The 29 euro booking of the plan: 2 seats and 3 bags at 11:30, paid by card."""
        booking = self.book(self.trip, seats=2, bags=3)
        self.manager.pay(booking.id, CardPayment(booking.fare, GOOD_CARD))
        return booking


if __name__ == "__main__":
    unittest.main()
