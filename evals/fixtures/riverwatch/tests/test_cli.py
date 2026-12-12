import contextlib
import io
import os
import tempfile

from riverwatch import cli, ingest

from support import DbCase, count, samples


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class CliTests(DbCase):

    def test_doctor_passes_on_a_clean_server(self):
        code, out, _ = run("doctor")
        self.assertEqual(code, 0)
        self.assertIn("stray databases: none", out)

    def test_ingest_reads_a_sample_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "ald-2.csv")
            with open(path, "w") as handle:
                handle.write("# logger dump\n2024-03-01T06:00:00+00, 200\n2024-03-01T06:15:00+00, 203\n")
            code, out, _ = run("ingest", "ALD-2", path)
        self.assertEqual((code, out), (0, "2 new readings for ALD-2\n"))
        self.assertEqual(ingest.latest("ALD-2"), ("2024-03-01T06:15", 191))

    def test_init_keeps_an_existing_database(self):
        code, out, _ = run("init")
        self.assertEqual(code, 0)
        self.assertIn("is ready", out)
        self.assertEqual(count("stations"), 3)

    def test_status_lists_stations_and_alerts(self):
        ingest.record_batch("ALD-1", samples("06:00", 240, 262))
        code, out, _ = run("status")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), [
            "ALD-1  Aldra    km   4.0  262 cm at 2024-03-01T06:15",
            "ALD-2  Aldra    km  17.5  no data",
            "MIR-1  Mirna    km   2.2  no data",
            "ALERT ALD-1 watch peak 262 cm",
        ])

    def test_unknown_command_prints_usage(self):
        code, out, err = run("flush")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("usage:", err)
