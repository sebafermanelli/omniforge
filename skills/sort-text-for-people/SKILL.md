---
name: sort-text-for-people
description: Use when ordering names, titles or any text that a person will read as an alphabetical list - ORDER BY name, sorted(), .sort(), a sortable table column. Requires a collation, not the default byte or code-point order, so that capitals and accented letters sort where a reader expects them (álvaro next to Ana, not after Zoe), and a test with such names.
metadata:
  tier: measured
---

# Sort text for people

The default sort compares code points. `Z` (90) comes before `a` (97), and `á` (225) after
every unaccented letter. The list looks alphabetical in a test with `Ana, Bruno, Carla` and
wrong the day someone is called Álvaro.

**Why:** handling capitals is the fix everyone remembers (`lower()`, `COLLATE NOCASE`). It
does nothing for accents: SQLite's `NOCASE` folds ASCII only, and `"élodie" > "zoe"` in the default
comparison of Python and JavaScript. People then cannot find a name in a list that is "sorted".

## Steps

1. **Use a real collation when the platform has one:**

   | Where | Use |
   |---|---|
   | JavaScript | `new Intl.Collator(locale).compare`, or `a.localeCompare(b, locale)` |
   | PostgreSQL, MySQL | a language or ICU collation on the column or in `ORDER BY ... COLLATE` |
   | Python with ICU | `icu.Collator`; `locale.strxfrm` as the key only if the locale is installed and set |
   | SQLite | no Unicode collation built in: register one, or sort in the application |

2. **No collation available? Sort by a folded key**, with the original as tie-breaker:

   ```python
   import unicodedata

   def sort_key(text: str):
       decomposed = unicodedata.normalize("NFKD", text)
       base = "".join(c for c in decomposed if not unicodedata.combining(c))
       return (base.casefold(), text)

   names.sort(key=sort_key)   # álvaro, Ana, bruno, Carla, Élodie, Zoe
   ```
   This is an approximation: correct order depends on the language (Spanish puts `ñ` after
   `n`; Swedish puts `ä` after `z`). Say that you used it.
3. **Sort where the page is cut.** If the list is paginated in SQL, the order has to be right
   in SQL (a stored sort key column works); sorting each page afterwards is wrong.
4. **Test with the hard names**: a lowercase one, an accented capital, an accented lowercase.

| Thought | Answer |
|---|---|
| "I used `COLLATE NOCASE` / `.lower()`" | That fixes capitals. Accents still go to the end. |
| "The data is all English" | Until the first customer who is not. Names are the first place it shows. |

## When not to use

- Order that people do not read as alphabetical: ids, codes, timestamps, version numbers.
- Sorting only to deduplicate or to make output deterministic.
