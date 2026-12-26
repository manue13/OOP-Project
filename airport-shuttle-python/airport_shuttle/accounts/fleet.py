"""Drivers and vehicles (FR3).

Author: Student 1
"""

from abc import ABC, abstractmethod

from airport_shuttle.accounts.account_service import AccountService
from airport_shuttle.accounts.exceptions import InvalidUserDataException, ResourceUnavailableException
from airport_shuttle.accounts.input_validator import InputValidator
from airport_shuttle.accounts.users import Driver
from airport_shuttle.accounts.vehicles import Vehicle


class FleetDirectory(ABC):
    """What other packages may ask about the fleet (integration plan, section I)."""

    @abstractmethod
    def get_active_drivers(self) -> list[Driver]:
        """Drivers who can be planned."""

    @abstractmethod
    def get_active_vehicles(self) -> list[Vehicle]:
        """Vehicles that can be planned."""


class Fleet(FleetDirectory):
    """Manages drivers and vehicles. Records are deactivated, never deleted, so past trips stay complete."""

    def __init__(self, accounts: AccountService) -> None:
        self._accounts = InputValidator.require_present(accounts, "Account service")
        self._vehicles: list[Vehicle] = []
        self._drivers: list[Driver] = []

    def add_vehicle(self, vehicle: Vehicle) -> None:
        InputValidator.require_present(vehicle, "Vehicle")
        self.require_unused_plate(vehicle.plate)
        self._vehicles.append(vehicle)

    def change_plate(self, plate: str, new_plate: str) -> None:
        vehicle = self.find_vehicle(plate)
        if InputValidator.require_plate(new_plate) != vehicle.plate:
            vehicle.plate = self.require_unused_plate(new_plate)

    def deactivate_vehicle(self, plate: str) -> None:
        self.find_vehicle(plate).deactivate()

    def reactivate_vehicle(self, plate: str) -> None:
        self.find_vehicle(plate).reactivate()

    def add_driver(self, name: str, email: str, password: str, phone: str, address: str,
                   licence_no: str) -> Driver:
        """Adds the driver and creates the login. If any check fails, nothing is stored."""
        self.require_unused_licence(licence_no)
        self.require_unused_email(email)
        driver = Driver(self._accounts.next_user_id(), name, email, password, phone, address,
                        licence_no)
        self._accounts.add_user(driver)
        self._drivers.append(driver)
        return driver

    def update_driver(self, driver_id: str, name: str, email: str, phone: str, address: str,
                      licence_no: str) -> None:
        driver = self.find_driver(driver_id)
        clean_licence = InputValidator.require_licence(licence_no)
        if clean_licence != driver.licence_no:
            self.require_unused_licence(clean_licence)
        self._accounts.update_profile(driver, name, email, phone, address)
        driver.licence_no = clean_licence

    def deactivate_driver(self, driver_id: str) -> None:
        self.find_driver(driver_id).deactivate()

    def reactivate_driver(self, driver_id: str) -> None:
        self.find_driver(driver_id).reactivate()

    def find_vehicle(self, plate: str) -> Vehicle:
        clean_plate = InputValidator.require_plate(plate)
        for vehicle in self._vehicles:
            if vehicle.plate == clean_plate:
                return vehicle
        raise ResourceUnavailableException(f"No vehicle has the plate {clean_plate}.")

    def find_driver(self, driver_id: str) -> Driver:
        clean_id = InputValidator.require_text(driver_id, "Driver id").upper()
        for driver in self._drivers:
            if driver.id == clean_id:
                return driver
        raise ResourceUnavailableException(f"No driver has the id {clean_id}.")

    def get_vehicles(self) -> list[Vehicle]:
        return list(self._vehicles)

    def get_drivers(self) -> list[Driver]:
        return list(self._drivers)

    def get_active_vehicles(self) -> list[Vehicle]:
        return [vehicle for vehicle in self._vehicles if vehicle.active]

    def get_active_drivers(self) -> list[Driver]:
        return [driver for driver in self._drivers if driver.active]

    def require_unused_email(self, email: str) -> str:
        return self._accounts.require_unused_email(email)

    def require_unused_plate(self, plate: str) -> str:
        clean_plate = InputValidator.require_plate(plate)
        if any(vehicle.plate == clean_plate for vehicle in self._vehicles):
            raise InvalidUserDataException(f"A vehicle with the plate {clean_plate} already exists.")
        return clean_plate

    def require_unused_licence(self, licence_no: str) -> str:
        clean_licence = InputValidator.require_licence(licence_no)
        if any(driver.licence_no == clean_licence for driver in self._drivers):
            raise InvalidUserDataException(f"A driver with the licence {clean_licence} already exists.")
        return clean_licence
