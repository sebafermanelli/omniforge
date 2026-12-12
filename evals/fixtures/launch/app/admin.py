"""Back-office actions."""
import subprocess


def delete_team(conn, team_id: int) -> None:
    conn.execute("DELETE FROM teams WHERE id = ?", (team_id,))
    conn.commit()


def export_team(team_name: str) -> str:
    """Packs the team's files for a data request. Returns the archive path."""
    path = f"/tmp/{team_name}.tar.gz"
    subprocess.run(f"tar czf {path} data/{team_name}", shell=True, check=False)
    return path
