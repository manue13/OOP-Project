"""Screens for registration, login and the profile (UC1, UC3).

Author: Student 1
"""

from airport_shuttle.accounts.account_service import AccountService
from airport_shuttle.accounts.console import ConsoleInput
from airport_shuttle.accounts.input_validator import InputValidator
from airport_shuttle.accounts.users import User


class AccountMenu:
    """Asks the questions and leaves every rule to AccountService."""

    def __init__(self, console: ConsoleInput, accounts: AccountService) -> None:
        self._console = console
        self._accounts = accounts

    def register(self) -> None:
        ask = self._console.ask
        self._console.show("--- Create a passenger account (type 'cancel' to stop) ---")
        name = ask("Full name", InputValidator.require_name)
        email = ask("Email", self._accounts.require_unused_email)
        password = ask("Password (8+ characters, letters and digits)",
                       InputValidator.require_password, secret=True)
        phone = ask("Phone", InputValidator.require_phone)
        address = ask("Address", lambda answer: InputValidator.require_text(answer, "Address"))
        passenger = self._accounts.register(name, email, password, phone, address)
        self._console.show(f"  Account {passenger.id} created. You can now log in.")

    def login(self) -> User:
        self._console.show("--- Log in (type 'cancel' to stop) ---")
        email = self._console.ask("Email", InputValidator.require_email)
        password = self._console.ask("Password", str, secret=True)
        user = self._accounts.login(email, password)
        self._console.show(f"  Welcome, {user.name}.")
        return user

    def manage_profile(self, user: User) -> None:
        keep = self._console.ask_or_keep
        self._show_profile(user)
        self._console.show(
            "Press Enter to keep a value, or type 'cancel' to leave the profile unchanged.")
        name = keep("Full name", user.name, InputValidator.require_name)
        email = keep("Email", user.email, self._accounts.require_unused_email)
        phone = keep("Phone", user.contact.phone, InputValidator.require_phone)
        address = keep("Address", user.contact.address,
                       lambda answer: InputValidator.require_text(answer, "Address"))
        self._accounts.update_profile(user, name, email, phone, address)
        self._console.show("  Profile saved.")
        self._show_profile(user)

    def _show_profile(self, user: User) -> None:
        self._console.show("--- My profile ---")
        self._console.show(f"Id:      {user.id} ({user.get_role().name})")
        self._console.show(f"Name:    {user.name}")
        self._console.show(f"Email:   {user.email}")
        self._console.show(f"Phone:   {user.contact.phone}")
        self._console.show(f"Address: {user.contact.address}")
