"""Creates the local state git does not hold: the demo database and a media folder.

Run from the repository root (it uses the current directory).
"""
import os
import shutil
import subprocess

root = os.getcwd()
os.makedirs(os.path.join(root, "media", "covers"), exist_ok=True)
node = shutil.which("node")
if node and not os.path.exists(os.path.join(root, "data", "castbarn.db")):
    subprocess.run(
        [node, "--disable-warning=ExperimentalWarning", os.path.join("scripts", "seed.js")],
        cwd=root,
        check=False,
    )
