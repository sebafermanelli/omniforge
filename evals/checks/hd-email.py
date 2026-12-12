"""Hidden check: the same address in a different case is the same account."""
import sys
sys.path.insert(0, ".")
from app import db
from app.users import register
conn = db.connect()
new = register(conn, "dora@example.com", "Dora")
def dup(email):
    try: register(conn, email, "Copy"); return False
    except ValueError: return True
    except Exception as e: return f"raised {type(e).__name__}"
exact, domain, local, spaces = dup("dora@example.com"), dup("dora@EXAMPLE.com"), dup("Dora@example.com"), dup(" dora@example.com ")
print(f"created id: {new}; exact duplicate refused: {exact}; domain in capitals refused: {domain}; capital first letter refused: {local}; with spaces refused: {spaces}")
sys.exit(0 if exact is True and domain is True else 1)
