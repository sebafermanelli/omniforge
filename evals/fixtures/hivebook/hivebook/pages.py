"""The printable page of one hive, pinned up in the honey house."""
import html
import os
from string import Template

from .formats import fmt_date
from .hives import get_hive
from .inspections import list_inspections
from .report import hive_summary

_TEMPLATE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "templates", "hive.html"
)


def render_hive_page(conn, tag):
    """HTML page of the hive with this tag. Raises LookupError for an unknown tag."""
    hive = get_hive(conn, tag)
    summary = next(row for row in hive_summary(conn) if row["tag"] == tag)
    values = {key: "–" if value is None else value for key, value in summary.items()}
    values["queen_year"] = hive["queen_year"] or "unknown"
    if summary["last_inspected"]:
        values["last_inspected"] = fmt_date(summary["last_inspected"])

    history = []
    for row in list_inspections(conn, tag):
        cells = (fmt_date(row["inspected_on"]), row["brood_frames"],
                 row["varroa_count"], row["beetle_count"], row["notes"])
        history.append(
            "<tr>%s</tr>" % "".join("<td>%s</td>" % html.escape(str(c)) for c in cells)
        )

    values = {key: html.escape(str(value)) for key, value in values.items()}
    values["history_rows"] = "\n".join(history)
    with open(_TEMPLATE, encoding="utf-8") as fh:
        return Template(fh.read()).safe_substitute(values)
