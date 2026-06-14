import os
import sqlite3
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

DATA_DIR = Path(os.environ.get("POS_DATA_DIR", Path(__file__).resolve().parent / "data"))
BACKUP_DIR = DATA_DIR / "backups"
BACKUP_DIR.mkdir(exist_ok=True, parents=True)

interval_minutes = int(os.environ.get("BACKUP_INTERVAL_MINUTES", 60))
retention_days = int(os.environ.get("BACKUP_RETENTION_DAYS", 7))

DB_FILE = DATA_DIR / "pos.db"


def cleanup_backups():
    threshold = datetime.now(timezone.utc) - timedelta(days=retention_days)
    for backup_file in BACKUP_DIR.glob("pos_backup_*.db"):
        try:
            mtime = datetime.fromtimestamp(backup_file.stat().st_mtime, timezone.utc)
            if mtime < threshold:
                backup_file.unlink()
        except OSError:
            pass


def create_backup():
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    backup_file = BACKUP_DIR / f"pos_backup_{timestamp}.db"
    if DB_FILE.exists():
        with sqlite3.connect(DB_FILE) as source_conn:
            with sqlite3.connect(backup_file) as target_conn:
                source_conn.backup(target_conn)


if __name__ == "__main__":
    while True:
        try:
            create_backup()
            cleanup_backups()
        except Exception:
            pass
        time.sleep(interval_minutes * 60)
