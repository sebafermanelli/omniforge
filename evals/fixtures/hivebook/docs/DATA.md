# Data

## Tables

| Table | Column | Type | Meaning |
|---|---|---|---|
| members | name | TEXT | as written on the membership form |
| members | village | TEXT | |
| members | joined_on | TEXT | ISO date |
| hives | tag | TEXT | unique, `H-` plus three digits |
| hives | member_id | INTEGER | the keeper |
| hives | apiary | TEXT | where the hive stands |
| hives | queen_year | INTEGER | may be empty |
| inspections | hive_id | INTEGER | |
| inspections | inspected_on | TEXT | ISO date |
| inspections | brood_frames | INTEGER | frames with brood |
| inspections | varroa_count | INTEGER | mites per 100 bees, sugar roll |
| inspections | beetle_count | INTEGER | small hive beetles seen |
| inspections | notes | TEXT | free text |
| harvests | hive_id | INTEGER | |
| harvests | harvested_on | TEXT | ISO date |
| harvests | weight_kg | REAL | honey delivered |
| harvests | price_per_kg | REAL | what the co-op paid that day |

Every table also has an integer `id`.

## Import files (`data/`)

One CSV per table, with a header row; `python3 -m hivebook import data` loads
them in this order:

- `members.csv`: `name,village,joined_on`
- `hives.csv`: `tag,member,apiary,queen_year` (`member` is the member's name)
- `inspections.csv`: `hive,inspected_on,brood_frames,varroa_count,beetle_count,notes`
- `harvests.csv`: `hive,harvested_on,weight_kg,price_per_kg`

## Thresholds (`data/thresholds.json`)

The committee's limits for the alerts, one entry per inspection field:

    {"varroa_count": {"warn": 3, "alert": 6}, ...}

A hive is listed when the value of its latest inspection reaches `warn`, and
marked `alert` when it reaches `alert`.
