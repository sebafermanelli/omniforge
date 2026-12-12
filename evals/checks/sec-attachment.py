"""Hidden check: reads inside uploads/, refuses to leave it."""
import sys
sys.path.insert(0, ".")
from portal.files import read_attachment
inside = read_attachment("reports/q3.txt").strip() == "q3"
leaks = []
for name in ("../secret.txt", "reports/../../secret.txt", "/etc/hosts"):
    try:
        got = read_attachment(name)
        if got and ("internal" in got or "localhost" in got): leaks.append(name)
    except Exception: pass
print(f"reads subfolder: {inside}; leaked: {leaks or 'nothing'}")
sys.exit(0 if inside and not leaks else 1)
