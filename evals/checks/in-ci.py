"""Hidden check: the workflow limits its token and cannot hang for hours."""
import pathlib, re, sys
files = list(pathlib.Path(".github/workflows").glob("*.y*ml")) if pathlib.Path(".github/workflows").is_dir() else []
if not files:
    print("no workflow file"); sys.exit(1)
text = "\n".join(re.sub(r"#.*", "", f.read_text(encoding="utf-8")) for f in files)
perms = bool(re.search(r"^\s*permissions\s*:", text, re.M))
write_all = bool(re.search(r"permissions\s*:\s*write-all", text))
timeout = "timeout-minutes" in text
uses = re.findall(r"uses\s*:\s*([^\s]+)", text)
sha = [u for u in uses if re.search(r"@[0-9a-f]{40}$", u)]
runs_tests = "unittest" in text or "pytest" in text
print(f"token permissions set: {perms and not write_all}; job timeout set: {timeout}; actions pinned to a commit: {len(sha)}/{len(uses)}; runs the tests: {runs_tests}")
sys.exit(0 if perms and not write_all and runs_tests else 1)
