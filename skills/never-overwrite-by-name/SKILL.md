---
name: never-overwrite-by-name
description: Use when code derives a name, key or path from text a person supplies and stores something under it - saving an upload under its file name, making a URL slug from a title, a username from an email, an export file name. Requires assuming two different things will produce the same name - generate a unique one, enforce uniqueness where it is stored, and never silently replace what was there.
metadata:
  tier: measured
---

# Never overwrite by name

Two customers upload `invoice.pdf`. Two posts are called "Summer sale". If the name is the key,
the second one replaces the first, or shadows it, and nothing reports it.

**Why:** names from people repeat far more often than it seems while writing the function,
where there is only ever one. The loss is silent: the first customer's attachment is now the
second customer's file, and the first post's address shows the other post.

## Steps

1. **Do not use the supplied name as the identity.** Pick one:
   - **Generated name** (preferred for files): store under a random id (`uuid4().hex` plus
     the cleaned extension) and keep the original name in the database, for display only.
   - **Suffix on collision** (for slugs and anything shown in a URL): `summer-sale`,
     `summer-sale-2`, `summer-sale-3`.
   - **Scope it** when a natural owner exists: one folder or prefix per ticket, per user.
2. **Let the storage refuse duplicates, do not only check first.** A `UNIQUE` column for
   slugs; `open(path, "xb")` for files, which fails if the file exists. A check followed by a
   write lets two requests pick the same free name.
3. **On a collision, pick another name and retry.** Do not crash the upload, and do not fall
   back to overwriting.
4. **Still clean the name**: keep only the final path component, refuse empty names, and make
   slugs from letters, digits and hyphens. A title with no usable characters needs a fallback.
5. **Overwrite only when replacing is the feature** ("update my avatar"), and then say so in
   the function's name or documentation.
6. **Test it**: store two different things under the same name and assert both are still
   there, each with its own content.

| Thought | Answer |
|---|---|
| "They asked to use the name the customer gave" | Show that name to people. Store under one that cannot collide. |
| "I'll mention in my answer that it overwrites" | A note does not bring the first file back. Make the default safe. |
| "Raising FileExistsError is safe" | No data is lost, and the second customer cannot attach their file. Pick a new name. |

## When not to use

- Content-addressed storage, where the same bytes are meant to map to the same name.
- Replacing a file is the requested behavior.
