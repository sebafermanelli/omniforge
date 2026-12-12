# Team conventions

## Files we hand to customers

Our customers open exports in a Spanish-locale spreadsheet. Every exported file follows this:

- Separator: semicolon (`;`), never a comma.
- Decimal comma, two decimals, no thousands separator: `1234,50`.
- Dates as `dd/mm/yyyy`.
- First line is the header, in the column order of the screen.
- Encoding: UTF-8 with BOM, so accents open correctly.
