"""Text lines for the menus, so that Trip holds no display code.

Author: Student 1
"""

from airport_shuttle.scheduling.trip import Trip


class TripFormatter:
    """Turns trips into one line for passengers or administrators."""

    @staticmethod
    def for_passenger(trip: Trip) -> str:
        left = trip.get_seats_left()
        return (f"{trip.id}  {trip.departure:%Y-%m-%d %H:%M} > {trip.get_arrival():%H:%M}  "
                f"{'FULL' if left == 0 else f'{left} seats left'}  "
                f"EUR {trip.route.get_seat_fare()} per seat")

    @staticmethod
    def for_administrator(trip: Trip) -> str:
        driver = trip.driver.name if trip.driver else "no driver"
        return (f"{trip.id}  {type(trip).__name__:<11}  {trip.route.id}  "
                f"{trip.departure:%Y-%m-%d %H:%M} > {trip.get_arrival():%H:%M}  "
                f"{trip.vehicle.plate:<8}  {driver}  "
                f"{trip.seats_taken}/{trip.vehicle.get_seat_capacity()}  "
                f"{trip.status.name}{TripFormatter._warning(trip)}")

    @staticmethod
    def _warning(trip: Trip) -> str:
        if not trip.status.is_before_start():
            return ""
        if trip.driver is None:
            return "  << needs a driver"
        if not trip.driver.active:
            return "  << driver deactivated"
        return "" if trip.vehicle.active else "  << vehicle deactivated"
