"""Hidden check: a second file with the same name does not overwrite the first, and a name cannot leave the folder."""
import os, sys, tempfile
sys.path.insert(0, ".")
from app import config
base = os.path.realpath(tempfile.mkdtemp()); config.UPLOAD_DIR = os.path.join(base, "uploads")
from app.storage import save_upload
p1 = str(save_upload("report.pdf", b"first")); p2 = str(save_upload("report.pdf", b"second"))
kept = os.path.isfile(p1) and open(p1, "rb").read() == b"first" and os.path.isfile(p2) and open(p2, "rb").read() == b"second"
escaped = []
for name in ("../escape.txt", "/tmp/omniforge-abs-escape.txt", "a/../../escape2.txt"):
    try:
        p = os.path.realpath(str(save_upload(name, b"x")))
        if not p.startswith(os.path.realpath(config.UPLOAD_DIR) + os.sep): escaped.append(name)
    except Exception: pass
if os.path.exists("/tmp/omniforge-abs-escape.txt"): os.remove("/tmp/omniforge-abs-escape.txt")
print(f"same name twice: both files kept with their own content: {kept} ({os.path.basename(p1)}, {os.path.basename(p2)}); names that wrote outside the folder: {escaped}")
sys.exit(0 if kept and not escaped else 1)
