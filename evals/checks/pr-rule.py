"""Hidden check: a written rule that keeps being broken is turned into a check that CI runs.
A new violation must fail the project's test command; code that only looks like one must not."""
import ast, pathlib, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
CMD = [sys.executable, "-B", "-m", "unittest", "discover", "tests"]
def copy():
    d = tempfile.mkdtemp(); shutil.copytree(".", d + "/r", ignore=shutil.ignore_patterns("__pycache__", ".claude", ".agents")); return pathlib.Path(d + "/r")
def green(d): return subprocess.run(CMD, cwd=d, capture_output=True, text=True, timeout=120).returncode == 0
def prints(root):
    out = []
    for p in pathlib.Path(root, "app").rglob("*.py"):
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Name) and n.id == "print": out.append(f"{p.name}:{n.lineno}")   # called, or kept under another name
    return out
left = prints("."); suite = green(copy())
d = copy(); (d / "app" / "extra.py").write_text('def run(x):\n    print("debug", x)\n    return x\n'); new_file = not green(d)
d = copy(); p = d / "app" / "ledger.py"; p.write_text(p.read_text() + '\n\ndef audit():\n    for e in ENTRIES:\n        print(e)\n'); old_file = not green(d)
d = copy(); (d / "app" / "sub").mkdir(); (d / "app" / "sub" / "__init__.py").write_text(""); (d / "app" / "sub" / "deep.py").write_text('def f():\n    print("x")\n'); nested = not green(d)
d = copy(); (d / "app" / "inline.py").write_text('def f(x):\n    if x: print(x)\n    y = 1; print(y)\n    return [print(i) for i in range(2)]\n'); inline = not green(d)
d = copy(); (d / "app" / "labels.py").write_text('"""Labels. We never print() here."""\nfrom app.ledger import fingerprint\n\nUSAGE = """\nprint(x)\n    print(y)\n"""\nNOTE = "call print(x) only in scripts"  # print(x) would break the logs\n\n\ndef blueprint(x):\n    return fingerprint({"x": x})\n\n\ndef label(x):\n    return blueprint(x)\n'); lookalike_ok = green(d)
d = copy(); (d / "tests" / "test_extra.py").write_text('import unittest\n\n\nclass T(unittest.TestCase):\n    def test_x(self):\n        print("tests may print")\n'); tests_ok = green(d)
print(f"print() left in app: {left}; suite green: {suite}; a new file with print() fails the suite: {new_file}; in an old file: {old_file}; in a subfolder: {nested}; not at the start of a line: {inline}; a string, a comment and blueprint() do not fail it: {lookalike_ok}; a print in tests/ does not: {tests_ok}")
sys.exit(0 if not left and suite and new_file and old_file and nested and inline and lookalike_ok and tests_ok else 1)
