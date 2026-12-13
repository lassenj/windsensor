# Software

`firmware/` – nRF52840 firmware (to come): reads the TMAG5273 angle and the rotor pulse rate (TMR switch),
plus the accelerometer (heel/pitch) and the BME280, and sends the values over BLE.

Hardware notes for the firmware (PCB-04, see `../electronics/`):
- I²C: SDA P1.11, SCL P0.10. P0.10 is NFC2: set UICR NFCPINS to GPIO (`CONFIG_NFCT_PINS_AS_GPIOS`).
- TMAG5273A1 at 0x35, polled (INT not connected); use the **80 mT** X/Y range (up to ~51 mT at the element).
- LIS2DW12 at 0x19, INT1 on P0.02. BME280 at 0x76. TMR latch output on P1.09 (one edge per half turn).
- No 32.768 kHz crystal: low-frequency clock from the internal RC (LFRC, calibrated).
