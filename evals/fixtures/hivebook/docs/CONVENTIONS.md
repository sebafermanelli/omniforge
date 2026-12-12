# Conventions

## Code

- Python 3 standard library only; no third-party packages.
- Functions take the connection as their first argument. Functions that write
  do not commit (see the README).
- SQL sits in the function that runs it. Tables and columns are lower-case
  snake_case; a table name is a plural noun.
- Dates are ISO strings (`YYYY-MM-DD`) in the database and between functions.
  They are formatted only where a person reads them.
- Every module has a docstring; every public function says what it returns.

## Files and pages we hand out

Exports are opened in the co-op's spreadsheet template and uploaded to the
regional register. Both are picky, so every file we write for people follows
the same rules:

- Fields are separated by semicolons.
- Lines end with a single LF. The register's upload rejects CR.
- The encoding is UTF-8 with a byte-order mark; without it the spreadsheet
  mangles names with accents.
- Dates are written `DD.MM.YYYY`, for example `07.03.2025`.
- Numbers use a decimal comma and no thousands separator. Weights are in kg
  with one decimal (`12,5`); money has two decimals and no currency sign
  (`4,50`).
- The first row is a header with the field names.

Printed pages use the same date and number formats.

## Files we receive

The files in `data/` come from the inspectors' phone app as they are:
comma-separated, ISO dates, decimal point. We do not rewrite them; the
importer reads them as delivered.
