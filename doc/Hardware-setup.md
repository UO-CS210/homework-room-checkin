# Checkin appliance hardware setup

## Parts

![Materials](img/hardware.jpg)
The checkin appliance hardware consists of

- (1) Raspberry Pi model 3b, equipped with a 32G micro-SD card
  containing the operating system and checkin software.
    - (1a) Raspberry Pi power supply. This power supply provides 2 amps
      at 5 volts over a USB micro connection, which
      plugs into a matching connector on the side of the Pi. Common USB
      power supplies with lower capacity will _not_
      work; the full 2A is needed for the Pi and its accessories.
- (2) Netum A5 barcode scanner.
    - (2a)  The scanner connects to the Pi with a USB-A connector, which
      should be connected to one of the USB-A ports
      at one end of the Pi. It doesn't matter which USB port it is
      connected to. This USB connection provides power to
      the scanner as well as communication.
- (3) Powered speaker and _two_ associated cables.
    - (3a) power supply has a cable that terminates in a sort of banana
      plug that attaches to the back of the speaker
    - (3b) speaker cable terminates in a 3.5mm TRRS jack, which plugs
      into the side of the Pi.
- (4) Standard Cat-5 ethernet cable, which plugs into the same end of
  the Pi as the scanner cable. The other end of the
  Cat-5 cable should be plugged into an active ethernet jack in
  Deschutes Hall.

Note that you need 2 AC outlets (so you might need a power strip) and
one RJ 45 ethernet jack connected to the campus
network. The RJ 45 ethernet jack on the counter near the entrance to
room 120 has been tested and is known to be good.
Others will probably work as well, as most jacks in Deschutes seem to
connect to the same subnet 6. The Pi does _not_
connect to the campus wireless network.

The Pi is passively air-cooled. Do not place the runnning Pi in a small
enclosure without adequate ventilation.

## Morning power on

All the cables except power to the Pi should be connected before
powering up. I suggest leaving the USB micro connector (1a)
attached to the Pi, but plugging in that power supply last,
or using a power strip to power on everything at once. 

Upon power
up, the Pi will start the scanning software. This
may take a couple minutes. The green LED in the Pi indicates I/O
activity on the SD card, so when the green LED stays
off for a few seconds, the Pi is probably running. You will hear:

- A high-pitched startup sound directly from the scanner
- A tinkly chime from the speaker, indicating the software is running
  and ready to scan. This _could_ overlap the
  scanner startup sound, but will usually come slightly later.

If you use a power strip, it is ok to use the power strip switch to
provide power to all components at once.

Scan an ID card to confirm successful startup. You should hear a quack
when a valid UO ID card is scanned. Scanning
a barcode or QR code which does not contain a UO ID# starting with 95
should produce a mechanical sound that indicates
a failed scan.

After this, the system should run continuously until it is powered off
overnight.

## Evening power off

Although database processing on the Pi _should_ be robust to power
outages, it is much better to follow these steps in
order:

- Scan the special "shut down" QR code
- Wait 30 seconds
- Unplug the Pi power supply (1). You may also want to push the power
  button on the speaker. 
