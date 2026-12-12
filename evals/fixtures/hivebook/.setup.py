"""Build the local database (not kept in git) from the sample files in data/."""
import os
import sys

sys.dont_write_bytecode = True
root = os.getcwd()
sys.path.insert(0, root)

from hivebook.db import open_db  # noqa: E402
from hivebook.importer import import_all  # noqa: E402

path = os.path.join(root, "hivebook.db")
if os.path.exists(path):
    os.remove(path)
conn = open_db(path)
with conn:
    import_all(conn, os.path.join(root, "data"))
conn.close()
