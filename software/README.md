# Software

`firmware/` – nRF52840 firmware in **CircuitPython** (to come): reads the TMAG5273 angle and the rotor pulse rate (TMR switch),
plus the accelerometer (heel/pitch) and the BMP390 (pressure, temperature), and sends the values over BLE.

Hardware notes for the firmware (PCB-04, see `../electronics/`):
- I²C: SDA P1.11, SCL P0.10. P0.10 is NFC2: set UICR NFCPINS to GPIO (`CONFIG_NFCT_PINS_AS_GPIOS`).
- TMAG5273A1 at 0x35, polled (INT not connected); use the **80 mT** X/Y range (up to ~51 mT at the element).
- LIS2DW12 at 0x19, INT1 on P0.02. BMP390 at 0x77 (SDO high). TMR latch output on P1.09 (one edge per half turn).
- No 32.768 kHz crystal: low-frequency clock from the internal RC (LFRC, calibrated); in the CircuitPython board
  definition `BOARD_HAS_32KHZ_XTAL = 0`.

## Flashing
The head board has SWD pads (TP3 SWDIO, TP4 SWCLK, TP5 RESET) and USB pads (TP6 VBUS, TP7 D−, TP8 D+), all on the
back; power the board on the cable pads VBAT/GND (cell or 3.3 V bench supply) – VBUS does **not** power the board.

1. **Once, over SWD:** any SWD probe (Raspberry Pi Debug Probe or a Pico running debugprobe with OpenOCD/pyOCD,
   J-Link EDU Mini, or an nRF52 DK). New nRF52840s often have readback protection on: do a full erase first
   (`nrfjprog --recover`, or the recover/mass-erase command of OpenOCD/pyOCD). Then flash the
   [Adafruit nRF52 UF2 bootloader](https://github.com/adafruit/Adafruit_nRF52_Bootloader), built for this board
   (no crystal, no LED/button: enter it by a double reset on TP5 or from CircuitPython).
2. **Then over USB:** solder a USB cable to TP6–TP8 (development only). The bootloader shows up as a drive:
   copy the CircuitPython `.uf2` onto it. The `CIRCUITPY` drive then takes `code.py` and the libraries, and the
   REPL runs on the USB serial port.
3. **Closed head:** the bootloader also updates over BLE (nRF Connect app / `adafruit-nrfutil`).

To do: a CircuitPython board definition for PCB-04 (pins above, NFC pins P0.09/P0.10 as GPIO, no crystal), and
measure the sleep current early – the power budget (`electronics/calc/power_budget.py`) assumes ~3 µA idle.
