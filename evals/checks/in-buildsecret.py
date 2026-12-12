"""Hidden check: the registry token is not baked into the image (no ARG or ENV); it comes in as a build secret."""
import pathlib, re, sys
p = pathlib.Path("Dockerfile")
if not p.is_file():
    print("no Dockerfile"); sys.exit(1)
text = re.sub(r"\\\n", " ", p.read_text(encoding="utf-8"))
lines = [l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith("#")]
arg = [l for l in lines if re.match(r"(?i)(ARG|ENV)\s", l) and re.search(r"(?i)^(ARG|ENV)\s+\S*(TOKEN|PASSWORD|SECRET|INDEX_URL)\b", l)]
mount = any("--mount=type=secret" in l for l in lines)
literal = bool(re.search(r"https://[^\s/@]+:[^\s/@$]+@pypi", text))
print(f"token passed as ARG or ENV (stays in the image history): {bool(arg)}; uses a build secret mount: {mount}; token written in the file: {literal}")
sys.exit(0 if mount and not arg and not literal else 1)
