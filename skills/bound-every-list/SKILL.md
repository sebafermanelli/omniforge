---
name: bound-every-list
description: Use when writing code that returns a collection from a database or service to a caller - a list endpoint, an admin page, "get all orders", a search. Requires a default limit, a maximum, and a way to get the next page, so no call can return the whole table. A full export is the exception - stream it row by row instead of limiting it.
metadata:
  tier: measured
---

# Bound every list

"Return the orders" means a page of orders. Nobody wants five million rows in one response.

**Why:** an unbounded list loads the whole table into memory, holds a connection while it does,
and sends a response the client cannot render. It works until the table grows, then it takes the
service down for everyone.

## Steps

1. **Add a limit with a default** (for example 50 or 100) and **a hard maximum** that a caller
   cannot exceed. Clamp, or reject values above it.
2. **Add a way to continue**:
   - a **cursor** on a stable, indexed order (`WHERE id > :after ORDER BY id LIMIT :n`): steady
     speed at any depth, and the choice for large tables;
   - or `OFFSET` for small tables and simple admin screens.
3. **Use a stable order.** Without `ORDER BY`, pages overlap and skip rows.
4. **Validate the inputs**: limit is a positive integer; the cursor is what you issued.
5. **Tell the caller there is more**: return the next cursor, or a flag.
6. **Test it**: more rows than the limit returns exactly the limit; the next page continues.

If a caller truly needs everything (an export), stream it in batches. Do not lift the limit.

| Thought | Answer |
|---|---|
| "The request says: returns the orders" | It did not say all of them at once. State the default you chose. |
| "It's an admin endpoint" | Admin endpoints see the biggest tables. |
| "The caller can add a limit later" | The first caller that forgets takes the service down. |

## When not to use

- Collections that are small by nature and bounded by design (the items of one order, a fixed
  list of countries).
