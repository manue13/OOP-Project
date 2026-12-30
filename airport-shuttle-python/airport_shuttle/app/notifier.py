"""Messages to passengers (FR12).

Author: Student 2
"""

from abc import ABC, abstractmethod

from airport_shuttle.accounts.console import ConsoleInput
from airport_shuttle.accounts.users import Passenger


class Notifier(ABC):
    """A way to reach a passenger. Email or SMS could be added as another subclass."""

    @abstractmethod
    def send(self, passenger: Passenger, message: str) -> None:
        """Sends one message to one passenger."""


class ConsoleNotifier(Notifier):
    """Shows the message on the screen instead of sending it."""

    def __init__(self, console: ConsoleInput) -> None:
        self._console = console

    def send(self, passenger: Passenger, message: str) -> None:
        self._console.show(f"  [Message to {passenger.name} <{passenger.email}>] {message}")
