# Check-in station: Raspberry Pi configuration and operations

_Last updated: 2026-12-29. Based on our setup conversation, not a fresh audit of the Pi._

## Purpose and current status

A Raspberry Pi 3 Model B runs a Python application that reads a Netum SA5 USB barcode scanner, extracts UO student IDs, and records check-ins in SQLite. The Mac is the development machine; Git and `uv` transfer and reproduce the software environment on the Pi.

**Verified working**
- Raspberry Pi OS Lite / Debian GNU/Linux 13 (trixie), Python 3.13.5, 64-bit ARM environment.
- Hostname `checkin`; SSH from the Mac using `ssh michal@checkin.local` on the home network.
- Anker USB-A 5V/3A supply with Micro-USB cable: `vcgencmd get_throttled` returned `0x0` after power cycling. Recheck with peripherals attached.
- Netum scanner: USB ID `26f1:d101`, Linux HID keyboard, `/dev/input/by-id/usb-usbd_USB_HID_KEYBOARD_000000-event-kbd` (event number may change).
- `sudo .venv/bin/python src/test_scanner.py` successfully returned a full scan including newline, before moving the checkout.
- `uv sync` succeeded after installing Python development headers; `evdev` imported in the project environment.
- Application checkout moved from `/home/michal/checkin` to `/opt/checkin`. Python launches from there under the service account, but scanner access is **not yet working** under that account.

**Not yet verified / incomplete**
- udev rule has **not** changed the scanner device's group from `input` to `checkin-scanner` as of the last test.
- Full scan-to-SQLite workflow as `checkin` user; persistent data permissions and paths.
- `systemd` service, automatic startup/restart, STOP barcode-triggered poweroff, and shutdown authorization.
- Scheduled CSV export and synchronization to another server.
- Audio acknowledgment (possible short duck quack on successful commit, distinct invalid/error sounds); no speaker connected/tested yet.

## Accounts and groups

| Identity | Role | Status |
|---|---|---|
| `michal` | SSH and maintenance administrator; existing `sudo` user | Confirmed member of `checkin-admin`; also currently member of `input` and other Pi groups |
| `checkin` | Noninteractive service account intended to run scanning application | Created, UID 999, primary group `checkin` (GID 985); added to `checkin-scanner` afterward, but recheck membership |
| `checkin-admin` | Future shared maintenance group | Created, GID 1002; `michal` is a member |
| `checkin-scanner` | Narrow permission to scanner event device | Created, GID 1003; `checkin` reportedly added |
| Additional administrator | Possibly department head, with separate login and `checkin-admin` membership | **Not created** |

Check:

```sh
id michal
id checkin
getent group checkin-admin
getent group checkin-scanner
getent passwd checkin
```

The `checkin` account was intended to have shell `/usr/sbin/nologin`; confirm with `getent passwd checkin`. Do not grant it unrestricted sudo or membership in the broad `input` group.

## Files and permissions

**Chosen layout**

```text
/opt/checkin/                  # Git checkout, maintained by administrators
    .git/
    .venv/                    # uv-managed environment, rebuild after moving
    pyproject.toml
    uv.lock
    .python-version           # Python 3.13 pin
    src/
        scanner_netum.py
        test_scanner.py
        ...
/var/lib/checkin/              # intended persistent service data
    db/
    csv/
```

The source checkout was moved to `/opt/checkin` because `/home/michal` is mode `0700` and cannot be traversed by the `checkin` service account. The proposed checkout ownership is `michal:checkin-admin`, with group write and setgid on directories for future shared administration. **Audit actual ownership and permissions before relying on this.** The virtual environment must be rebuilt after relocation; this was done or attempted during setup, and the Python executable was able to start.

The proposed persistent data layout is `/var/lib/checkin/{db,csv}`, owned by `checkin` and accessible to `checkin-admin`. **Verify these directories actually exist and their permissions before using them.** Setgid alone does not guarantee group-writable new files; a suitable umask/default ACL may be needed.

The Mac prototype originally used `db/` and `csv/` directories under the project root. When deploying, ensure `.env` and the code agree on absolute production paths, and that `checkin` can write there. Never commit `.env`, SQLite data, or generated CSVs.

Useful checks:

```sh
ls -ld /opt/checkin /opt/checkin/.venv /var/lib/checkin /var/lib/checkin/db /var/lib/checkin/csv
namei -l /opt/checkin/.venv/bin/python
```

## Routine software maintenance (once service is configured)

From your Mac:

```sh
ssh michal@checkin.local
```

On the Pi:

```sh
sudo systemctl stop checkin     # FUTURE: only after service is installed
cd /opt/checkin
git pull
uv sync
sudo systemctl start checkin    # FUTURE
systemctl status checkin        # FUTURE
```

Do **not** use `sudo git pull` or `sudo uv sync`; the checkout should be maintained as `michal` (or another authorized administrator). The production service should invoke `/opt/checkin/.venv/bin/python` directly rather than `uv run`, to avoid modifying the environment at startup. Before the service exists, run the standalone test manually as below.

The `uv.lock`, `pyproject.toml`, and `.python-version` files should be committed to Git. `evdev` is Linux-specific; `pyserial` is also imported by the scanner module. `python3-dev` was required on Debian 13 to build the native `evdev` extension (`Python.h` missing otherwise).

## Scanner hardware and Python test

Netum SA5 appears as USB HID keyboard `26f1:d101`. Previously observed stable symlink:

```text
/dev/input/by-id/usb-usbd_USB_HID_KEYBOARD_000000-event-kbd
```

