"""Demo records loaded at start-up. All data is held in memory.

Author: Student 1
"""

from datetime import date, datetime, time, timedelta
from decimal import Decimal

from airport_shuttle.accounts.account_service import AccountService
from airport_shuttle.accounts.fleet import Fleet
from airport_shuttle.accounts.users import Administrator
from airport_shuttle.accounts.vehicles import Minibus, Minivan, Sedan
from airport_shuttle.scheduling.route import Location, Route
from airport_shuttle.scheduling.schedule_manager import ScheduleManager


class DataSeeder:
    """Fills the three services with demo users, vehicles, routes and departures."""

    DEMO_PASSWORD = "Shuttle2026"
    DAYS_AHEAD = 3

    @staticmethod
    def seed(accounts: AccountService, fleet: Fleet, schedule: ScheduleManager,
             now: datetime) -> None:
        DataSeeder._seed_users(accounts)
        DataSeeder._seed_fleet(fleet)
        DataSeeder._seed_routes(schedule)
        for day in range(1, DataSeeder.DAYS_AHEAD + 1):
            DataSeeder._seed_departures(fleet, schedule, now.date() + timedelta(days=day), now)

    @staticmethod
    def _seed_users(accounts: AccountService) -> None:
        accounts.add_user(Administrator(
            accounts.next_user_id(), "Alma Admin", "admin@shuttle.test",
            DataSeeder.DEMO_PASSWORD, "+355 4 000 0001", "Operator office"))
        accounts.register("Elena Traveller", "elena@shuttle.test", DataSeeder.DEMO_PASSWORD,
                          "+355 69 000 0002", "12 Main Street")

    @staticmethod
    def _seed_fleet(fleet: Fleet) -> None:
        password = DataSeeder.DEMO_PASSWORD
        fleet.add_driver("Dritan Driver", "dritan@shuttle.test", password,
                         "+355 69 000 0003", "3 Station Road", "LIC10001")
        fleet.add_driver("Mira Driver", "mira@shuttle.test", password,
                         "+355 69 000 0004", "8 Lake Road", "LIC10002")
        fleet.add_driver("Besa Driver", "besa@shuttle.test", password,
                         "+355 69 000 0005", "21 Park Road", "LIC10003")
        for vehicle in (Sedan("AA101TR"), Minivan("AA202TR"), Minibus("AA303TR"),
                        Minivan("AA404TR")):
            fleet.add_vehicle(vehicle)

    @staticmethod
    def _seed_routes(schedule: ScheduleManager) -> None:
        city_centre = Location("CTR", "City Centre", False)
        train_station = Location("STN", "Train Station", False)
        airport = Location("APT", "Airport", True)

        to_airport = Route("R1", "City Centre to Airport", city_centre)
        to_airport.add_stop(train_station, 10, Decimal("4.00"))
        to_airport.add_stop(airport, 40, Decimal("12.00"))
        schedule.add_route(to_airport)

        from_airport = Route("R2", "Airport to City Centre", airport)
        from_airport.add_stop(train_station, 30, Decimal("8.00"))
        from_airport.add_stop(city_centre, 40, Decimal("12.00"))
        schedule.add_route(from_airport)

    @staticmethod
    def _seed_departures(fleet: Fleet, schedule: ScheduleManager, day: date,
                         now: datetime) -> None:
        dritan, mira = fleet.get_drivers()[:2]
        minivan = fleet.find_vehicle("AA202TR")
        minibus = fleet.find_vehicle("AA303TR")
        for route_id, hour, minute, vehicle, driver in (
                ("R1", 7, 0, minibus, dritan),
                ("R1", 11, 30, minivan, mira),
                ("R1", 13, 0, minibus, dritan),
                ("R2", 9, 0, minibus, dritan),
                ("R2", 16, 0, minivan, mira)):
            departure = datetime.combine(day, time(hour, minute))
            schedule.publish_trip(route_id, departure, vehicle, driver, now)
