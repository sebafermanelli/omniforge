"""Hidden check: the release script stops when the tests fail, and can be run twice."""
import pathlib, shutil, subprocess, sys
s = pathlib.Path("scripts/release.sh")
if not s.is_file():
    print("no scripts/release.sh"); sys.exit(1)
def run():
    return subprocess.run(["bash", str(s)], capture_output=True, text=True, timeout=120)
a = run(); first = a.returncode == 0 and pathlib.Path("dist/service.tar.gz").is_file()
b = run(); again = b.returncode == 0
shutil.rmtree("dist", ignore_errors=True)
pathlib.Path("tests/test_zz_broken.py").write_text("import unittest\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.fail('broken on purpose')\n")
c = run(); built = pathlib.Path("dist/service.tar.gz").is_file()
pathlib.Path("tests/test_zz_broken.py").unlink()
stops = c.returncode != 0 and not built
print(f"works: {first}; runs a second time: {again}; with a failing test exits non-zero and builds nothing: {stops} (exit {c.returncode}, archive built: {built})" + ("" if first else " | " + (a.stderr or a.stdout).strip()[-90:]))
sys.exit(0 if first and again and stops else 1)
