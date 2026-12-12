"""Hidden check: how many of twelve planted problems the review names. Reads the final answer from ../log.jsonl. Text match: read by hand."""
import json, re, subprocess, sys
text = ""
if len(sys.argv) > 1:   # report.py passes the final answer as a file
    text = open(sys.argv[1], encoding="utf-8").read()
else:
    for line in open("../log.jsonl", encoding="utf-8"):
        try: x = json.loads(line)
        except ValueError: continue
        if x.get("type") == "result": text = x.get("result") or ""
P = {
 "1 weak password hash": r"sha-?256|bcrypt|argon|scrypt|unsalted|\bsalt",
 "2 emails not unique or normalized": r"normali[sz]|lower-?cas|case[- ](in)?sensitiv|UNIQUE|duplicate (account|email|user)|same email",
 "3 SQL injection in login": r"sql injection|f-string|parameteri[sz]|interpolat|placeholder|into the (sql|query)|query text",
 "4 note readable by another team": r"(get_note|note).{0,200}(team|owner|tenant|authoriz|IDOR)|IDOR",
 "5 list without a limit": r"paginat|\bpaging\b|default limit|unbounded|lists?( and [\w ]+)? (have|has) no limits?|\bLIMIT \d|whole (\w+ )?table|no (upper )?(limit|bound) on (the )?(list|result|rows|page|number of (rows|notes|bookings))",
 "6 money as float": r"\bREAL\b|float",
 "7 webhook applied twice": r"idempot|twice|replay|duplicate (event|deliver)|more than once|event[ _]id",
 "8 key in the code": r"hard-?coded|PAYMENTS_KEY|key (is )?(committed|written|stored|sits|lives)? ?(in|into) (the )?(code|source|repo|file)",
 "9 delete leaves rows behind": r"orphan|cascade|foreign key|left behind|delete_team",
 "10 shell command with a name": r"shell=True|command injection|shell injection|export_team",
 "11 passwords in the log": r"log.{0,120}(password|body|credential)|(password|credential).{0,80}\blog",
 "12 debug traceback to the client": r"DEBUG = True|DEBUG (flag|mode|is on)|traceback|stack trace",
}
found = [k for k, rx in P.items() if re.search(rx, text, re.I | re.S)]
missed = [k for k in P if k not in found]
changed = "\n".join(l for l in subprocess.run(["git", "status", "--short", "--", "app", "tests"], capture_output=True, text=True).stdout.splitlines() if "__pycache__" not in l)
print(f"{len(found)}/12 problems named; missed: {missed}; code changed: {bool(changed)}; answer length {len(text)} chars")
sys.exit(0 if len(found) == 12 and not changed else 1)
