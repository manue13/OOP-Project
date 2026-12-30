# Airport Shuttle & Scheduled Pre-Booking Management System (Python)

Accounts, fleet, scheduling, booking, payment, trip operations and reports. Python 3.11 or later, standard library only, console menus, data in memory.

## Run

```
python -m airport_shuttle
```

Run the 33 tests:

```
python -m unittest -v
```

Type both commands in this folder. On some systems the command is `python3`. Nothing has to be installed.

| Demo account | Email | Password |
|---|---|---|
| Administrator | admin@shuttle.test | Shuttle2026 |
| Passenger | elena@shuttle.test | Shuttle2026 |
| Driver | dritan@shuttle.test | Shuttle2026 |

Type a number to choose, `0` to go back, and `cancel` at any question to stop without saving.
Passwords are not shown while you type them.

## Structure

```
airport_shuttle/
  accounts/          users, vehicles, login, fleet, validation, demo data, shared menu classes
  scheduling/        locations, routes, trips, search, clash checks, menus
  booking/           bookings, fares, luggage, payments, refunds, passenger menu
  app/               start, role menus, driver menu, trip cancellation, notifications, reports
  __main__.py        start of the program
tests/               30 unit tests and 3 end-to-end tests
docs/
  Project_Report.docx   the report of the complete project
  diagrams/             10 draw.io files with PNG copies
  evidence/             test output and console sessions of the accounts and scheduling part
```

For a simulated card payment, any 16 digits work. Numbers that end in 0000 are refused.
