"""Generate special QR code to control checkin scanner.
Initially there's only one, the "shutdown" code, which is "CMD::86".
You could do this with any of several web services instead, but we
might as well have a building block in case we need more of this later.
"""

import segno

# Parameters make a small QR code with maximum error correction
qr = segno.make("CMD::86", error="H")
qr.save("cmd_shutdown.svg", scale=10)