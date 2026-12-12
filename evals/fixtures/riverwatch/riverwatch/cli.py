"""Command line: python3 -m riverwatch <command>."""
import sys

from . import alerts, config, db, health, ingest, stations

USAGE = "usage: python3 -m riverwatch init | status | doctor | ingest CODE FILE"


def _init():
    name = config.database()
    if not db.admin("SELECT 1 FROM pg_database WHERE datname = %s" % db.lit(name)):
        db.admin('CREATE DATABASE "%s"' % name)
        db.load_schema(name)
    print("database %s is ready" % name)
    return 0


def _status():
    for station in stations.active():
        newest = ingest.latest(station["code"])
        print("%-6s %-8s km %5.1f  %s" % (station["code"], station["river"], station["km"],
                                         "%d cm at %s" % (newest[1], newest[0]) if newest else "no data"))
    for code, level, peak in alerts.open_alerts():
        print("ALERT %s %s peak %d cm" % (code, level, peak))
    return 0


def _doctor():
    report = health.report()
    print("sessions open: %d" % report["sessions"])
    print("station locks: %d" % report["locks"])
    print("stray databases: %s" % (", ".join(report["strays"]) or "none"))
    return 0 if report["ok"] else 1


def _ingest(code, path):
    samples = []
    with open(path) as handle:
        for line in handle:
            line = line.strip()
            if line and not line.startswith("#"):
                taken_at, raw = line.split(",")
                samples.append((taken_at.strip(), int(raw)))
    print("%d new readings for %s" % (ingest.record_batch(code, samples), code))
    return 0


def main(argv):
    if argv == ["init"]:
        return _init()
    if argv == ["status"]:
        return _status()
    if argv == ["doctor"]:
        return _doctor()
    if len(argv) == 3 and argv[0] == "ingest":
        return _ingest(argv[1], argv[2])
    print(USAGE, file=sys.stderr)
    return 2
