"""Maintenance helpers."""
import subprocess


def disk_usage():
    out = subprocess.run("du -sk uploads", shell=True, capture_output=True, text=True)
    return out.stdout.split()[0]
