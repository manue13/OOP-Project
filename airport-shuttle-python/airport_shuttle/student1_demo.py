"""Runs Student 1's features on their own.

It is a stand-in for Student 2's Main and ConsoleApp and is removed at integration.
The menus it opens are the final ones.

Author: Student 1
"""

from datetime import datetime

from airport_shuttle.accounts.account_menu import AccountMenu
from airport_shuttle.accounts.account_service import AccountService
from airport_shuttle.accounts.console import ConsoleInput, ConsoleMenu
from airport_shuttle.accounts.data_seeder import DataSeeder
from airport_shuttle.accounts.fleet import Fleet
from airport_shuttle.accounts.fleet_menu import FleetMenu
from airport_shuttle.accounts.users import Role, User
from airport_shuttle.scheduling.schedule_manager import ScheduleManager
from airport_shuttle.scheduling.schedule_menu import ScheduleMenu
from airport_shuttle.scheduling.trip_search_menu import TripSearchMenu


class Student1Demo:
    """Creates one instance of each service and opens the menu of each role."""

    def __init__(self) -> None:
        self._console = ConsoleInput()
        self._clock = datetime.now
        accounts = AccountService()
        self._fleet = Fleet(accounts)
        self._schedule = ScheduleManager(self._fleet)
        self._account_menu = AccountMenu(self._console, accounts)
        DataSeeder.seed(accounts, self._fleet, self._schedule, self._clock())

    def start(self) -> None:
        self._console.show("AIRPORT SHUTTLE - accounts, fleet and scheduling")
        self._console.show(
            "Demo logins: admin@shuttle.test, elena@shuttle.test, dritan@shuttle.test")
        self._console.show(f"Demo password: {DataSeeder.DEMO_PASSWORD}")
        menu = ConsoleMenu(self._console, "START", "Exit")
        menu.add_option("Register", self._account_menu.register)
        menu.add_option("Log in", lambda: self._show_role_menu(self._account_menu.login()))
        menu.run()

    def _show_role_menu(self, user: User) -> None:
        """Opens only the menu that belongs to the user's role (NFR1)."""
        menus = {Role.PASSENGER: self._passenger_menu,
                 Role.ADMINISTRATOR: self._administrator_menu,
                 Role.DRIVER: self._driver_menu}
        menus[user.get_role()](user).run()

    def _passenger_menu(self, user: User) -> ConsoleMenu:
        menu = ConsoleMenu(self._console, "PASSENGER", "Log out")
        search = TripSearchMenu(self._console, self._schedule, self._clock)
        menu.add_option("Search departures", search.search)
        menu.add_option("My profile", lambda: self._account_menu.manage_profile(user))
        return menu

    def _administrator_menu(self, user: User) -> ConsoleMenu:
        menu = ConsoleMenu(self._console, "ADMINISTRATOR", "Log out")
        menu.add_option("Fleet", FleetMenu(self._console, self._fleet).run)
        menu.add_option("Schedule", ScheduleMenu(self._console, self._schedule, self._clock).run)
        menu.add_option("My profile", lambda: self._account_menu.manage_profile(user))
        return menu

    def _driver_menu(self, _user: User) -> ConsoleMenu:
        menu = ConsoleMenu(self._console, "DRIVER", "Log out")
        menu.add_option("My trips", lambda: self._console.show(
            "  Trip and passenger lists are added by Student 2 (FR11)."))
        return menu


def main() -> None:
    try:
        Student1Demo().start()
    except (EOFError, KeyboardInterrupt):
        print()
    print("Goodbye.")


if __name__ == "__main__":
    main()
