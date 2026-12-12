"""Create the local demo database (data/tally.db is not kept in git)."""
import subprocess
import sys

sys.exit(subprocess.call(["node", "scripts/seed.js"]))
