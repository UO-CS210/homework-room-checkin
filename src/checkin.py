import os
import sys
import sqlite3
from pathlib import Path
from dotenv import load_dotenv
from contextlib import closing
import re

# For the scanner:
import io
import serial
import serial.tools.list_ports

# Local modules
import audio_response as response

import logging
logging.basicConfig(level=logging.DEBUG)
log = logging.getLogger(__name__)

# ******************* Barcode scanner (Netum or other) *****
import scanner_netum as scanner
# *********************  End Scanner device code ********************

# ************** SQLite **********************
"""
SQLite section:  Some parts of this section are specific
to SQLite and will require minor rewrites if another SQL
database (or another storage solution, such as raw files)
are substituted for SQLite.  
Design notes: 
  - SQLite database is a single Unix file.  SQLite provides
    transactional semantics including durability and concurrency
    control.  SQLite does not provide very fine grain locking ... 
    another application running SQLite can lock the whole file. 
  - To dump database to CSV periodically from another Python program,
     we must  (TBD)   
"""
# Configuration
load_dotenv()
assert os.environ["DB_PATH"], "DB_PATH environment variable not set"
DB_PATH = Path(os.environ["DB_PATH"])

def sql_connect():
    """Open a connection to the database."""
    return sqlite3.connect(DB_PATH)


def sql_initialize_database():
    """Create the database table if it doesn't exist."""
    with sql_connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS checkins (
                id INTEGER PRIMARY KEY,
                raw_scan TEXT NOT NULL,
                student_id TEXT NOT NULL,
                timestamp TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
            )
        """)

def sql_write_record(scan, id):
    with closing(sql_connect()) as conn:
        with conn:
            conn.execute("""
                INSERT INTO checkins (raw_scan, student_id)
                VALUES (?, ?)
            """, (scan, id))

# *******************  End SQLite **************************


def scan_loop(scans: io.TextIOBase):
    while True:
        log.info(f"Waiting for scan")
        scan = scans.readline()
        log.debug(f"Scanned: {scan}")

        try:
            scan = scan.strip()
            uo_idnum = extract_UO_ID(scan)
            sql_write_record(scan, uo_idnum)
            response.success()
        except ValueError:
            log.warning(f"Did not recognize UO id (95xxxxxxx) in |{scan}|")
            response.failure()



def extract_UO_ID(line: str) -> str:
    pat_UO_ID = r"(?<!\d)95\d{7}(?!\d)"
    uo_idnum = re.search(pat_UO_ID, line)
    if uo_idnum:
        return uo_idnum.group(0)
    raise ValueError(f"Did not recognize UO ID in |{line}|")




def main():
    sql_initialize_database()
    scans: io.IOBase = scanner.open_scanner()

    scan_loop(scans)


if __name__ == "__main__":
    main()