# Check-in station: Raspberry Pi configuration and operations

_Last updated: 2026-12-29. Based on our setup conversation, not a fresh audit of the Pi._

## Purpose and current status

A Raspberry Pi 3 Model B runs a Python application that reads a Netum SA5 USB barcode scanner, extracts UO student IDs, and records check-ins in SQLite. The Mac is the development machine; Git and `uv` transfer and reproduce the software environment on the Pi.

**Verified working**
- Raspberry Pi OS Lite / Debian GNU/Linux 13 (trixie), Python 3.13.5, 64-bit ARM environment.
- Hostname `checkin`; SSH from the Mac using `ssh michal@checkin.local` on the home network.
- Anker USB-A 5V/3A supply with Micro-USB cable: `vcgencmd get_throttled` returned `0x0` after power cycling. Recheck with peripherals attached.
  - An "official" Raspberry Pi 3 power supply (2.5A, 5.1V) has been located.  TBD: Test for underpower with all peripherals attached, including during a scan.
- Netum scanner: USB ID `26f1:d101`, Linux HID keyboard, `/dev/input/by-id/usb-usbd_USB_HID_KEYBOARD_000000-event-kbd` (event number may change).
- `sudo .venv/bin/python src/test_scanner.py` successfully returned a full scan including newline, before moving the checkout.
- `uv sync` succeeded after installing Python development headers; `evdev` imported in the project environment.
- Application checkout moved from `/home/michal/checkin` to `/opt/checkin`. Scanner test now succeeds as unprivileged `checkin` service account.
- Full `checkin.py` application run as `checkin` produced success and invalid-format audio responses.

**Not yet verified / incomplete**
- SQLite records and UTC timestamps after the full application test; persistent data permissions and paths.
- CSV export on Mac and Pi, including consistency and atomic publication.
- `systemd` service, automatic startup/restart, STOP barcode-triggered poweroff, and shutdown authorization.
- Scheduled CSV export and synchronization to another server.
- Audio success (quack) and invalid-format failure sounds **were heard** from the running Pi application; database commit timing relative to sound still needs checking.

## Accounts and groups

| Identity | Role | Status |
|---|---|---|
| `michal` | SSH and maintenance administrator; existing `sudo` user | Confirmed member of `checkin-admin`; also currently member of `input` and other Pi groups |
| `checkin` | Noninteractive service account intended to run scanning application | Created, UID 999, primary group `checkin` (GID 985); confirmed member of `checkin-scanner` and `audio` |
| `checkin-admin` | Future shared maintenance group | Created, GID 1002; `michal` is a member |
| `checkin-scanner` | Narrow permission to scanner event device | Created, GID 1003; `checkin` membership verified |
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

### Resolved: scanner udev permissions

The original `/etc/udev/rules.d/70-checkin-scanner.rules` matched, but Raspberry Pi OS's `/usr/lib/udev/rules.d/99-com.rules` later reassigned the device to group `input`. `udevadm test` showed both assignments. The rule was renamed to **`/etc/udev/rules.d/99-z-checkin-scanner.rules`**, so its assignment runs last:

```udev
SUBSYSTEM=="input", KERNEL=="event*", ATTRS{id/vendor}=="26f1", ATTRS{id/product}=="d101", GROUP="checkin-scanner", MODE="0660"
```

After reloading udev rules and physically unplugging/reconnecting the scanner, the real device showed:

```text
crw-rw---- 1 root checkin-scanner ...
```

Successful non-root test:

```sh
sudo -u checkin /opt/checkin/.venv/bin/python /opt/checkin/src/test_scanner.py
```

It returned a complete test barcode with trailing newline. The event number may change; use the `/dev/input/by-id/...` symlink for checks. To verify later:

```sh
id checkin
ls -lL /dev/input/by-id/usb-usbd_USB_HID_KEYBOARD_000000-event-kbd
```

If rules change, use `sudo udevadm control --reload-rules` and reconnect the scanner. `udevadm test` shows rule order but does not itself apply permissions.

### Resolved: audio device access

The Python `sounddevice` package initially failed to import because the system PortAudio library was absent. Installed:

```sh
sudo apt install libportaudio2
```

PortAudio then loaded, but showed no devices under `checkin`. ALSA's `aplay -l` showed `card 0: Headphones [bcm2835 Headphones]` and HDMI audio. Added the service account to the standard `audio` group:

```sh
sudo usermod -aG audio checkin
```

Afterward, `sounddevice.query_devices()` as `checkin` listed `bcm2835 Headphones`, `sysdefault`, `default`, and `dmix`. Running the full application produced audible quack and invalid-format failure sounds. This verifies playback, **not yet the database contents or that playback occurs strictly after commit**.

