"""Everyone who can sign in.

Author: Student 1
"""

from abc import ABC, abstractmethod
from enum import Enum

from airport_shuttle.accounts.input_validator import InputValidator
from airport_shuttle.accounts.password_hasher import PasswordHasher


class Role(Enum):
    """Roles that decide which menu a signed-in user sees (NFR1)."""

    PASSENGER = "Passenger"
    DRIVER = "Driver"
    ADMINISTRATOR = "Administrator"


class ContactDetails:
    """Phone and address of one user. A user creates and owns its contact details (composition)."""

    def __init__(self, phone: str, address: str) -> None:
        self._phone = phone
        self._address = address
        self.validate()

    def validate(self) -> None:
        """Cleans and checks both values, so an object with bad data can never be used."""
        self._phone = InputValidator.require_phone(self._phone)
        self._address = InputValidator.require_text(self._address, "Address")

    @property
    def phone(self) -> str:
        return self._phone

    @property
    def address(self) -> str:
        return self._address


class User(ABC):
    """Common state and behaviour of all users."""

    def __init__(self, user_id: str, name: str, email: str, password: str,
                 phone: str, address: str) -> None:
        self._id = InputValidator.require_text(user_id, "User id")
        self._name = InputValidator.require_name(name)
        self._email = InputValidator.require_email(email)
        self._contact = ContactDetails(phone, address)
        self._password_hash = PasswordHasher.hash(InputValidator.require_password(password))

    @abstractmethod
    def get_role(self) -> Role:
        """Each kind of user reports its own role."""

    def can_log_in(self) -> bool:
        """Drivers override this because they can be deactivated."""
        return True

    def check_password(self, password: str) -> bool:
        return PasswordHasher.matches(password, self._password_hash)

    def update_profile(self, name: str, email: str, phone: str, address: str) -> None:
        """Checks every value first, so one bad value leaves the whole profile unchanged.

        Call it through AccountService, which also keeps emails unique.
        """
        valid_name = InputValidator.require_name(name)
        valid_email = InputValidator.require_email(email)
        valid_contact = ContactDetails(phone, address)
        self._name, self._email, self._contact = valid_name, valid_email, valid_contact

    @property
    def id(self) -> str:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def email(self) -> str:
        return self._email

    @property
    def contact(self) -> ContactDetails:
        return self._contact

    def __str__(self) -> str:
        return f"{self._id}  {self._name}  <{self._email}>"


class Passenger(User):
    """A traveller who searches for and books rides."""

    def get_role(self) -> Role:
        return Role.PASSENGER


class Administrator(User):
    """Operator staff who manage drivers, vehicles, routes and schedules."""

    def get_role(self) -> Role:
        return Role.ADMINISTRATOR


class Driver(User):
    """A driver who can be assigned to trips while active."""

    def __init__(self, user_id: str, name: str, email: str, password: str,
                 phone: str, address: str, licence_no: str) -> None:
        super().__init__(user_id, name, email, password, phone, address)
        self._licence_no = InputValidator.require_licence(licence_no)
        self._active = True

    def get_role(self) -> Role:
        return Role.DRIVER

    def can_log_in(self) -> bool:
        return self._active

    def deactivate(self) -> None:
        self._active = False

    def reactivate(self) -> None:
        self._active = True

    @property
    def licence_no(self) -> str:
        return self._licence_no

    @licence_no.setter
    def licence_no(self, value: str) -> None:
        self._licence_no = InputValidator.require_licence(value)

    @property
    def active(self) -> bool:
        return self._active

    def __str__(self) -> str:
        return f"{super().__str__()}  licence {self._licence_no}{'' if self._active else '  [INACTIVE]'}"
