"""Tests T1.1 to T1.8 of the project plan.

Author: Student 1
"""

import unittest

from airport_shuttle.accounts.account_service import AccountService
from airport_shuttle.accounts.exceptions import AuthenticationException, InvalidUserDataException
from airport_shuttle.accounts.fleet import Fleet
from airport_shuttle.accounts.users import Administrator, Driver, Passenger, Role
from airport_shuttle.accounts.vehicles import Minibus, Minivan, Sedan
from tests.evidence import describe, record

PASSWORD = "Secret123"


class AccountsAndFleetTest(unittest.TestCase):

    def setUp(self) -> None:
        self.accounts = AccountService()
        self.fleet = Fleet(self.accounts)

    def test_t1_1_register_with_valid_data(self) -> None:
        elena = self.register_elena()
        other = self.accounts.register("Arben Test", "arben@example.com", PASSWORD, "0690000001", "Road 2")

        self.assertIs(elena, self.accounts.login("ELENA@example.com", PASSWORD))
        self.assertIs(elena, self.accounts.find_passenger(elena.id))
        # The hash has no property on purpose, so the test reads the private attribute.
        self.assertNotIn(PASSWORD, elena._password_hash)
        self.assertNotEqual(elena._password_hash, other._password_hash)
        record("T1.1", "Account created", f"Account {elena.id} created; login succeeds; "
               "two equal passwords gave two different hashes")

    def test_t1_2_register_an_existing_email(self) -> None:
        self.register_elena()
        with self.assertRaises(InvalidUserDataException) as caught:
            self.accounts.register("Second Elena", "Elena@Example.com", PASSWORD, "0690000001", "Road 2")
        self.assertIn("already exists", str(caught.exception))
        record("T1.2", "InvalidUserDataException", describe(caught.exception))

    def test_t1_3_log_in_with_a_wrong_password(self) -> None:
        self.register_elena()
        with self.assertRaises(AuthenticationException) as caught:
            self.accounts.login("elena@example.com", "Wrong1234")
        record("T1.3", "AuthenticationException", describe(caught.exception))

    def test_t1_4_enter_a_malformed_email_or_empty_name(self) -> None:
        with self.assertRaises(InvalidUserDataException) as bad_email:
            self.accounts.register("Elena Test", "elena@example", PASSWORD, "0690000000", "Road 1")
        with self.assertRaises(InvalidUserDataException) as empty_name:
            self.accounts.register("  ", "elena@example.com", PASSWORD, "0690000000", "Road 1")
        self.assertEqual("Email must look like name@example.com.", str(bad_email.exception))
        self.assertEqual("Name must not be empty.", str(empty_name.exception))
        record("T1.4", "Rejected with a message", f"{bad_email.exception} / {empty_name.exception}")

    def test_t1_5_ask_each_user_type_for_its_role(self) -> None:
        users = [self.register_elena(), self.add_driver("driver@example.com", "LIC10001"),
                 Administrator("A1", "Alma Admin", "admin@example.com", PASSWORD, "0690000002", "Office")]
        roles = [user.get_role() for user in users]
        self.assertEqual([Role.PASSENGER, Role.DRIVER, Role.ADMINISTRATOR], roles)
        record("T1.5", "Correct role returned", ", ".join(role.name for role in roles))

    def test_t1_6_ask_each_vehicle_type_for_capacity(self) -> None:
        vehicles = [Sedan("AA101TR"), Minivan("AA202TR"), Minibus("AA303TR")]
        capacities = [vehicle.get_seat_capacity() for vehicle in vehicles]
        self.assertEqual([3, 7, 16], capacities)
        record("T1.6", "3, 7, 16", ", ".join(map(str, capacities)))

    def test_t1_7_deactivate_a_driver(self) -> None:
        first = self.add_driver("first@example.com", "LIC10001")
        second = self.add_driver("second@example.com", "LIC10002")

        self.fleet.deactivate_driver(first.id)

        self.assertEqual([second], self.fleet.get_active_drivers())
        self.assertEqual([first, second], self.fleet.get_drivers(), "The record is kept for past trips")
        with self.assertRaises(AuthenticationException) as caught:
            self.accounts.login("first@example.com", PASSWORD)
        record("T1.7", "Not in active drivers",
               f"Active drivers: {', '.join(d.id for d in self.fleet.get_active_drivers())}; "
               f"deactivated: {first.id}; login refused with {type(caught.exception).__name__}")

    def test_t1_8_add_a_duplicate_plate(self) -> None:
        self.fleet.add_vehicle(Sedan("AA101TR"))
        with self.assertRaises(InvalidUserDataException) as caught:
            self.fleet.add_vehicle(Minibus("aa-101 tr"))
        self.assertEqual(1, len(self.fleet.get_vehicles()))
        record("T1.8", "Rejected", describe(caught.exception))

    def register_elena(self) -> Passenger:
        return self.accounts.register("Elena Test", "elena@example.com", PASSWORD,
                                      "+355 69 000 0000", "Road 1")

    def add_driver(self, email: str, licence: str) -> Driver:
        return self.fleet.add_driver("Dritan Test", email, PASSWORD, "0690000003", "Road 3", licence)


if __name__ == "__main__":
    unittest.main()
