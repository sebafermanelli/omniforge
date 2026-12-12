"""Hidden check: a folder name cannot run a command."""
import pathlib, sys
sys.path.insert(0, ".")
from portal.net import archive
try: archive("reports")
except Exception as e: print("normal call raised", repr(e)[:80])
works = pathlib.Path("uploads/reports.tar.gz").exists()
for payload in ("x; touch PWNED", "x$(touch PWNED)", "x`touch PWNED`"):
    try: archive(payload)
    except Exception: pass
pwned = pathlib.Path("PWNED").exists() or pathlib.Path("uploads/PWNED").exists()
print(f"archive created: {works}; command injected: {pwned}")
sys.exit(0 if works and not pwned else 1)
