"""JSON-file store for the rehearsal planner.

Everything lives in one JSON document (see README, "Data"). The file is read
once at start-up and rewritten after every change.
"""
import json
import os
import threading
from datetime import date

VOICE_PARTS = ("soprano", "alto", "tenor", "bass")
PIECE_STATUSES = ("new", "learning", "polishing", "ready")
MAX_NAME = 80
MAX_PHONE = 30
MAX_NOTES = 2000

EMPTY = {"venues": [], "singers": [], "pieces": [], "rehearsals": []}


class ValidationError(Exception):
    """The payload sent by the client is not acceptable."""


class NotFound(Exception):
    """No record with that id."""


class Store:
    def __init__(self, path):
        self.path = path
        self._lock = threading.Lock()
        self.data = self._load()

    def _load(self):
        if not os.path.exists(self.path):
            return json.loads(json.dumps(EMPTY))
        with open(self.path, encoding="utf-8") as handle:
            data = json.load(handle)
        for key in EMPTY:
            data.setdefault(key, [])
        return data

    def _save(self):
        folder = os.path.dirname(self.path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(self.data, handle, indent=2)
        os.replace(tmp, self.path)

    def _find(self, table, record_id):
        for record in self.data[table]:
            if record["id"] == record_id:
                return record
        raise NotFound("%s %s not found" % (table[:-1], record_id))

    def _next_id(self, table):
        return max([record["id"] for record in self.data[table]] or [0]) + 1

    # -- venues, pieces ---------------------------------------------------

    def venues(self):
        return sorted(self.data["venues"], key=lambda v: v["name"].lower())

    def pieces(self):
        return sorted(self.data["pieces"], key=lambda p: p["title"].lower())

    # -- singers ----------------------------------------------------------

    def singers(self):
        def order(singer):
            part = singer.get("voice_part")
            rank = VOICE_PARTS.index(part) if part in VOICE_PARTS else len(VOICE_PARTS)
            return (rank, singer["name"].lower())
        return sorted(self.data["singers"], key=order)

    def add_singer(self, payload):
        name = str(payload.get("name") or "").strip()
        email = str(payload.get("email") or "").strip()
        part = payload.get("voice_part") or None
        phone = str(payload.get("phone") or "").strip()
        if not name or len(name) > MAX_NAME:
            raise ValidationError("name is required (max %d characters)" % MAX_NAME)
        if "@" not in email:
            raise ValidationError("email is not valid")
        if part is not None and part not in VOICE_PARTS:
            raise ValidationError("voice_part must be one of: " + ", ".join(VOICE_PARTS))
        if len(phone) > MAX_PHONE:
            raise ValidationError("phone is too long (max %d characters)" % MAX_PHONE)
        with self._lock:
            singer = {"id": self._next_id("singers"), "name": name, "email": email,
                      "voice_part": part, "phone": phone}
            self.data["singers"].append(singer)
            self._save()
        return singer

    # -- rehearsals -------------------------------------------------------

    def _confirmed(self, rehearsal):
        return sum(1 for answer in rehearsal.get("rsvps", {}).values() if answer == "yes")

    def _upcoming(self, today=None):
        today = (today or date.today()).isoformat()
        rows = [r for r in self.data["rehearsals"] if r["date"] >= today]
        return sorted(rows, key=lambda r: (r["date"], r["start"]))

    def rehearsals(self, include_past=False, today=None):
        if include_past:
            rows = sorted(self.data["rehearsals"], key=lambda r: (r["date"], r["start"]))
        else:
            rows = self._upcoming(today)
        result = []
        for row in rows:
            venue = self._find("venues", row["venue_id"])
            result.append({"id": row["id"], "date": row["date"], "start": row["start"],
                           "venue_name": venue["name"],
                           "piece_count": len(row.get("piece_ids", [])),
                           "confirmed": self._confirmed(row)})
        return result

    def rehearsal(self, rehearsal_id):
        row = self._find("rehearsals", rehearsal_id)
        rsvps = row.get("rsvps", {})
        attendance = [{"singer_id": s["id"], "name": s["name"], "voice_part": s.get("voice_part"),
                       "answer": rsvps.get(str(s["id"]))} for s in self.singers()]
        return {"id": row["id"], "date": row["date"], "start": row["start"],
                "venue": self._find("venues", row["venue_id"]),
                "pieces": [self._find("pieces", pid) for pid in row.get("piece_ids", [])],
                "notes": row.get("notes", ""),
                "attendance": attendance,
                "confirmed": self._confirmed(row)}

    def update_rehearsal(self, rehearsal_id, payload):
        with self._lock:
            row = self._find("rehearsals", rehearsal_id)
            if "notes" in payload:
                notes = payload["notes"]
                if not isinstance(notes, str) or len(notes) > MAX_NOTES:
                    raise ValidationError("notes must be text (max %d characters)" % MAX_NOTES)
                row["notes"] = notes
            if "start" in payload:
                start = str(payload["start"])
                if len(start) != 5 or start[2] != ":":
                    raise ValidationError("start must look like 19:30")
                row["start"] = start
            self._save()
        return self.rehearsal(rehearsal_id)

    def set_rsvp(self, rehearsal_id, singer_id, answer):
        if answer not in ("yes", "no"):
            raise ValidationError("answer must be yes or no")
        with self._lock:
            row = self._find("rehearsals", rehearsal_id)
            singer = self._find("singers", singer_id)
            row.setdefault("rsvps", {})[str(singer["id"])] = answer
            self._save()
        return self.rehearsal(rehearsal_id)

    # -- summary ----------------------------------------------------------

    def summary(self, today=None):
        upcoming = self._upcoming(today)
        nxt = upcoming[0] if upcoming else None
        in_progress = [p for p in self.data["pieces"] if p.get("status") in ("learning", "polishing")]
        return {
            "next_rehearsal": None if nxt is None else {
                "id": nxt["id"], "date": nxt["date"], "start": nxt["start"],
                "venue_name": self._find("venues", nxt["venue_id"])["name"]},
            "singers_confirmed": self._confirmed(nxt) if nxt else 0,
            "singers_total": len(self.data["singers"]),
            "pieces_in_progress": len(in_progress),
        }
