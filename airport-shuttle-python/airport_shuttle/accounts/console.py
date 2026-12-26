"""Shared console classes: questions and numbered menus (NFR2).

Author: Student 1
"""

import getpass
import re
import sys
from collections.abc import Callable
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from typing import TypeVar

from airport_shuttle.accounts.exceptions import InvalidUserDataException, ShuttleException
from airport_shuttle.accounts.input_validator import InputValidator

T = TypeVar("T")


class InputCancelled(Exception):
    """The user typed the cancel word."""


class ConsoleInput:
    """Reads typed values. A bad value shows a message and is asked again.

    Typing "cancel" at any question returns to the menu without saving.
    """

    CANCEL_WORD = "cancel"

    def show(self, message: str = "") -> None:
        print(message)

    def ask(self, question: str, parser: Callable[[str], T], secret: bool = False) -> T:
        """Asks until the parser accepts the answer."""
        while True:
            answer = self._read(f"{question}: ", secret)
            if answer.strip().lower() == self.CANCEL_WORD:
                raise InputCancelled
            try:
                return parser(answer)
            except ShuttleException as error:
                self.show(f"  ! {error}")

    def ask_or_keep(self, question: str, current: str, parser: Callable[[str], str]) -> str:
        """Shows the current value and keeps it when the answer is blank."""
        return self.ask(f"{question} [{current}]",
                        lambda answer: current if answer.strip() in ("", current) else parser(answer))

    def ask_number(self, question: str) -> int:
        def parse(answer: str) -> int:
            if not re.fullmatch(r"-?[0-9]{1,6}", answer.strip()):
                raise InvalidUserDataException("Please enter a whole number.")
            return int(answer)
        return self.ask(question, parse)

    def ask_amount(self, question: str) -> Decimal:
        def parse(answer: str) -> Decimal:
            try:
                amount = Decimal(answer.strip().replace(",", "."))
            except InvalidOperation:
                raise InvalidUserDataException("Please enter an amount such as 12.50.") from None
            return InputValidator.require_amount(amount, "Amount")
        return self.ask(question, parse)

    def ask_date(self, question: str) -> date:
        return self.ask(f"{question} (YYYY-MM-DD)", self.parse_date)

    def ask_time(self, question: str) -> time:
        return self.ask(f"{question} (HH:MM)", self.parse_time)

    def ask_yes_no(self, question: str) -> bool:
        def parse(answer: str) -> bool:
            choice = answer.strip().lower()
            if choice not in ("y", "yes", "n", "no"):
                raise InvalidUserDataException("Please answer y or n.")
            return choice.startswith("y")
        return self.ask(f"{question} (y/n)", parse)

    def ask_choice(self, question: str, low: int, high: int) -> int:
        def parse(answer: str) -> int:
            if not re.fullmatch(r"[0-9]{1,4}", answer.strip()) or not low <= int(answer) <= high:
                raise InvalidUserDataException(f"Please enter a number from {low} to {high}.")
            return int(answer)
        return self.ask(question, parse)

    @staticmethod
    def parse_date(text: str) -> date:
        try:
            return datetime.strptime(text.strip(), "%Y-%m-%d").date()
        except ValueError:
            raise InvalidUserDataException("Please enter a real date such as 2027-01-15.") from None

    @staticmethod
    def parse_time(text: str) -> time:
        try:
            return datetime.strptime(text.strip(), "%H:%M").time()
        except ValueError:
            raise InvalidUserDataException("Please enter a 24-hour time such as 14:30.") from None

    @staticmethod
    def _read(prompt: str, secret: bool) -> str:
        """Hides a password while it is typed, when a real terminal is used."""
        if secret and sys.stdin.isatty():
            return getpass.getpass(prompt)
        return input(prompt)


class ConsoleMenu:
    """A numbered menu. Subclasses add options; this class runs the loop and shows errors."""

    def __init__(self, console: ConsoleInput, title: str, exit_label: str) -> None:
        self._console = console
        self._title = title
        self._exit_label = exit_label
        self._options: list[tuple[str, Callable[[], None]]] = []

    def add_option(self, label: str, action: Callable[[], None]) -> None:
        self._options.append((label, action))

    def run(self) -> None:
        while True:
            self._show()
            try:
                choice = self._console.ask_choice("Choose", 0, len(self._options))
                if choice == 0:
                    return
                self._options[choice - 1][1]()
            except InputCancelled:
                self._console.show("  Cancelled. Nothing was changed.")
            except ShuttleException as error:
                self._console.show(f"  ! {error}")

    def _show(self) -> None:
        self._console.show(f"\n=== {self._title} ===")
        for number, (label, _) in enumerate(self._options, start=1):
            self._console.show(f"{number}. {label}")
        self._console.show(f"0. {self._exit_label}")
