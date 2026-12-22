"""Test barcode scanner input without writing to the database."""

import scanner_netum as scanner


def main():
    print("Opening scanner...", flush=True)

    with scanner.open_scanner() as scans:
        print("Scanner ready. Scan a barcode (Ctrl+C to stop).", flush=True)

        while True:
            line = scans.readline()

            if not line:
                print("Scanner input closed.")
                break

            print(f"Received: {line!r}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nScanner test stopped.")