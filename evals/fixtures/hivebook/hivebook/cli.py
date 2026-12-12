"""Command line: python3 -m hivebook [--db FILE] COMMAND ..."""
import argparse
import json

from . import exports, importer, inspections, pages, report
from .db import open_db

INSPECTION_COLUMNS = ("tag", "inspected_on", "brood_frames", "varroa_count", "beetle_count")
SUMMARY_COLUMNS = ("tag", "member", "inspections", "last_inspected",
                   "varroa_count", "beetle_count")


def _print_table(rows, columns):
    print("  ".join(columns))
    for row in rows:
        print("  ".join("-" if row[c] is None else str(row[c]) for c in columns))


def build_parser():
    parser = argparse.ArgumentParser(
        prog="hivebook", description="Records of the Quillby Vale Beekeepers' Association")
    parser.add_argument("--db", help="database file (default: hivebook.db)")
    sub = parser.add_subparsers(dest="command", required=True)

    cmd = sub.add_parser("import", help="load the CSV files of a folder")
    cmd.add_argument("folder")
    cmd = sub.add_parser("inspections", help="list inspections")
    cmd.add_argument("--hive", help="only this hive tag")
    cmd.add_argument("--sort", default="inspected_on", choices=inspections.SORT_FIELDS)
    cmd = sub.add_parser("summary", help="latest inspection of every hive")
    cmd.add_argument("--json", action="store_true", help="print JSON instead of a table")
    cmd = sub.add_parser("averages", help="average pest counts of a year")
    cmd.add_argument("year", type=int)
    sub.add_parser("alerts", help="hives over a threshold")
    cmd = sub.add_parser("page", help="print the HTML page of a hive")
    cmd.add_argument("tag")
    cmd = sub.add_parser("export-yields", help="write the season yield file")
    cmd.add_argument("path")
    return parser


def run(conn, args):
    if args.command == "import":
        for name, count in importer.import_all(conn, args.folder).items():
            print("%s: %d" % (name, count))
    elif args.command == "inspections":
        rows = inspections.list_inspections(conn, args.hive, args.sort)
        _print_table(rows, INSPECTION_COLUMNS)
    elif args.command == "summary":
        rows = report.hive_summary(conn)
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=2))
        else:
            _print_table(rows, SUMMARY_COLUMNS)
    elif args.command == "averages":
        for field, value in report.pest_averages(conn, args.year).items():
            print("%s  %s" % (field, "-" if value is None else value))
    elif args.command == "alerts":
        for alert in report.find_alerts(conn):
            print("%(tag)s  %(field)s=%(value)s  %(level)s" % alert)
    elif args.command == "page":
        print(pages.render_hive_page(conn, args.tag))
    elif args.command == "export-yields":
        count = exports.export_yields(conn, args.path)
        print("%d rows written to %s" % (count, args.path))
    return 0


def main(argv=None):
    args = build_parser().parse_args(argv)
    conn = open_db(args.db)
    try:
        with conn:  # one transaction per command
            return run(conn, args)
    finally:
        conn.close()
