import csv
import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

DB_PATH = PROJECT_ROOT / os.environ["DB_PATH"]
CSV_PATH = PROJECT_ROOT / "csv" / "checkins.csv"


def export_csv():
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as conn:
        cursor = conn.execute("SELECT * FROM checkins")

        with open(CSV_PATH, "w", newline="") as f:
            writer = csv.writer(f)

            # Column headings
            writer.writerow([col[0] for col in cursor.description])

            # Database records
            writer.writerows(cursor)

    print(f"Exported database to {CSV_PATH}")


if __name__ == "__main__":
    export_csv()