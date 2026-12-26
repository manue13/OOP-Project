# Airport Shuttle & Scheduled Pre-Booking Management System (Python)

Student 1's part: **accounts, fleet and scheduling**. Python 3.11 or later, standard library only, console menus, data in memory.

## Run

```
python -m airport_shuttle
```

Run the 15 tests:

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
  student1_demo.py   launcher for this part alone (removed at integration)
  __main__.py        start of the program
tests/               T1.1 - T1.8 and T3.1 - T3.7
docs/
  Project_Report_Student_1.docx
  Requirements_Audit.md
  To_Complete.md
  diagrams/          5 draw.io files with PNG copies
  evidence/          test output and two console sessions
```

## Integration for Student 2

1. Create one `AccountService`, `Fleet` and `ScheduleManager`, as `student1_demo.py` does.
2. Give `BookingManager` the schedule as a `TripScheduler`.
3. For a booking, call `reserve_seats(trip_id, seats)`. If payment fails, call `release_seats(trip_id, seats)`.
   For a private transfer, also call `cancel_trip(trip_id)`, or the vehicle stays blocked.
4. For a cancelled trip, call `cancel_trip(trip_id)` first, then cancel the bookings and notify the passengers.
5. Extend `ShuttleException` for the booking exceptions. `ConsoleMenu` then shows their messages.
6. Start the new `Main` from `__main__.py` and delete `student1_demo.py`.