The Linux reader in `src/scanner_netum.py` uses `evdev`, searches by vendor/product ID, grabs the device exclusively, decodes Shift and keypresses, and returns one line when Enter or keypad Enter arrives. A bug was corrected: use `evdev.categorize(event)`, **not** `evdev.ecodes.categorize(event)`. Another robustness fix is to initialize `self._closed = True` at the very start of the reader constructor, so failed construction does not produce an exception in `close()`.

Standalone test:

```sh
cd /opt/checkin
sudo /opt/checkin/.venv/bin/python src/test_scanner.py  # diagnostic only, root
# Desired eventual test, without root:
sudo -u checkin /opt/checkin/.venv/bin/python src/test_scanner.py
```

Expected output after a scan: `Received: '...\n'`. Do not put actual student identifiers in public logs or repositories. Ctrl+C exits the test.

### Current blocker: udev permissions

A rule was created in `/etc/udev/rules.d/70-checkin-scanner.rules`. Original form:

```udev
SUBSYSTEM=="input", KERNEL=="event*", ATTRS{idVendor}=="26f1", ATTRS{idProduct}=="d101", GROUP="checkin-scanner", MODE="0660"
```

After examining `udevadm info -a`, the proposed revision was:

```udev
SUBSYSTEM=="input", KERNEL=="event*", ATTRS{id/vendor}=="26f1", ATTRS{id/product}=="d101", GROUP="checkin-scanner", MODE="0660"
```

The `id/vendor` and `id/product` attributes were seen together on the scanner's `input2` parent. **But the last observed permissions still were `crw-rw---- root input`, not `root checkin-scanner`.** Do not mark this resolved.

Next diagnostic steps (no blind changes):

```sh
cat /etc/udev/rules.d/70-checkin-scanner.rules
id checkin
ls -lL /dev/input/by-id/usb-usbd_USB_HID_KEYBOARD_000000-event-kbd
sudo udevadm test "$(udevadm info -q path -n /dev/input/by-id/usb-usbd_USB_HID_KEYBOARD_000000-event-kbd)" 2>&1 | grep -E 'checkin|GROUP|rules'
```

Inspect which rules match and which group assignment wins. If editing a rule, reload with `sudo udevadm control --reload-rules`, then unplug/replug the scanner and inspect actual device permissions. A late-numbered rule such as `99-checkin-scanner.rules` was suggested as a possible fix but not confirmed. Do not assume the event device is always `/dev/input/event2`.

## SQLite and CSV conventions

- Store timestamps as explicit UTC ISO 8601 text using SQLite default:

  ```sql
  timestamp TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
  ```

- `CREATE TABLE IF NOT EXISTS` does not alter an existing table. During prototyping, recreate the test database if changing its schema, but **never delete real records without a backup**.
- The scan loop extracts a UO ID with a pattern of `95` followed by seven digits and writes `raw_scan` and `student_id`. Successful insertion should be acknowledged only **after the transaction commits**.
- CSV export should preserve timestamps unchanged and ideally write to a temporary file in the same directory, then atomically replace the published CSV using `os.replace()`.
- Planned: periodically export a complete CSV and synchronize outward to another server. Sync tool and service/timer are **not yet configured**.

## Startup, stopping, shutdown

**Currently:** There is no confirmed installed `checkin.service`. Do not assume powering on automatically starts the Python application.

**Planned operating model:** Pi running normally means it is scanning. A special barcode such as `CHECKIN:SHUTDOWN` should cause an orderly OS shutdown. The scan loop should return a distinct reason for intentional shutdown; unexpected EOF or crashes should cause a nonzero exit so `systemd` can restart the application. The shutdown request needs narrowly scoped authorization; do not run the entire application as root. All of this is **design, not yet implemented**.

**Safe manual shutdown now:**

```sh
sudo poweroff
```

SSH will disconnect. Wait until the green activity LED stops before unplugging. To restart without unplugging: `sudo reboot`. Avoid pulling power while the filesystem or SQLite is active.

**Planned service controls, after setup:**

```sh
sudo systemctl stop checkin
sudo systemctl start checkin
sudo systemctl restart checkin
systemctl status checkin
journalctl -u checkin -n 100 --no-pager
```

Suggested service design: run as `User=checkin`, from `/opt/checkin`, with `Restart=on-failure` and a short restart delay. Confirm scanner permissions and database paths before enabling automatic startup.

## User feedback and physical setup

- Scanner's built-in beep confirms barcode decoding, **not** database acceptance.
- Preferred direction: a short duck-quack success sound (Oregon Ducks mascot), distinct error tones for invalid ID and database failure; optional startup-ready indication.
- Avoid custom GPIO wiring. Pi 3 has a 3.5 mm analog audio output; try scavenged powered speakers, or inexpensive Creative Pebble-style powered speakers. No audio hardware/software integration verified yet.
- The Pi's original Model 3 B Wi-Fi is 2.4 GHz. Home Wi-Fi and `checkin.local` SSH work. University network access may require Ethernet or institutional device registration; not yet tested.

## Suggested next milestones

1. Diagnose udev rule ordering/matching; confirm `root:checkin-scanner` on scanner event device.
2. Run `src/test_scanner.py` successfully as `checkin` without root.
3. Verify `/var/lib/checkin` permissions, `.env` paths, and scan-to-SQLite writes as `checkin`.
4. Implement and test shutdown barcode semantics without actually powering off the development Mac.
5. Install and test `systemd` service, including failure recovery and controlled shutdown.
6. Add audible acknowledgments, CSV export timer, and outbound synchronization.
7. Document university network setup and add a second administrator when needed.
