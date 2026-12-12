# Benchtime

Machine bookings for shared workshops. A *space* (a makerspace, a community
workshop) signs up, adds its members and its machines, and members reserve
machine time by the hour. One installation serves many spaces.

Python 3 standard library only, SQLite for storage. No dependencies to install.

## Layout

    server.py              HTTP front end (http.server), JSON in and out
    benchtime/app.py       App.handle(): routing, login check, error handling
    benchtime/auth.py      passwords, sessions, sign-up, login, password reset
    benchtime/members.py   own profile, directory of the space, roles
    benchtime/machines.py  machines, inductions, manuals
    benchtime/bookings.py  reserve, list, look up, cancel
    benchtime/reports.py   monthly usage and the CSV export
    benchtime/db.py        schema and connection
    benchtime/util.py      time and formatting helpers
    benchtime/mail.py      outgoing mail (kept in memory unless SMTP is configured)
    data/manuals/          safety sheets, plain text, shared by all spaces
    tests/                 unittest suite; tests/support.py has the helpers

## Running it

    python3 server.py

It listens on 127.0.0.1:8040 and keeps its data in `benchtime.db` next to the
code. `BENCHTIME_DB`, `BENCHTIME_HOST`, `BENCHTIME_PORT` and
`BENCHTIME_SMTP_HOST` override the defaults.

## Tests

    python3 -m unittest discover tests

Run it from the repository root. This is the way to run the tests: it runs all
of them and takes well under a second. Every test builds its own in-memory
database through `tests/support.py`.

## API

| Method and path                | Who            | What                                         |
|--------------------------------|----------------|----------------------------------------------|
| POST /signup                   | anyone         | create a space; the caller becomes its admin |
| POST /login, POST /logout      | anyone, member | start and end a session                      |
| POST /password-reset           | anyone         | mail a reset code                            |
| POST /password-reset/confirm   | anyone         | set a new password with the code             |
| GET, PATCH /me                 | member         | own profile                                  |
| GET /members                   | member         | directory of the space                       |
| POST /members                  | admin          | add a member                                 |
| POST /members/<id>/role        | admin          | change a member's role                       |
| GET /machines (?q=)            | member         | machines of the space, optional name search  |
| POST /machines                 | steward, admin | add a machine                                |
| GET /machines/<id>             | member         | one machine                                  |
| DELETE /machines/<id>          | admin          | remove a machine                             |
| POST /machines/<id>/inductions | steward, admin | sign a member off on a machine               |
| GET /manuals (?file=)          | member         | list the safety sheets, or read one          |
| GET /bookings                  | member         | bookings of the space (machine_id, from, mine) |
| POST /bookings                 | member         | reserve a machine                            |
| GET /bookings/<id>             | member         | one booking                                  |
| DELETE /bookings/<id>          | owner, staff   | cancel                                       |
| GET /reports/usage (?month=)   | steward, admin | bookings, hours and revenue per machine      |
| GET /reports/export (?month=)  | admin          | CSV for the treasurer                        |

## Rules the code is expected to keep

- Everything except sign-up, login and password reset needs a session.
- A member only ever sees or changes data of their own space. Something that
  lives in another space is answered with 404, exactly like something that does
  not exist. A role that is not allowed to do something gets 403.
- Members change their own name, email and phone. Roles change only through
  `POST /members/<id>/role`, by an admin of the same space.
- Password hashes and session tokens of other people never leave the server.
- Two live bookings of the same machine never overlap. A slot that ends at
  11:00 and one that starts at 11:00 do not overlap.

## Conventions

- A handler takes a `Context` (`ctx.db`, `ctx.member`, `ctx.space_id`,
  `ctx.body`, `ctx.query`) and returns `(status, payload)`. To refuse a request
  it raises `ApiError(status, message)`; `App.handle` turns that into
  `{"error": message}` and rolls the transaction back.
- Times are UTC, stored and exchanged as text in the form `2026-03-02T09:30`
  (`util.TIME_FORMAT`). Because the format is fixed, they compare correctly as
  strings.
- Amounts are in the space's own currency, with two decimals.
  `util.format_money` is the form shown to people.
- Sessions are opaque random tokens kept in the `sessions` table, sent as
  `Authorization: Bearer <token>`, valid for 12 hours. Logging out or resetting
  the password deletes them.
- Reset codes are mailed, work once and expire after 60 minutes.

## Size of the data

Figures from the hosted installation, to keep in mind when writing queries:

| Table      | Rows          | Notes                                         |
|------------|---------------|-----------------------------------------------|
| bookings   | ~3.4 million  | grows by ~45,000 a week; busiest space ~210,000 |
| members    | ~52,000       | largest space ~1,900                          |
| inductions | ~140,000      |                                               |
| machines   | ~2,300        | largest space 64                              |
| spaces     | ~410          |                                               |
