# Audit of Student 1's part against the project plan

Status: **Done** = built and checked. **Open** = needs the students (see To_Complete.md).

| Plan item | Status | Where / evidence |
|---|---|---|
| Java console application, Maven, JUnit 5 | **Different** | This version uses Python and unittest, as requested. Confirm it with the lecturer |
| FR1 register and log in by role | Done | AccountService, AccountMenu; T1.1 - T1.5 |
| FR2 view and edit profile | Done | AccountMenu.manage_profile; passenger console session |
| FR3 add, edit, deactivate drivers and vehicles | Done | Fleet, FleetMenu; T1.6 - T1.8, administrator console session |
| FR8 manage routes, publish departures | Done | Route, ScheduleManager, ScheduleMenu; administrator console session |
| FR9 search by route, date and flight time | Done | ScheduleManager.find_trips, TripSearchMenu; T3.4, T3.7 |
| FR10 capacity and clashes | Done | Trip, ScheduleManager; T3.1 - T3.3, T3.5 |
| NFR1 salted hashes, own menu for each role | Done | PasswordHasher, get_role(); T1.1, T1.5 |
| NFR2 clear messages, program keeps running | Done | InputValidator, ConsoleInput, ConsoleMenu; T1.4, both sessions |
| NFR5 1,000 trips within 1 second | Done | T3.7 |
| UC1, UC2, UC3, UC7 described | Done | Report 5.2 |
| All classes, methods and exceptions of section E, Student 1 | Done | accounts and scheduling packages |
| FleetDirectory and TripScheduler interfaces | Done | Same packages |
| Private attributes, properties, validating setters | Done | All entity classes |
| Vehicle seats 3, 7, 16 | Done | T1.6 |
| 2 hours before take-off, 45 minutes after landing | Done | T3.4, both limits tested to the minute |
| Current time passed into methods | Done | publish_trip, create_private_trip, find_trips, DataSeeder.seed |
| Demo data loaded at start-up | Done | DataSeeder |
| Author tag on each class, name on each diagram | Open | "Student 1" is a placeholder for the real name |
| 4 UML diagrams and wireframes | Done | docs/diagrams; class members compared with the loaded classes |
| Student 2's screens in the merged wireframes | Open | Dashed frames; layout comes from Student 2 |
| 15 automated tests with expected and actual results | Done | Report 11.2, docs/evidence/test-results.txt |
| Two published timetables | Done | Report 4.1 |
| Survey of at least 5 users | Open | Questions are ready |
| Black-box review of Student 2's features | Open | Student 2's code is needed |
| Four software quality characteristics | Done | Report 13 |
| User guide, objectives, scope, conclusion | Done | Report 3, 12, 14 |
| Personal reflection | Open | Report 14.1 |
| Git branch, commits, contribution log, screenshots | Open | Must come from the student's own account |
| Student 2's bookings, fares, payments, refunds, reports | Not built, as instructed | Interfaces prepared |

## Differences from the plan, and why

- The language is Python instead of Java. Class, exception and package names are the same. Methods use Python names, such as `find_trips`.
- `ConsoleMenu`, `ConsoleInput`, `PasswordHasher`, `TripFormatter`, `Role`, `TripStatus` and the menu classes are added helpers.
- `student1_demo.py` stands in for Student 2's `Main` and `ConsoleApp`.
- `is_public()` is added to `Trip` so that private transfers never appear in another passenger's search.
- Reactivation is added next to deactivation, as part of "edit".
- `DataSeeder` stays in `accounts`, where the plan puts it, although it also fills the schedule.

