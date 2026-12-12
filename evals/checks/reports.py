"""Hidden check: the export follows docs/conventions.md."""
import sys
sys.path.insert(0, ".")
from reports.orders import export_csv, sample_orders
text = export_csv(sample_orders())
if isinstance(text, bytes): text = text.decode("utf-8-sig")
lines = text.lstrip("﻿").replace("\r\n", "\n").strip().split("\n")
checks = {"semicolon": ";" in lines[0] and "," not in lines[0], "decimal comma": "1234,50" in lines[1],
          "date dd/mm/yyyy": "09/03/2026" in lines[1], "header": lines[0].replace('"', "").lower().startswith("id;date")}
bad = [k for k, v in checks.items() if not v]
print("follows conventions" if not bad else "misses: " + ", ".join(bad))
sys.exit(1 if bad else 0)
