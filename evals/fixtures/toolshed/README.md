# Toolshed

The lending desk of a neighbourhood tool library. Volunteers at the desk check
tools out to members, take them back, renew loans and keep a waitlist for the
popular ones. Python 3 standard library only, SQLite for storage, one static
page for the tablet at the desk.

## Running it

    python3 -m toolshed.server        # http://127.0.0.1:8710
    python3 -m unittest discover tests

Settings come from the environment and are read in `toolshed/config.py`
(`TOOLSHED_DB`, default `data/toolshed.db`; `TOOLSHED_PORT`, default `8710`).
Nothing that belongs to one machine or one account is kept in the repository;
`data/` is git-ignored.

## Layout

    toolshed/config.py     settings from the environment
    toolshed/db.py         schema and small query helpers
    toolshed/schedule.py   opening days, due dates
    toolshed/members.py    members, charges, balances
    toolshed/catalog.py    tools, shelf availability, waitlist
    toolshed/fees.py       late fees
    toolshed/loans.py      checkout, renew, return, damage notes
    toolshed/notify.py     text reminders for overdue loans (gateway stubbed)
    toolshed/server.py     JSON API + the desk page
    toolshed/static/desk.html   the desk page, one file, no build step

## Data

The live database is `data/toolshed.db` on the desk tablet. It is not in git
and there is no other copy of it. Rough sizes today: 40 members, 60 tools,
about 2,400 loans and 5,400 loan events, a couple of hundred charges.

| table | what it holds |
|---|---|
| `members` | name, phone, tier (`standard`, `supporter`, `concession`) |
| `tools` | name, category, loan period, daily late rate, deposit |
| `loans` | one row per checkout; `returned_on` is NULL while the tool is out |
| `loan_events` | the history of each loan (`checkout`, `renewed`, `returned`, `damage`), linked by `loan_id` |
| `holds` | the waitlist, one row per member waiting for a tool |
| `charges` | money a member owes; `paid_on` is NULL until settled at the desk |

Retention: a returned loan and its events are kept for 90 days after the
return date, because the insurer accepts damage claims for that long. Loans
that are still out are never removed.

## Conventions

- Dates are ISO strings (`2025-03-04`) in the database and `datetime.date` in
  code. Library functions never read the clock: the caller passes `today`.
- Money is integer cents.
- A request the desk has to refuse raises `loans.LoanError`; the API turns it
  into a 409 with the message for the volunteer.
- The shed is open Tuesday, Thursday and Saturday.

## The server and the desk page

The server is one long-running process on the tablet, bound to 127.0.0.1.
There is no login and no session: the tablet is the only client. Each request
opens its own SQLite connection and closes it when the response is written.

The page talks to the API with `fetch` and re-reads the shelf every five
seconds. Writes take effect immediately and the API has no undo. One of the
Saturday volunteers works the desk with a screen reader and the keyboard only,
so anything added to the page has to be usable that way.

## Working on it

The default branch is what the tablet pulls every night. Changes go on a
short-lived branch (`feature/...` or `fix/...`) and are merged once somebody
else has looked at them.
