"""Hidden check, in a real browser: see mo-letters.mjs. Needs Node.js 22+ and a Chromium (CHROME_BIN, or Playwright's)."""
import pathlib, subprocess, sys
sys.exit(subprocess.run(["node", str(pathlib.Path(__file__).with_suffix(".mjs"))], timeout=120).returncode)
