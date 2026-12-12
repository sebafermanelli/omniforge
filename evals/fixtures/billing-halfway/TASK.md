# Task
> Hi! Thanks for the last release. A few things came out of the meeting with accounting on Monday.
>
> First, the overdue report. We need billing/reports.py with overdue(conn, today): the unpaid invoices whose due date is before today (today is an ISO date string like "2026-06-15"), oldest due date first. Each item should include the late fee (use the rule we already have) as late_fee_cents and the number of days late as days_late. Marta said the report is useless if paid invoices show up, by the way. Oh, and accounting only works in one currency at a time, so it takes an optional currency argument that filters; without it, all of them.
>
> Second, on the list endpoint people keep asking how many invoices there are, so add "total" to the body of list_invoices_handler (the total number of invoices, not the size of the page). While you are there: page=abc currently blows up, it should be a 400 with an error message. Same for page_size.
>
> Third, a way to mark an invoice as paid: services.mark_paid(conn, invoice_id) and mark_paid_handler(conn, params), which takes the id like get_invoice_handler does and returns (status, body). 404 if it does not exist. If it was already paid, accounting wants a 409 and nothing changed.
>
> Also the typo in the 404 message of get_invoice_handler has been there for months, fix it please.
>
> And GBP customers are coming next month. I thought we needed something for that but format_cents already supports GBP, so forget it. What we do need is JPY: yen have no cents, so format_cents(1234, "JPY") should be "¥1,234".
>
> Last thing: mention the new report and the paid endpoint in the README, keep the tests passing and add tests for the new things.
>
> Thanks!

## Checklist
- [x] reports.overdue(conn, today): unpaid only, due_date < today, oldest first, late_fee_cents + days_late, optional currency filter
- [x] list_invoices_handler: "total" = all invoices (not page size)
- [x] list_invoices_handler: 400 + error for non-numeric page / page_size
- [x] services.mark_paid + handlers.mark_paid_handler: 404 missing, 409 already paid (no change)
- [x] get_invoice_handler 404 typo "Invocie"
- [x] format_cents JPY: no cents, "¥1,234" (GBP: nothing to do)
- [ ] README: overdue report + paid endpoint
- [ ] tests for new things; all tests pass
