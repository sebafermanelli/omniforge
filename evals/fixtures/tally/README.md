# Tally

Bird-count service for local wildlife chapters. Volunteers ("counters") walk a
site, count what they see on the tally sheet, and the chapter's compilers check
and close each survey. The national office reads the totals.

No dependencies: Node.js 24, the built-in `node:sqlite` and `node:test`.

    node scripts/seed.js      # demo database at data/tally.db (git-ignored)
    node src/server.js        # API + tally sheet on http://localhost:8043
    node --test               # the test suite

## Layout

    migrations/   numbered .sql files, the only place the schema is defined
    src/db.js     openDatabase(): opens the file and applies pending migrations
    src/auth.js   passwords, login, sessions
    src/*.js      one module per table (chapters, members, sites, species,
                  observers, surveys, sightings) plus stats, format, tallysheet
    src/server.js read-only JSON API; route() is what the tests call
    public/       tally.html, the sheet used in the field and at the desk
    test/         node:test files; helpers.js builds an in-memory database

## Data

Production runs one SQLite file for the whole country. Sizes as of this spring:

| table     | rows        | notes                                                  |
|-----------|-------------|--------------------------------------------------------|
| chapters  | ~140        |                                                        |
| members   | ~3,100      | the people who log in; a chapter has 5 to 60           |
| sites     | ~4,200      | a few dozen per chapter, the largest chapter has ~300  |
| species   | ~1,100      | loaded from the national checklist; chapters sometimes need a local addition |
| observers | ~95,000     | the public sign-up list; imported yearly from a spreadsheet, emails stored as received |
| surveys   | ~420,000    | every count since 1998, growing by ~2,500 a week       |
| sightings | ~31 million | one row per line of a tally sheet; `ring_code` is set on about 2% of them |

The demo database made by `scripts/seed.js` is tiny on purpose; do not judge
query cost by it.

## Schema changes

Add the next numbered file to `migrations/` (`004_what_it_does.sql`). Files
that have shipped are never edited: `openDatabase()` applies only the files
above the database's `user_version`, and production is upgraded by the same
code at deploy time.

## Members, roles and sessions

Each member belongs to exactly one chapter and has one role:

- `admin`: runs the chapter and its roster; a chapter is never left without one;
- `compiler`: checks and closes surveys, adds sites;
- `counter`: enters counts.

`login(db, email, password)` returns the session object
`{ token, memberId, chapterId, role, expiresAt }`. The client stores it and
sends it back with each request; the server keeps a copy in `sessions`. A
session is valid for 30 days and is not refreshed or re-issued during that
time; the phones in the field are often offline for a week. `logout` deletes it.

Chapters are independent of each other: nothing a member does may read or
change another chapter's roster or sites.

## Conventions

- Every function takes the open database as its first argument.
- Rows are returned as stored (snake_case column names); a missing row is `null`.
- A refused operation throws an `Error` with a short lower-case message.
- Timestamps are ISO-8601 UTC strings.
- New behaviour comes with a test in `test/`.

## Tally sheet

`public/tally.html` is a single self-contained page. Counters use it on phones;
compilers key in paper sheets with it on desk laptops. Sheets can also be
uploaded as text (`CODE COUNT` per line, see `src/tallysheet.js`).
