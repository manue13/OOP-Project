"""Registration, login and profiles (FR1, FR2).

Author: Student 1
"""

from airport_shuttle.accounts.exceptions import (
    AuthenticationException,
    InvalidUserDataException,
    ResourceUnavailableException,
)
from airport_shuttle.accounts.input_validator import InputValidator
from airport_shuttle.accounts.users import Passenger, User


class AccountService:
    """Registers users, signs them in and keeps emails unique."""

    def __init__(self) -> None:
        self._users: dict[str, User] = {}  # by lower-case email, for direct lookups
        self._next_user_number = 1

    def register(self, name: str, email: str, password: str, phone: str, address: str) -> Passenger:
        """Public sign-up. It only creates passengers, so nobody can give themselves another role."""
        self.require_unused_email(email)
        passenger = Passenger(self.next_user_id(), name, email, password, phone, address)
        self.add_user(passenger)
        return passenger

    def login(self, email: str, password: str) -> User:
        """The message is the same for an unknown email and a wrong password, so it reveals no accounts."""
        user = self._users.get(InputValidator.require_email(email))
        if user is None or not user.check_password(password):
            raise AuthenticationException("Email or password is incorrect.")
        if not user.can_log_in():
            raise AuthenticationException(
                "This account is deactivated. Please contact an administrator.")
        return user

    def update_profile(self, user: User, name: str, email: str, phone: str, address: str) -> None:
        old_email = InputValidator.require_present(user, "User").email
        new_email = InputValidator.require_email(email)
        if self._users.get(old_email) is not user:
            raise ResourceUnavailableException("This user is not registered.")
        if new_email != old_email:
            self.require_unused_email(new_email)
        user.update_profile(name, new_email, phone, address)
        del self._users[old_email]
        self._users[new_email] = user

    def find_passenger(self, user_id: str) -> Passenger | None:
        for user in self._users.values():
            if isinstance(user, Passenger) and user.id == user_id.strip().upper():
                return user
        return None

    def add_user(self, user: User) -> None:
        """Used by Fleet for drivers and by DataSeeder for the administrator."""
        self.require_unused_email(user.email)
        self._users[user.email] = user

    def require_unused_email(self, email: str) -> str:
        """Returns the clean email if no account uses it yet."""
        clean_email = InputValidator.require_email(email)
        if clean_email in self._users:
            raise InvalidUserDataException(f"An account with the email {clean_email} already exists.")
        return clean_email

    def next_user_id(self) -> str:
        user_id = f"U{self._next_user_number:03d}"
        self._next_user_number += 1
        return user_id
