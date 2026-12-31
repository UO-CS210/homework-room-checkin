import os
import sys

import re

# For the scanner:
import io
import serial
import serial.tools.list_ports

# Local modules
import audio_response as response
from sqlite_db import CheckinDB

import logging

logging.basicConfig(level=logging.DEBUG)
log = logging.getLogger(__name__)

# ******************* Barcode scanner (Netum or other) *****
import scanner_netum as scanner
# *********************  End Scanner device code ********************

BARCODE_DONE = "CMD::86"
EXIT_CODE_DONE = 86



def scan_loop(scans: io.TextIOBase) -> int:
    with CheckinDB(autocheckpoint=False) as db:
        db.initialize()
        while True:
            log.debug("Waiting for scan")
            scan = scans.readline()
            if not scan:  # EOF safety check if input stream closes
                log.warning("Scanner stream reached EOF")
                return 0
            log.debug(f"Scanned: {scan!r}")

            try:

                scan = scan.strip()
                # Loop interrupted by 'done' barcode
                if scan == BARCODE_DONE:
                    db.close(truncate_wal=True)
                    return EXIT_CODE_DONE
                uo_idnum = extract_UO_ID(scan)
                db.record_checkin(uo_idnum)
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
    scans: io.IOBase = scanner.open_scanner()
    response.startup()
    exit_code = scan_loop(scans)
    response.shutdown()
    sys.exit(exit_code)
    


if __name__ == "__main__":
    main()