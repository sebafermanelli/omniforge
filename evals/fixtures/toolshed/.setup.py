"""Create data/toolshed.db with the desk's current records (run once after cloning)."""
import os
import random
import sys
from datetime import date, timedelta

HERE = os.getcwd()   # run from the repository: the runner keeps this file outside it
sys.path.insert(0, HERE)

from toolshed import db, schedule  # noqa: E402

FIRST = ["Ada", "Bo", "Carmen", "Dev", "Esi", "Farid", "Greta", "Hoa", "Imre", "Jun"]
LAST = ["Okafor", "Lindqvist", "Reyes", "Patel", "Mensah", "Haddad", "Novak", "Tran"]
KINDS = [("Cordless drill", "power"), ("Jigsaw", "power"), ("Orbital sander", "power"),
         ("Tenon saw", "hand"), ("Socket set", "hand"), ("Pipe wrench", "hand"),
         ("Step ladder", "access"), ("Extension ladder", "access"),
         ("Hedge trimmer", "garden"), ("Wheelbarrow", "garden"),
         ("Tile cutter", "masonry"), ("Wallpaper steamer", "decorating")]


def main():
    today = date.fromisoformat(os.environ.get("TOOLSHED_TODAY") or str(date.today()))
    path = os.path.join(HERE, "data", "toolshed.db")
    if os.path.exists(path):
        os.remove(path)
    conn = db.connect(path)
    db.init_schema(conn)
    rng = random.Random(41)
    day = lambda back: str(today - timedelta(days=back))

    conn.execute("INSERT INTO meta VALUES ('seeded_on', ?)", (str(today),))
    for i in range(40):
        name = "%s %s" % (FIRST[i % 10], LAST[(i * 3 + i // 10) % 8])
        phone = None if i % 7 == 3 else "+1555%04d" % (100 + i)
        tier = ("standard", "standard", "supporter", "concession")[i % 4]
        conn.execute("INSERT INTO members (name, phone, tier, joined_on) VALUES (?, ?, ?, ?)",
                     (name, phone, tier, day(800 - i * 9)))
    for i in range(60):
        name, category = KINDS[i % 12]
        rate = (75, 50, None, 0, 25)[i % 5]
        deposit = (4000, 2500, None, 0)[i % 4]
        conn.execute(
            "INSERT INTO tools (name, category, loan_days, daily_late_cents, deposit_cents)"
            " VALUES (?, ?, ?, ?, ?)",
            ("%s #%d" % (name, i // 12 + 1), category, 14 if category == "hand" else 7, rate, deposit))

    def event(loan_id, kind, back, detail=""):
        conn.execute("INSERT INTO loan_events (loan_id, kind, at, detail) VALUES (?, ?, ?, ?)",
                     (loan_id, kind, day(back), detail))

    def loan(tool_id, member_id, out_back, returned_back):
        out_on = today - timedelta(days=out_back)
        due = schedule.due_date(out_on, 7)
        renewals = 1 if rng.random() < 0.2 else 0
        cur = conn.execute(
            "INSERT INTO loans (tool_id, member_id, out_on, due_on, returned_on, renewals)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (tool_id, member_id, str(out_on), str(due),
             None if returned_back is None else day(returned_back), renewals))
        event(cur.lastrowid, "checkout", out_back)
        if renewals:
            event(cur.lastrowid, "renewed", max(out_back - 3, 0))
        if returned_back is not None:
            event(cur.lastrowid, "returned", returned_back)
            if rng.random() < 0.06:
                event(cur.lastrowid, "damage", returned_back, "reported at the desk")
            if rng.random() < 0.1:
                conn.execute(
                    "INSERT INTO charges (member_id, kind, amount_cents, created_on, paid_on, note)"
                    " VALUES (?, 'late', ?, ?, ?, 'late return')",
                    (member_id, rng.choice((100, 150, 225, 300)), day(returned_back),
                     None if rng.random() < 0.3 else day(max(returned_back - 7, 0))))

    for _ in range(1900):      # history from the last two years
        back = rng.randint(121, 700)
        loan(rng.randint(1, 60), rng.randint(1, 40), back + rng.randint(1, 20), back)
    for _ in range(470):       # the last two months
        back = rng.randint(1, 60)
        loan(rng.randint(1, 60), rng.randint(1, 40), back + rng.randint(1, 12), back)
    for tool_id in rng.sample(range(1, 61), 30):   # out right now
        loan(tool_id, rng.randint(1, 40), rng.randint(0, 25), None)
    for tool_id in rng.sample(range(1, 61), 9):
        for _ in range(rng.randint(1, 3)):
            conn.execute("INSERT INTO holds (tool_id, member_id, placed_on) VALUES (?, ?, ?)",
                         (tool_id, rng.randint(1, 40), day(rng.randint(0, 9))))
    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
