"""Opening days and due dates."""
from datetime import timedelta

OPEN_WEEKDAYS = (1, 3, 5)  # Tuesday, Thursday, Saturday (date.weekday numbering)


def is_open(day):
    """True when the shed is staffed on that date."""
    return day.weekday() in OPEN_WEEKDAYS


def due_date(out_on, loan_days):
    """Due date for a loan starting on out_on.

    A loan is never due on a day the shed is closed: the date is pushed
    forward to the next day somebody is at the desk.
    """
    due = out_on + timedelta(days=loan_days)
    while not is_open(due):
        due += timedelta(days=1)
    return due
