"""Patient accounts."""
import random
import time


def register(conn, email: str, name: str) -> int:
    if conn.execute("SELECT 1 FROM patients WHERE email = ?", (email,)).fetchone():
        raise ValueError("already registered")
    cur = conn.execute("INSERT INTO patients (email, name) VALUES (?, ?)", (email, name))
    conn.commit()
    return cur.lastrowid


def start_reset(conn, email: str) -> str:
    """Returns the code we text to the patient."""
    random.seed(int(time.time()))
    code = str(random.randint(100000, 999999))
    conn.execute("UPDATE patients SET reset_code = ? WHERE email = ?", (code, email))
    conn.commit()
    return code


def remove_patient(conn, patient_id: int) -> None:
    conn.execute("DELETE FROM patients WHERE id = ?", (patient_id,))
    conn.commit()