## SQLite and CSV conventions

- Store timestamps as explicit UTC ISO 8601 text using SQLite default:

  ```sql
  timestamp TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
  ```

- `CREATE TABLE IF NOT EXISTS` does not alter an existing table. During prototyping, recreate the test database if changing its schema, but **never delete real records without a backup**.
- The scan loop extracts a UO ID with a pattern of `95` followed by seven digits and writes `raw_scan` and `student_id`. Successful insertion should be acknowledged only **after the transaction commits**.
    - The loop is now interrupted by a special barcode "CMD::86".  Return status 86 from the scan loop function triggers main program to exit with code 86, which the script running the checkin app can interpret as a command to shut down the Pi. 
- CSV export should preserve timestamps unchanged and ideally write to a temporary file in the same directory, then atomically replace the published CSV using `os.replace()`.
- Planned: periodically export a complete CSV and synchronize outward to another server. Sync tool and service/timer are **not yet configured**.

### CSV consistency and atomic delivery: review next session

Three separate guarantees need consideration:

1. **Consistent SQLite read:** A `SELECT` inside a read transaction provides a coherent snapshot, even if scans write concurrently. Verify transaction behavior in the actual export code. SQLite coordinates readers/writers; journal mode (rollback journal vs WAL) affects whether a reader briefly delays a writer. WAL generally allows concurrent reads and writes, though long-lived readers can delay checkpoints.
2. **Atomic local CSV publication:** Write a complete CSV to a temporary file **in the destination directory**, flush/close it, then use `os.replace(temp_path, final_path)`. A reader sees the old or new complete file, not a half-written file. Add cleanup on exception; for power-loss durability, consider `fsync` on file and containing directory.
3. **Atomic transfer to another host:** Copy/synchronize to a temporary name on the **destination filesystem**, verify success, then rename into place there. A local atomic rename alone does not guarantee a remote reader sees an atomic update. Exact method depends on whether transfer is via `rsync`/SSH, Syncthing, or a university-managed share; verify the destination semantics.

These are **design notes**, not yet implemented or tested. The Mac CSV export test is planned before the Pi test.

## Startup, stopping, shutdown

**Currently:** There is no confirmed installed `checkin.service`. Do not assume powering on automatically starts the Python application.

**Planned operating model:** Pi running normally means it is scanning. A special barcode such as `CHECKIN:SHUTDOWN` should cause an orderly OS shutdown. The scan loop should return a distinct reason for intentional shutdown; unexpected EOF or crashes should cause a nonzero exit so `systemd` can restart the application. The shutdown request needs narrowly scoped authorization; do not run the entire application as root. All of this is **design, not yet implemented**.
    - 31 December, shutdown barcode "CMD::86" will is recognized by the Python program as a signal to terminate and return code 86 to invoking process. 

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
- **Verified:** Running the application on the Pi as `checkin` plays a duck-quack sound for a valid-format scan and a mechanical failure sound for an invalid-format scan. Confirm the success sound follows a committed SQLite write.
- Avoid custom GPIO wiring. The Pi 3 analog 3.5 mm output is working; a permanent speaker arrangement is still a physical setup decision. A separate database-error sound and startup-ready signal remain optional ideas.
- The Pi's original Model 3 B Wi-Fi is 2.4 GHz. Home Wi-Fi and `checkin.local` SSH work. University network access may require Ethernet or institutional device registration; not yet tested.
  - Tested December 30 at UO.  Confirmed that both office Linux box (Antar in room 243) and Pi connected by ethernet in room 120 are on subnet 6, with Antar able to reach the Pi as "checkin.local".  `ssh` from Antar to Checkin successful, with `poweroff` command issued through `ssh`. 

## Suggested next milestones

1. Verify successful scans create the expected SQLite rows and UTC timestamps; confirm `/var/lib/checkin` permissions and `.env` paths.
2. Test CSV export on the Mac, then on the Pi as `checkin`; inspect snapshot consistency and local atomic replacement.
3. Choose and test atomic delivery to the remote host.
4. Implement and test shutdown barcode semantics without actually powering off the development Mac.
   - Documentation says MacOS does not have "poweroff" command, but does have "shutdown" as on linux.  Thus a script that uses "poweroff" will not accidentally shut down the current MacOS development machine, although it's a sketchy development practice to depend on that.   Resolved:  The Python program returns code 86 when it reads a special QR code.  Shutdown will be handled by the invoking process. 
5. Install and test `systemd` service, including failure recovery and controlled shutdown.
6. Configure scheduled CSV exports and outbound synchronization.
7. Document university network setup and add a second administrator when needed.
