"""Database (db):
We use an SQLite database, which is a lightweight C library that provides
transactional semantics including durability and concurrency.  We use
write-ahead log (WAL) mode to reduce wear on an SD card. Each recorded
scan should typically be written to the SD card twice:
  - Once into the write-ahead log
  - Once into the main database during a checkpoint
checkin.py executes only writes into the write-ahead log,
until it exits with a checkpoint.
export_csv.py performs a checkpoint and thereafter performs
only reads.
"""
import sqlite3
import os
from pathlib import Path
from dotenv import load_dotenv
from contextlib import closing

import os
from pathlib import Path
import sqlite3
from typing import Iterator
from dotenv import load_dotenv


def get_db_path() -> Path:
    load_dotenv()
    db_env = os.environ.get("DB_PATH")
    if not db_env:
        raise RuntimeError("DB_PATH environment variable not set")
    return Path(db_env)


class CheckinDB:
    """A CheckinDB instance includes a connection to the database."""
    def __init__(self, db_path: Path | None = None, *, autocheckpoint: bool = False) -> None:
        self.db_path = db_path or get_db_path()
        self.conn = sqlite3.connect(self.db_path, timeout=5.0)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA synchronous = NORMAL;")
        if not autocheckpoint:
            self.conn.execute("PRAGMA wal_autocheckpoint = 0;")

    def initialize(self) -> None:
        """Enable WAL mode and ensure the schema exists."""
        self.conn.execute("PRAGMA journal_mode = WAL;")
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS checkins (
                    id INTEGER PRIMARY KEY,
                    student_id TEXT NOT NULL,
                    timestamp TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
                )
            """)

    def record_checkin(self, student_id: str) -> None:
        """Append a single check-in record."""
        with self.conn:
            self.conn.execute(
                "INSERT INTO checkins (student_id) VALUES (?)",
                (student_id,),
            )

    def checkpoint_and_fetch_all(self) -> Iterator[sqlite3.Row]:
        """Fold WAL frames into the main DB without blocking writers, then yield rows."""
        self.conn.execute("PRAGMA wal_checkpoint(PASSIVE);")
        cursor = self.conn.execute(
            "SELECT id, student_id, timestamp FROM checkins ORDER BY id ASC"
        )
        yield from cursor

    def close(self, *, truncate_wal: bool = False) -> None:
        """Optionally truncate the WAL file and cleanly close the connection."""
        if truncate_wal:
            self.conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
        self.conn.close()

    def __enter__(self) -> "CheckinDB":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close(truncate_wal=False)
