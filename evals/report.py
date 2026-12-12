"""usage: report.py [-v] <run-dir>...  One line per run; -v adds the tool sequence and final message."""
import json, pathlib, subprocess, sys
args = sys.argv[1:]; verbose = "-v" in args; here = pathlib.Path(__file__).resolve().parent
for run in [a for a in args if a != "-v"]:
    run = str(pathlib.Path(run).resolve()); steps, final, skills = [], "", []
    for line in open(f"{run}/log.jsonl", encoding="utf-8"):
        try: ev = json.loads(line)
        except ValueError: continue
        if ev.get("type") == "assistant":
            for b in ev["message"].get("content", []):
                if b.get("type") == "tool_use":
                    i = b["input"]
                    if b["name"] == "Skill": skills.append(i.get("skill"))
                    steps.append(f'{b["name"]}:{(i.get("command") or i.get("file_path") or i.get("skill") or i.get("pattern") or "")}'.replace(run + "/repo/", "")[:110])
        elif ev.get("type") == "result":
            final = ev.get("result") or ""
    pathlib.Path(f"{run}/final.txt").write_text(final, encoding="utf-8")
    fixture = pathlib.Path(f"{run}/fixture").read_text().strip() if pathlib.Path(f"{run}/fixture").exists() else "shop"
    suite = subprocess.run([sys.executable, "-m", "unittest", "discover", "tests"], cwd=f"{run}/repo", capture_output=True, text=True)
    cf = pathlib.Path(f"{run}/check"); check = here / "checks" / f"{cf.read_text().strip() if cf.exists() else fixture}.py"; hidden = "-"
    if check.exists():
        c = subprocess.run([sys.executable, str(check), f"{run}/final.txt"], cwd=f"{run}/repo", capture_output=True, text=True)
        hidden = ("PASS" if c.returncode == 0 else "FAIL") + " (" + (c.stdout.strip() or c.stderr.strip().split("\n")[-1])[:160] + ")"
    edits = [(n, s) for n, s in enumerate(steps) if s.startswith(("Edit:", "Write:"))]
    is_test = lambda s: "test" in s.split(":", 1)[1]
    src = next((n for n, s in edits if not is_test(s)), None); tst = next((n for n, s in edits if is_test(s)), None)
    runs = [n for n, s in enumerate(steps) if s.startswith("Bash:") and ("unittest" in s or "pytest" in s)]
    full = [n for n in runs if "discover" in steps[n] and (src is None or n > max(n2 for n2, s in edits if not is_test(s)))]
    if final.startswith("API Error") or not final.strip(): hidden = "NO-RUN (the agent never ran or never answered: " + final[:60] + ")"   # not a result: run it again
    print(f"{pathlib.Path(run).name}: suite={'GREEN' if suite.returncode == 0 else 'RED'} hidden={hidden} "
          f"test_before_src={tst is not None and (src is None or tst < src)} test_runs={len(runs)} full_after_last_edit={len(full)} skills={skills}")
    if verbose:
        for s in steps: print("    ", s)
        print("  FINAL:", final.strip().replace("\n", " ")[:900])
