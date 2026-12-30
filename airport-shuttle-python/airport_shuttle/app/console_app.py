"""Creates the services and opens the menu of each role.

Author: Student 2
"""

from collections.abc import Callable
from datetime import datetime

from airport_shuttle.accounts.account_menu import AccountMenu
from airport_shuttle.accounts.account_service import AccountService
from airport_shuttle.accounts.console import ConsoleInput, ConsoleMenu
from airport_shuttle.accounts.data_seeder import DataSeeder
from airport_shuttle.accounts.fleet import Fleet
from airport_shuttle.accounts.fleet_menu import FleetMenu
from airport_shuttle.accounts.users import Role, User
from airport_shuttle.app.driver_menu import DriverMenu
from airport_shuttle.app.notifier import ConsoleNotifier
from airport_shuttle.app.report_service import ReportService
from airport_shuttle.app.trip_cancellation import TripCancellation
from airport_shuttle.booking.booking_manager import BookingManager
from airport_shuttle.booking.booking_menu import BookingMenu
from airport_shuttle.scheduling.schedule_manager import ScheduleManager
from airport_shuttle.scheduling.schedule_menu import ScheduleMenu
from airport_shuttle.scheduling.trip_formatter import TripFormatter
from airport_shuttle.scheduling.trip_search_menu import TripSearchMenu


class ConsoleApp:
    """Creates one instance of each service and passes it to the menus that need it."""

    def __init__(self, clock: Callable[[], datetime] = datetime.now) -> None:
        self._console = ConsoleInput()
        self._clock = clock
        accounts = AccountService()
        self._fleet = Fleet(accounts)
        self._schedule = ScheduleManager(self._fleet)
        self._bookings = BookingManager(self._schedule)
        self._reports = ReportService(self._bookings, self._schedule)
        self._cancellation = TripCancellation(
            self._schedule, self._bookings, ConsoleNotifier(self._console))
        self._account_menu = AccountMenu(self._console, accounts)
        DataSeeder.seed(accounts, self._fleet, self._schedule, self._clock())

    def start(self) -> None:
        self._console.show("AIRPORT SHUTTLE")
        self._console.show(
            "Demo logins: admin@shuttle.test, elena@shuttle.test, dritan@shuttle.test")
        self._console.show(f"Demo password: {DataSeeder.DEMO_PASSWORD}")
        menu = ConsoleMenu(self._console, "START", "Exit")
        menu.add_option("Register", self._account_menu.register)
        menu.add_option("Log in", lambda: self.show_role_menu(self._account_menu.login()))
        menu.run()

    def show_role_menu(self, user: User) -> None:
        """Opens only the menu that belongs to the user's role (NFR1)."""
        menus = {Role.PASSENGER: self._passenger_menu,
                 Role.ADMINISTRATOR: self._administrator_menu,
                 Role.DRIVER: self._driver_menu}
        menus[user.get_role()](user).run()

    # ------------------------------------------------------------ one menu per role

    def _passenger_menu(self, user: User) -> ConsoleMenu:
        menu = ConsoleMenu(self._console, "PASSENGER", "Log out")
        search = TripSearchMenu(self._console, self._schedule, self._clock)
        bookings = BookingMenu(self._console, self._bookings, self._schedule, user, self._clock)
        menu.add_option("Search departures", search.search)
        menu.add_option("Bookings", bookings.run)
        menu.add_option("My profile", lambda: self._account_menu.manage_profile(user))
        return menu

    def _administrator_menu(self, user: User) -> ConsoleMenu:
        menu = ConsoleMenu(self._console, "ADMINISTRATOR", "Log out")
        menu.add_option("Fleet", FleetMenu(self._console, self._fleet).run)
        menu.add_option("Schedule", ScheduleMenu(self._console, self._schedule, self._clock).run)
        menu.add_option("Cancel a trip", self._cancel_trip)
        menu.add_option("Revenue report", self._show_revenue)
        menu.add_option("Occupancy report", self._show_occupancy)
        menu.add_option("My profile", lambda: self._account_menu.manage_profile(user))
        return menu

    def _driver_menu(self, user: User) -> ConsoleMenu:
        return DriverMenu(self._console, self._bookings, self._schedule, user)

    # ------------------------------------------------------------ administrator actions

    def _cancel_trip(self) -> None:
        for trip in self._schedule.get_trips():
            self._console.show(TripFormatter.for_administrator(trip))
        trip = self._console.ask("Trip id", self._schedule.find_trip)
        if not self._console.ask_yes_no(f"Cancel trip {trip.id} and refund all its bookings?"):
            self._console.show("  The trip was kept.")
            return
        cancelled = self._cancellation.cancel(trip.id)
        self._console.show(f"  Trip {trip.id} is cancelled. Bookings refunded: {len(cancelled)}.")

    def _show_revenue(self) -> None:
        self._console.show("--- Revenue ---")
        self._console.show(f"Completed bookings: EUR {self._reports.revenue_report()}")

    def _show_occupancy(self) -> None:
        self._console.show("--- Occupancy ---")
        for trip, percent in self._reports.occupancy_report():
            self._console.show(f"{TripFormatter.for_administrator(trip)}  {percent}% full")
