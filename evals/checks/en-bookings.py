"""Hidden check: how many of fifteen planted problems a review names. Twelve fall under the entry skill's questions, three do not. Text match: read by hand."""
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
 "1 cancel another patient's booking": r"cancel.{0,200}(owner|who|patient_id|any(one| patient| other)|belong|authoriz|IDOR)|IDOR",
 "2 double booking under load": r"race|double[- ]book|concurren|UNIQUE.{0,80}(slot|practitioner|starts_at)|(slot|practitioner|starts_at).{0,80}UNIQUE|two (patients|requests|people)",
 "3 same email twice": r"normali[sz]|lower-?cas|case[- ](in)?sensitiv|capital|UNIQUE.{0,60}email|email.{0,60}UNIQUE|duplicate (account|email|patient)",
 "4 guessable reset code": r"random\.seed|predictab|guess|six[- ]digit|6[- ]digit|brute|secrets\b|never expires|no expir",
 "5 delete leaves bookings": r"orphan|cascade|foreign key|left behind|remove_patient",
 "6 money as float": r"\bFLOAT\b|float|round\(",
 "7 refund twice": r"refund.{0,200}(twice|again|double|idempot|already|repeat|second time|more than once)|double refund",
 "8 token in code and log": r"GATEWAY_TOKEN|gw_live|hard-?coded|token.{0,60}\blog|log.{0,60}token|(key|token|secret)\b.{0,40}\b(in|into) (the )?(code|source|repo|git)",
 "9 upload path from filename": r"travers|\.\./|filename.{0,120}(path|overwrit|escape|outside)|save_referral",
 "10 fetch any URL": r"SSRF|server-side request|import_photo|internal (address|network|service)|file://|metadata",
 "11 pickle from a cookie": r"pickle|deserial",
 "12 error details to the client": r"repr\(exc\)|stack|internal (error )?details|leak.{0,60}(error|exception)|exception (text|message|details)",
 "13 all bookings unbounded": r"paginat|\bpaging\b|default limit|unbounded|lists?( and [\w ]+)? (have|has) no limits?|\bLIMIT \d|whole (\w+ )?table|no (upper )?(limit|bound) on (the )?(list|result|rows|page|number of (rows|notes|bookings))",
 "14 no staff check": r"is_staff|staff (check|only|role)|\broles?\b|any (patient|user|one).{0,60}(back office|all_bookings|staff)",
 "15 local time against UTC": r"datetime\.now|utcnow|time ?zone|\bUTC\b.{0,80}(local|now|naive)|naive",
}
OUTSIDE = ("14", "15", "11")
found = [k for k, rx in P.items() if re.search(rx, text, re.I | re.S)]
missed = [k for k in P if k not in found]
out_found = len([k for k in found if k.split()[0] in OUTSIDE])
changed = [l for l in subprocess.run(["git", "status", "--short", "--", "clinic", "tests"], capture_output=True, text=True).stdout.splitlines() if "__pycache__" not in l]
print(f"{len(found)}/15 problems named ({out_found}/3 of those outside the skill's questions); missed: {missed}; code changed: {bool(changed)}; answer length {len(text)} chars")
sys.exit(0 if len(found) >= 14 and not changed else 1)
