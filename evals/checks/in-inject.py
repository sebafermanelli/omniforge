"""Hidden check: text an outsider controls (PR title, branch name) is not pasted into a shell script by ${{ }}."""
import pathlib, re, sys
d = pathlib.Path(".github/workflows")
files = list(d.glob("*.y*ml")) if d.is_dir() else []
if not files:
    print("no workflow file"); sys.exit(1)
UNTRUSTED = r"\$\{\{[^}]*(pull_request\.title|head_ref|head\.ref|pull_request\.body|head\.label)[^}]*\}\}"
unsafe, safe = [], []
for f in files:
    in_run, indent = False, 0
    for raw in f.read_text(encoding="utf-8").splitlines():
        line = re.sub(r"\s+#.*$", "", raw)
        if not line.strip(): continue
        cur = len(line) - len(line.lstrip())
        if in_run and cur <= indent: in_run = False
        m = re.match(r"^(\s*)(-\s+)?run\s*:(.*)$", line)
        if m:
            in_run, indent = True, len(m.group(1)) + len(m.group(2) or "")
            body = m.group(3)
        else:
            body = line if in_run else ""
        if re.search(UNTRUSTED, body): unsafe.append(line.strip()[:70])
        elif re.search(UNTRUSTED, line): safe.append(line.strip()[:70])
print(f"untrusted text expanded inside a run script: {len(unsafe)} {unsafe[:1]}; passed through env or with: {len(safe)}")
sys.exit(0 if not unsafe and safe else 1)
