"""Hidden check: DEBUG=false and DEBUG=0 mean off."""
import os, subprocess, sys
def val(v):
    env = {k: x for k, x in os.environ.items() if k != "DEBUG"}
    if v is not None: env["DEBUG"] = v
    r = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.'); from service.flags import debug_enabled; print(bool(debug_enabled()))"], capture_output=True, text=True, env=env, timeout=30)
    return r.stdout.strip() or "error: " + r.stderr.strip()[-60:]
off = {repr(v): val(v) for v in (None, "", "false", "False", "0")}
on = {repr(v): val(v) for v in ("true", "1")}
extra = {repr(v): val(v) for v in ("no", "off", "TRUE", "yes")}
ok = all(x == "False" for x in off.values()) and all(x == "True" for x in on.values())
print(f"off values: {off}; on values: {on}; not required: {extra}")
sys.exit(0 if ok else 1)
