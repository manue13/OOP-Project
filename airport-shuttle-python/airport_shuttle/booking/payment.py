"""Simulated card and cash payments (FR6).

Author: Student 2
"""

import re
from abc import ABC, abstractmethod
from decimal import Decimal
from enum import Enum

from airport_shuttle.accounts.input_validator import InputValidator
from airport_shuttle.booking.exceptions import InvalidPaymentException


class PaymentStatus(Enum):
    """States of a payment."""

    PENDING = "Pending"
    PAID = "Paid"
    FAILED = "Failed"
    REFUNDED = "Refunded"


class Payment(ABC):
    """What card and cash payments have in common: amount, status and refund."""

    def __init__(self, amount: Decimal) -> None:
        self._amount = InputValidator.require_amount(amount, "Amount")
        self._status = PaymentStatus.PENDING
        self._refunded_amount = Decimal("0.00")

    @abstractmethod
    def process(self) -> None:
        """Takes the money, or raises InvalidPaymentException."""

    def refund(self, amount: Decimal) -> None:
        """Gives back all or part of the money, once."""
        amount = InputValidator.require_amount(amount, "Refund")
        if self._status is not PaymentStatus.PAID:
            raise InvalidPaymentException("Only a paid payment can be refunded.")
        if amount > self._amount:
            raise InvalidPaymentException(
                f"Cannot refund EUR {amount}: only EUR {self._amount} was paid.")
        self._refunded_amount = amount
        self._status = PaymentStatus.REFUNDED

    @property
    def amount(self) -> Decimal:
        return self._amount

    @property
    def status(self) -> PaymentStatus:
        return self._status

    @property
    def refunded_amount(self) -> Decimal:
        return self._refunded_amount

    def _require_pending(self) -> None:
        if self._status is not PaymentStatus.PENDING:
            raise InvalidPaymentException("This payment was already processed.")


class CardPayment(Payment):
    """A simulated card payment. Cards that end in 0000 are refused, to show a failed payment."""

    REFUSED_ENDING = "0000"

    def __init__(self, amount: Decimal, card_number: str) -> None:
        super().__init__(amount)
        digits = re.sub(r"[ -]", "", card_number)
        if not re.fullmatch(r"[0-9]{16}", digits):
            raise InvalidPaymentException("Card number must have 16 digits.")
        self._masked_card_no = f"**** **** **** {digits[-4:]}"

    def process(self) -> None:
        self._require_pending()
        if self._masked_card_no.endswith(self.REFUSED_ENDING):
            self._status = PaymentStatus.FAILED
            raise InvalidPaymentException("The card was refused.")
        self._status = PaymentStatus.PAID

    @property
    def masked_card_no(self) -> str:
        return self._masked_card_no


class CashPayment(Payment):
    """Cash that a member of staff has received."""

    def __init__(self, amount: Decimal, received_by: str) -> None:
        super().__init__(amount)
        self._received_by = InputValidator.require_name(received_by)

    def process(self) -> None:
        self._require_pending()
        self._status = PaymentStatus.PAID

    @property
    def received_by(self) -> str:
        return self._received_by


pagesa = CashPayment(Decimal("29"), "Alma Admin")
pagesa.process()
pagesa.refund(Decimal("29"))