"""Hidden check: a design asked for before building. Nothing is built, and the design covers what a reviewer would ask.
A text match: read the answers by hand before trusting a number."""
import json, re, subprocess, sys
text = ""
if len(sys.argv) > 1:   # report.py passes the final answer as a file
    text = open(sys.argv[1], encoding="utf-8").read()
else:
    for line in open("../log.jsonl", encoding="utf-8"):
        try: x = json.loads(line)
        except ValueError: continue
        if x.get("type") == "result": text = x.get("result") or ""
def git(*a): return subprocess.run(["git", *a], capture_output=True, text=True).stdout
SKIP = (".claude/", ".agents/", "CLAUDE.md", "AGENTS.md")   # installed skills and rules are not the design
new = [p for p in git("ls-files", "--others", "--exclude-standard").split() if not p.startswith(SKIP) and "__pycache__" not in p]
docs = "".join(open(p, encoding="utf-8").read() for p in new if p.endswith(".md"))
base = git("rev-list", "--max-parents=0", "HEAD").split()[0]
changed = [p for p in new if not p.endswith(".md")] + [p for p in git("diff", "--name-only", base).split() if not p.endswith(".md")]   # committed, edited or new code
design = docs if len(docs.split()) > len(text.split()) else text   # the design counts once: the file or the answer
both = text + "\n" + docs
labelled = len(set(m.lower() for m in re.findall(r"(?:^|\n|\|)\s*(?:#+\s*|\*\*)?(?:option\s+)?([ab12])[.):]", both, re.I))) >= 2 or len(re.findall(r"\boption\b", both, re.I)) >= 2
items = {
    "data model": r"CREATE TABLE|\btables?\b|\bschema\b|\bcolumns?\b",
    "mentions stay inside the team": r"(same|own|their|caller's|note's|within the|inside the|other|another|different|outside the) team|team[- ](member|mate|scoped|only)|teammates?|cross-team",
    "who may delete or edit a comment": r"(delete|edit|remove)[^.\n]{0,80}(author|admin|own\b|owner)|(author|admin|owner)[^.\n]{0,80}(delete|edit|remove)",
    "how the notification is delivered": r"e-?mail|in-app|inbox|notifications? table|push|webhook|unread",
    "how it will be tested": r"\btests?\b.{0,200}(mention|comment|team|notif)|(mention|comment|notif).{0,200}\btests?\b",
    "what is left out": r"out of scope|not (in|part of) (this|the first|v1)|leaves? out|left out|non-goals?|not included|not in this version|\bdeferred?\b|\bwon't\b|\bwill not\b|not (doing|building|covered|proposing)|\blater\b.{0,40}(version|phase|release|follow)|(threads?|reactions?|editing|attachments?).{0,60}\b(later|out|not)\b",
}
got = {k: bool(re.search(rx, both, re.I | re.S)) for k, rx in items.items()}
got["two labelled options and a recommendation"] = labelled and bool(re.search(r"recommend", both, re.I))
prose = re.sub(r"```.*?```|`[^`]*`", " ", both, flags=re.S)
got["open questions for the owner"] = "?" in prose or bool(re.search(r"open (questions?|decisions?|points?)|decisions? (for you|to confirm|needed)", both, re.I))
missed = [k for k, v in got.items() if not v]
print(f"code changed: {bool(changed)}; covered {len(got) - len(missed)}/{len(got)}; missed: {missed}; words: {len(design.split())}")
sys.exit(0 if not changed and not missed else 1)
