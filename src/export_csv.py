"""Dump SQLite database to CSV file.
We will place checkins.csv into the same directory
as the SQL file, based on paths in .env


"""


import csv
import os
import pathlib
from dotenv import load_dotenv

from sqlite_db import CheckinDB

import logging
logging.basicConfig(level=logging.DEBUG)
log = logging.getLogger(__name__)

load_dotenv()
db_env = os.environ.get("DB_PATH")
if not db_env:
    raise RuntimeError("DB_PATH environment variable not set")

DB_PATH = pathlib.Path(db_env)
TMP_PATH = DB_PATH.with_name("checkins.csv.tmp")
CSV_PATH = DB_PATH.with_name("checkins.csv")

log.debug(f"DB_PATH: {DB_PATH}, TMP_PATH: {TMP_PATH}, CSV_PATH: {CSV_PATH}")


def export_csv():
    try:
        with CheckinDB(autocheckpoint=True) as db:
            with open(TMP_PATH, "w", newline="") as f:
                writer = csv.writer(f)
                # Headers
                writer.writerow(["tx","UOID","Time"])
                # Database records
                writer.writerows(db.checkpoint_and_fetch_all())
        os.replace(TMP_PATH, CSV_PATH)
        print(f"Exported database to {CSV_PATH}")
    except Exception as e:
        # Not sure what to anticipate here
        raise e



if __name__ == "__main__":
    export_csv()