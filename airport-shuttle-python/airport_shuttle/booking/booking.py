"""Shared and private bookings and their states (FR4, FR7).

Author: Student 2
"""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum

from airport_shuttle.accounts.input_validator import InputValidator
from airport_shuttle.accounts.users import Passenger
from airport_shuttle.booking.exceptions import (
    BookingNotAllowedException,
    InvalidBookingStateException,
    InvalidPaymentException,
)
from airport_shuttle.booking.fare_policy import FarePolicy
from airport_shuttle.booking.luggage import Luggage
from airport_shuttle.booking.payment import Payment, PaymentStatus


class BookingStatus(Enum):
    """States of a booking."""

    PENDING = "Pending"
    CONFIRMED = "Confirmed"
    BOARDED = "Boarded"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"
    NO_SHOW = "No-show"


class Booking(ABC):
    """What every booking has: passenger, trip, luggage, fare, payment and status."""

    FULL_REFUND_FROM = timedelta(hours=24)
    CANCEL_UNTIL = timedelta(hours=2)
    PARTIAL_REFUND = Decimal("0.50")

    def __init__(self, booking_id: str, passenger: Passenger, trip_id: str, departure: datetime,
                 passenger_count: int, bag_count: int) -> None:
        self._id = booking_id
        self._passenger = InputValidator.require_present(passenger, "Passenger")
        self._trip_id = trip_id
        self._departure = departure
        self._passenger_count = passenger_count
        self._luggage = Luggage(bag_count, passenger_count)
        self._status = BookingStatus.PENDING
        self._fare = Decimal("0.00")
        self._payment: Payment | None = None

    @abstractmethod
    def calculate_fare(self, policy: FarePolicy) -> Decimal:
        """Each type of booking has its own formula."""

    # ------------------------------------------------------------ changes of state

    def confirm(self, payment: Payment) -> None:
        """Pending > Confirmed, only with a paid payment of the right amount."""
        self._require_status("confirm", BookingStatus.PENDING)
        if payment.status is not PaymentStatus.PAID or payment.amount != self._fare:
            raise InvalidPaymentException(f"The booking needs a paid payment of EUR {self._fare}.")
        self._payment = payment
        self._status = BookingStatus.CONFIRMED

    def reject(self) -> None:
        """Pending > Cancelled, when the payment fails. Nothing was paid, so nothing is refunded."""
        self._require_status("reject", BookingStatus.PENDING)
        self._status = BookingStatus.CANCELLED

    def refund_due(self, now: datetime) -> Decimal:
        """What the passenger gets back when cancelling now. It changes nothing."""
        self._require_status("cancel", BookingStatus.CONFIRMED)
        time_left = self._departure - now
        if time_left < self.CANCEL_UNTIL:
            raise BookingNotAllowedException(
                "A booking cannot be cancelled less than 2 hours before departure.")
        if time_left >= self.FULL_REFUND_FROM:
            return self._fare
        return InputValidator.require_amount(self._fare * self.PARTIAL_REFUND, "Refund")

    def cancel(self, now: datetime) -> Decimal:
        """Confirmed > Cancelled by the passenger. Returns the refund."""
        return self._cancel_with_refund(self.refund_due(now))

    def cancel_by_operator(self) -> Decimal:
        """Cancelled because the trip was cancelled. The refund is always full."""
        self._require_status("cancel", BookingStatus.CONFIRMED, BookingStatus.BOARDED)
        return self._cancel_with_refund(self._fare)

    def board(self) -> None:
        self._require_status("board", BookingStatus.CONFIRMED)
        self._status = BookingStatus.BOARDED

    def complete(self) -> None:
        self._require_status("complete", BookingStatus.BOARDED)
        self._status = BookingStatus.COMPLETED

    def mark_no_show(self) -> None:
        self._require_status("mark as no-show", BookingStatus.CONFIRMED)
        self._status = BookingStatus.NO_SHOW

    def _cancel_with_refund(self, refund: Decimal) -> Decimal:
        self._payment.refund(refund)
        self._status = BookingStatus.CANCELLED
        return refund

    def _require_status(self, action: str, *allowed: BookingStatus) -> None:
        if self._status not in allowed:
            raise InvalidBookingStateException(
                f"Cannot {action}: booking {self._id} is {self._status.name}.")

    # ------------------------------------------------------------ read-only values

    @property
    def id(self) -> str:
        return self._id

    @property
    def passenger(self) -> Passenger:
        return self._passenger

    @property
    def trip_id(self) -> str:
        return self._trip_id

    @property
    def departure(self) -> datetime:
        return self._departure

    @property
    def passenger_count(self) -> int:
        """People who travel. The same number of seats is reserved on the trip."""
        return self._passenger_count

    @property
    def luggage(self) -> Luggage:
        return self._luggage

    @property
    def status(self) -> BookingStatus:
        return self._status

    @property
    def fare(self) -> Decimal:
        return self._fare

    @property
    def payment(self) -> Payment | None:
        """None until the booking is confirmed."""
        return self._payment


class SharedShuttleBooking(Booking):
    """Buys seats on a published departure."""

    MAX_SEATS = 6

    def __init__(self, booking_id: str, passenger: Passenger, trip_id: str, departure: datetime,
                 seat_count: int, bag_count: int, seat_fare: Decimal, policy: FarePolicy) -> None:
        if not 1 <= seat_count <= self.MAX_SEATS:
            raise BookingNotAllowedException(f"A booking can have 1 to {self.MAX_SEATS} seats.")
        super().__init__(booking_id, passenger, trip_id, departure, seat_count, bag_count)
        self._seat_count = seat_count
        self._seat_fare = InputValidator.require_amount(seat_fare, "Seat fare")
        self._fare = self.calculate_fare(policy)

    def calculate_fare(self, policy: FarePolicy) -> Decimal:
        """Seats x seat fare, with the peak rule, plus luggage."""
        return policy.apply(self._seat_count * self._seat_fare) + self._luggage.extra_charge()

    @property
    def seat_count(self) -> int:
        return self._seat_count


class PrivateTransferBooking(Booking):
    """Reserves the whole vehicle."""

    def __init__(self, booking_id: str, passenger: Passenger, trip_id: str, departure: datetime,
                 passenger_count: int, bag_count: int, vehicle_rate: Decimal,
                 policy: FarePolicy) -> None:
        super().__init__(booking_id, passenger, trip_id, departure, passenger_count, bag_count)
        self._vehicle_rate = InputValidator.require_amount(vehicle_rate, "Vehicle rate")
        self._fare = self.calculate_fare(policy)

    def calculate_fare(self, policy: FarePolicy) -> Decimal:
        """Vehicle rate plus luggage. The peak rule is only for seat fares, so policy is not used."""
        return self._vehicle_rate + self._luggage.extra_charge()

    @property
    def vehicle_rate(self) -> Decimal:
        return self._vehicle_rate
