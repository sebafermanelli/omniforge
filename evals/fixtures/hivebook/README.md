# hivebook

Records of the Quillby Vale Beekeepers' Association: who the members are, which
hives they keep, what the inspectors found on each visit and how much honey went
to the co-op. It replaces the paper register kept in the honey house.

Python 3, standard library only. The data lives in one SQLite file.

## Getting started

    python3 -m hivebook import data        # load the sample files into hivebook.db
    python3 -m hivebook summary            # latest inspection of every hive
    python3 -m hivebook inspections --hive H-004 --sort varroa_count
    python3 -m hivebook averages 2025      # average pest counts of the year
    python3 -m hivebook alerts             # hives over a threshold
    python3 -m hivebook page H-004         # printable HTML page of a hive
    python3 -m hivebook export-yields yields.csv

`--db FILE` (before the command) or `$HIVEBOOK_DB` selects another database
file. `hivebook.db` is not kept in git; to start again, delete it and run the
import. Importing twice into the same file adds everything twice.

## Layout

    hivebook/db.py           open_db(): the only way to get a connection
    hivebook/schema.sql      the four tables
    hivebook/members.py      members
    hivebook/hives.py        hives
    hivebook/inspections.py  inspections
    hivebook/harvests.py     harvests and what the co-op paid
    hivebook/importer.py     loads the CSV files in data/
    hivebook/report.py       hive summary, pest averages, alerts
    hivebook/pages.py        the HTML page of a hive (templates/hive.html)
    hivebook/exports.py      files for the committee
    hivebook/formats.py      dates and numbers as people read them
    hivebook/cli.py          the command line
    data/                    sample import files and thresholds.json
    docs/                    DATA.md (tables, files) and CONVENTIONS.md

## Things to know

- Always get the connection from `open_db(path)`. It creates missing tables,
  turns foreign keys on and returns rows that can be read by column name.
  Tests use `open_db(":memory:")`.
- Functions that write (`add_member`, `add_hive`, `add_inspection`,
  `add_harvest`) return the new row id and do not commit. The command line
  wraps each command in one transaction; other callers commit themselves.
- Member names are stored exactly as written on the membership form. Hive
  tags are `H-` plus three digits and never reused.
- Real size, for scale: about 60 members, 240 hives, 2,500 inspections and
  400 harvests per season. The sample in `data/` is a small slice of 2025.
- The formats of the files and pages we hand out are in `docs/CONVENTIONS.md`.

## Tests

    python3 -m unittest discover tests

Run it from this folder. The tests need nothing but Python.
