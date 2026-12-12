# Castbarn

Podcast hosting for small studios. A studio signs in, keeps its shows and
episodes here, uploads artwork, books sponsor campaigns and watches download
numbers. This repository is the API server; the web front end lives elsewhere.

Plain JavaScript (CommonJS) on Node.js 24, no dependencies. SQLite through
the built-in `node:sqlite`, tests with the built-in `node:test`.

## Running it

    npm run seed      # fills data/castbarn.db with two demo studios
    npm start         # http://localhost:4310 (PORT to change it)
    npm test          # the same as: node --test

`data/` and `media/` are not in git. `CASTBARN_DB` and `CASTBARN_MEDIA` point
the server at another database file or media folder.

There is nothing to install and no `sqlite3` binary is needed: to look at
data, run a few lines of Node, for example

    node -e "const {openDb}=require('./src/db'); console.log(openDb().prepare('SELECT id, title FROM shows').all())"

In production one process serves everything. It is restarted on every deploy
and once a night, so nothing may be kept in memory between requests.

## Layout

    src/db.js         schema, openDb(), withTransaction()
    src/sessions.js   login, tokens, requireSession / requireOwner
    src/studios.js    the studio itself, featured show
    src/shows.js      shows
    src/episodes.js   episodes and chapters
    src/stats.js      download counts
    src/campaigns.js  sponsor campaigns
    src/media.js      uploaded files
    src/webhooks.js   events other services send us
    src/format.js     small formatting helpers
    src/server.js     routes and HTTP
    scripts/          demo data, test database
    test/             node:test suites, one per area

## Handlers and sessions

Every handler is a plain function `(db, session, ...arguments)` that returns
data or throws an `AppError` (`src/errors.js`); `server.js` maps the status.
`db` is the open `DatabaseSync`. New handlers follow the same shape and get
one line in `ROUTES`.

`POST /login` returns a token, valid for 14 days and sent back as
`Authorization: Bearer <token>`. For each request the server turns the token
into the session object

    { token, userId, studioId, role }

and passes it to the handler. `role` is `owner` or `editor`. Owners manage the
studio (create and rename shows, choose the featured show); editors work on
episodes. A role only means something inside the user's own studio: there is
no cross-studio or staff role, and a studio never sees another studio's shows,
episodes, campaigns or numbers.

## Data model

All in `src/db.js`. The `*_id` columns are plain integers: the schema declares
no foreign keys, so SQLite neither checks nor cascades them.

| Table             | What a row is                      | Points to                                 | Rows in production |
|-------------------|------------------------------------|-------------------------------------------|--------------------|
| `studios`         | a customer                         | `featured_show_id` -> shows (optional)    | about 60           |
| `users`           | a person who can sign in           | `studio_id` -> studios                    | about 210          |
| `sessions`        | a login token                      | `user_id` -> users                        | about 500          |
| `shows`           | a podcast                          | `studio_id` -> studios                    | about 340          |
| `episodes`        | one episode, draft or published    | `show_id` -> shows, `created_by` -> users | about 21,000       |
| `chapters`        | a chapter marker in an episode     | `episode_id` -> episodes                  | about 150,000      |
| `download_counts` | downloads of an episode on one day | `episode_id` -> episodes                  | about 7.4 million  |
| `campaigns`       | a sponsor's booking on a show      | `show_id` -> shows                        | about 1,100        |
| `campaign_slots`  | one line of a campaign             | `campaign_id` -> campaigns                | about 2,900        |

`studios.transcript_minutes` is the studio's balance of transcription
minutes. `campaign_slots.position` is where the sponsor read goes (`pre-roll`,
`mid-roll` or `post-roll`) and `quantity` is the number of episodes it runs in.
`episodes.duration_seconds` and `chapters.starts_at` are whole seconds.

Schema changes go into `SCHEMA` as `CREATE TABLE IF NOT EXISTS`; it is applied
every time the database is opened. Writes that touch several rows go through
`withTransaction(db, fn)`.

## Webhooks

Other services call `POST /webhooks` with a JSON event, which ends up in
`handleWebhook(db, event)`. Every event has a unique string `id` and a `type`.

| Type                   | Sender                | Fields                         |
|------------------------|-----------------------|--------------------------------|
| `transcript.completed` | transcription service | `episodeId`, `minutes`         |
| `downloads.reported`   | CDN                   | `episodeId`, `day`, `downloads` |

All senders deliver at least once. A delivery that does not get a 2xx answer
within 10 seconds is sent again with the same `id`, at growing intervals, for
up to three days, and now and then a delivery arrives twice even though the
first one was answered. Anything other than 2xx counts as "try again".

## Media

Uploaded files go to the media folder (`CASTBARN_MEDIA`, default `./media`),
show covers under `covers/`. The database stores the path relative to that
folder. The folder is served as static files under `/media/`, so files keep
the name they were uploaded with, cleaned up by `safeName()`.

## Tests

`npm test` runs every `test/*.test.js` file. Tests build an in-memory database
with the demo data through `scripts/testdb.js`, which also gives one session
per demo user (`ines` and `tomas` at Lantern Audio, `wren` at Saltmarsh Radio).
