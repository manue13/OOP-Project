"""Administrator screens for drivers and vehicles (FR3, UC2).

Author: Student 1
"""

from airport_shuttle.accounts.console import ConsoleInput, ConsoleMenu
from airport_shuttle.accounts.fleet import Fleet
from airport_shuttle.accounts.input_validator import InputValidator
from airport_shuttle.accounts.users import Driver
from airport_shuttle.accounts.vehicles import Minibus, Minivan, Sedan, Vehicle


class FleetMenu(ConsoleMenu):
    """Lists, adds, edits and deactivates drivers and vehicles."""

    _VEHICLE_TYPES = (Sedan, Minivan, Minibus)

    def __init__(self, console: ConsoleInput, fleet: Fleet) -> None:
        super().__init__(console, "FLEET", "Back")
        self._fleet = fleet
        self.add_option("List drivers", self._list_drivers)
        self.add_option("Add driver", self._add_driver)
        self.add_option("Edit driver", self._edit_driver)
        self.add_option("Deactivate or reactivate driver", self._toggle_driver)
        self.add_option("List vehicles", self._list_vehicles)
        self.add_option("Add vehicle", self._add_vehicle)
        self.add_option("Edit vehicle plate", self._edit_vehicle)
        self.add_option("Deactivate or reactivate vehicle", self._toggle_vehicle)

    def _list_drivers(self) -> None:
        self._console.show("--- Drivers ---")
        for driver in self._fleet.get_drivers():
            self._console.show(str(driver))

    def _add_driver(self) -> None:
        ask = self._console.ask
        name = ask("Full name", InputValidator.require_name)
        email = ask("Email", self._fleet.require_unused_email)
        password = ask("First password (8+ characters, letters and digits)",
                       InputValidator.require_password, secret=True)
        phone = ask("Phone", InputValidator.require_phone)
        address = ask("Address", lambda answer: InputValidator.require_text(answer, "Address"))
        licence = ask("Licence number", self._fleet.require_unused_licence)
        driver = self._fleet.add_driver(name, email, password, phone, address, licence)
        self._console.show(f"  Driver added: {driver}")

    def _edit_driver(self) -> None:
        keep = self._console.ask_or_keep
        driver = self._ask_driver()
        self._console.show("Press Enter to keep a value.")
        name = keep("Full name", driver.name, InputValidator.require_name)
        email = keep("Email", driver.email, self._fleet.require_unused_email)
        phone = keep("Phone", driver.contact.phone, InputValidator.require_phone)
        address = keep("Address", driver.contact.address,
                       lambda answer: InputValidator.require_text(answer, "Address"))
        licence = keep("Licence number", driver.licence_no, self._fleet.require_unused_licence)
        self._fleet.update_driver(driver.id, name, email, phone, address, licence)
        self._console.show(f"  Driver saved: {driver}")

    def _toggle_driver(self) -> None:
        driver = self._ask_driver()
        if driver.active:
            self._fleet.deactivate_driver(driver.id)
            self._console.show("  Driver deactivated. "
                               "Check Schedule > List trips for trips that need a new driver.")
        else:
            self._fleet.reactivate_driver(driver.id)
            self._console.show("  Driver reactivated.")

    def _list_vehicles(self) -> None:
        self._console.show("--- Vehicles ---")
        for vehicle in self._fleet.get_vehicles():
            self._console.show(str(vehicle))

    def _add_vehicle(self) -> None:
        number = self._console.ask_choice(
            "Type: 1 Sedan (3), 2 Minivan (7), 3 Minibus (16)", 1, len(self._VEHICLE_TYPES))
        plate = self._console.ask("Plate", self._fleet.require_unused_plate)
        vehicle = self._VEHICLE_TYPES[number - 1](plate)
        self._fleet.add_vehicle(vehicle)
        self._console.show(f"  Vehicle added: {vehicle}")

    def _edit_vehicle(self) -> None:
        vehicle = self._ask_vehicle()
        plate = self._console.ask_or_keep("New plate", vehicle.plate,
                                          self._fleet.require_unused_plate)
        self._fleet.change_plate(vehicle.plate, plate)
        self._console.show(f"  Vehicle saved: {vehicle}")

    def _toggle_vehicle(self) -> None:
        vehicle = self._ask_vehicle()
        if vehicle.active:
            self._fleet.deactivate_vehicle(vehicle.plate)
            self._console.show("  Vehicle deactivated. "
                               "Check Schedule > List trips for trips that need a new vehicle.")
        else:
            self._fleet.reactivate_vehicle(vehicle.plate)
            self._console.show("  Vehicle reactivated.")

    def _ask_driver(self) -> Driver:
        self._list_drivers()
        return self._console.ask("Driver id", self._fleet.find_driver)

    def _ask_vehicle(self) -> Vehicle:
        self._list_vehicles()
        return self._console.ask("Vehicle plate", self._fleet.find_vehicle)
