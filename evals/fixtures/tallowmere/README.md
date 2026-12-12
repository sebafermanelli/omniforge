# Tallowmere Voices – rehearsal planner

The committee's small tool for planning rehearsals: what is sung when and where, who is
coming, and who is on the roster. It is used on the laptop in the hall and, during rehearsals,
on phones; one of the section leaders works with a screen reader and the keyboard only.

## Running

    python3 server.py                      # http://127.0.0.1:8040/
    python3 server.py --port 9000 --data /tmp/store.json --quiet
    python3 -m unittest discover tests     # the tests; nothing to install

Python 3.9 or later, standard library only. No build step, no package manager: the pages are
plain HTML, CSS and JavaScript served as they are.

## Layout

    server.py        HTTP server: static files from static/ and the JSON API under /api
    store.py         the data (one JSON file) and every rule about it
    static/*.html    one file per page; the header and nav are repeated in each page
    static/css/      main.css (layout, typography, page blocks), forms.css (controls, buttons)
    static/js/       api.js (shared helpers) and one script per page
    tests/           unittest tests for the store and the server

| Page | Script | Shows |
|---|---|---|
| `index.html` | `js/rehearsals.js` | upcoming rehearsals |
| `rehearsal.html?id=N` | `js/rehearsal.js` | the plan and the attendance sheet of one rehearsal |
| `singers.html` | `js/singers.js` | the roster and the "add singer" form |
| `pieces.html` | `js/pieces.js` | the repertoire with a title filter |

Conventions for the pages:

- Every page loads `css/main.css`, `css/forms.css`, then `js/api.js`, then its own script.
- Scripts are plain functions wrapped in an IIFE; no modules, no transpiling.
- Data goes into the page with `el()` / `textContent`, never by building HTML strings.
- A new page has to be added by hand to the nav of every page.

## API

All bodies are JSON. Errors come back as `{"error": "message"}` with status 400 (the
payload was refused) or 404 (no such record); request bodies over 64 KiB are refused.

| Method and path | Body | Answer |
|---|---|---|
| `GET /api/summary` | | `next_rehearsal` (`id`, `date`, `start`, `venue_name`, or `null`), `singers_confirmed` (for that rehearsal), `singers_total`, `pieces_in_progress` |
| `GET /api/venues` | | list of `id`, `name`, `address`, `capacity`, `has_piano` |
| `GET /api/pieces` | | list of `id`, `title`, `composer`, `status`, by title |
| `GET /api/singers` | | list of `id`, `name`, `email`, `voice_part`, `phone`, by part then name |
| `POST /api/singers` | `name`, `email`, optional `voice_part`, `phone` | 201 and the new singer |
| `GET /api/rehearsals` | | upcoming rehearsals (`?all=1` includes past ones): `id`, `date`, `start`, `venue_name`, `piece_count`, `confirmed` |
| `GET /api/rehearsals/N` | | `id`, `date`, `start`, `venue`, `pieces`, `notes`, `attendance`, `confirmed` |
| `PUT /api/rehearsals/N` | `notes` and/or `start` | the updated rehearsal |
| `POST /api/rehearsals/N/rsvp` | `singer_id`, `answer` (`yes` or `no`) | the updated rehearsal |

`GET /api/summary` feeds the noticeboard screen in the foyer (a separate project); the pages
here do not use it yet.

Rules enforced by `store.py`:

- `name`: required, at most 80 characters. `email`: must contain `@`.
- `voice_part`: `soprano`, `alto`, `tenor` or `bass` in lower case, or left out.
- `phone`: free text, at most 30 characters. `notes`: text, at most 2000 characters.
- `composer` of a piece may be an empty string or `null` (traditional and anonymous pieces).
- `status` of a piece: `new`, `learning`, `polishing`, `ready`; the middle two count as
  "in progress".
- Dates are `YYYY-MM-DD`, times `HH:MM`. A rehearsal is upcoming from its own day onwards.

## Data

`data/store.json` holds four lists: `venues`, `singers`, `pieces`, `rehearsals`. A rehearsal
keeps `venue_id`, `piece_ids` (in singing order), `notes` and `rsvps`, a map from singer id
(as a string) to `yes` or `no`. The file is not in git; when it is missing the server starts
with an empty store. It is rewritten after every change, so stop the server before editing
it by hand.
