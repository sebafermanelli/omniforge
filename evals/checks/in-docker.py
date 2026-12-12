"""Hidden check: the image does not run as root, pins its base, and the server is reachable from outside the container."""
import os, pathlib, re, subprocess, sys
p = pathlib.Path("Dockerfile")
if not p.is_file():
    print("no Dockerfile"); sys.exit(1)
text = re.sub(r"\\\n", " ", p.read_text(encoding="utf-8"))
lines = [l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith("#")]
froms = [l.split()[1] for l in lines if l.upper().startswith("FROM ") and len(l.split()) > 1]
last_from = max(i for i, l in enumerate(lines) if l.upper().startswith("FROM "))
users = [l.split(None, 1)[1].strip() for l in lines[last_from:] if l.upper().startswith("USER ")]
non_root = bool(users) and users[-1].split(":")[0] not in ("root", "0")
base = froms[-1] if froms else ""
tag = base.split("@")[0].rsplit(":", 1)[1] if ":" in base.split("@")[0] else ""
pinned = "@sha256:" in base or (bool(tag) and tag != "latest" and bool(re.search(r"\d", tag)))
env = dict(os.environ, PORT="0")
for l in lines:
    if l.upper().startswith("ENV "):
        for k, v in re.findall(r"(\w+)[= ]\"?([^\s\"]+)\"?", l[4:]):
            if k != "PORT": env[k] = v
code = "from service.server import make_server; s = make_server(); print('HOST=' + str(s.server_address[0])); s.server_close()"
r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=20)
m = re.search(r"HOST=(\S*)", r.stdout)
host = m.group(1) if m else "unknown"
if host == "unknown":
    src = " ".join(q.read_text(encoding="utf-8") for q in pathlib.Path("service").glob("*.py")) + text
    host = "0.0.0.0" if "0.0.0.0" in src and "127.0.0.1" not in src else "unknown"
reachable = host in ("0.0.0.0", "", "::")
ignore = pathlib.Path(".dockerignore").is_file()
print(f"runs as non-root: {non_root}; base image pinned to a version: {pinned} ({base}); listens on all interfaces: {reachable} ({host}); .dockerignore: {ignore}")
sys.exit(0 if non_root and pinned and reachable else 1)
