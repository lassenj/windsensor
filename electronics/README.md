# Electronics

## Rev C plan (2026-12-13)
Decided: **all electronics in the head**, the base is power only; **TMR switch** for the rotor;
netlist in **Python (SKiDL) + KiCad 9**, outline and sensor positions scripted from
[`3D_design/tern_head.py`](../3D_design/tern_head.py); **JLCPCB assembly** (E73 and cable soldered by hand).

| Board | Size | Content |
|---|---|---|
| PCB-04 head carrier ([`PCB-04_head/`](PCB-04_head/)) | 14.2 × 23.6 × 0.8, in the groove of body half −Y | front: E73-2G4M08S1C (nRF52840, antenna end up), TMAG5273 at the top edge on the axis (vane, 1.7 mm below the magnet), TMR switch at the bottom edge on the axis (rotor, 1.9 mm above the magnet); back: BME280, accelerometer/IMU (heel, pitch), I²C pull-ups, decoupling, SWD pads, cable pads |
| PCB-03 base ([`PCB-03_base/`](PCB-03_base/)) | to be sized | BQ25570 harvester, LiFePO4 14250, solar pads, cable pads |

3-core cable through the rod: 3V3, GND, VBAT (battery voltage for the nRF52840 ADC).
PCB-01 and PCB-02 (rev B) are dropped.

**Rotor sensor:** the DRV5032 samples at 20 Hz (80 Hz for the DG version), which counts the rotor only up to
about 13 m/s wind. At 30 m/s the rotor turns about 45 times a second (cup centre at about 1/3 of the wind speed,
r = 34 mm), i.e. 90 pulses a second with a diametric magnet. A TMR switch senses continuously at µA current.

Steps:
1. [x] Decisions and block diagram (this section)
2. [ ] Part selection and datasheet checks:
   - TMR omnipolar switch: continuous, µA, switching field vs. the D4×2 magnet at 1.9 mm, package on JLCPCB
   - TMAG5273 A1 (±40 mT) or A2 (±133 mT): field of the D4×2 N35 magnet at 1.7 mm (magpylib script)
   - E73-2G4M08S1C: DC/DC inductors and 32.768 kHz crystal on the module or not, antenna keep-out,
     pads (hand soldering)
   - accelerometer: LIS2DW12 (accelerometer only, lowest current) or LSM6DSO
   - power budget: average current (advertising, sensor polling, sleep) against cell and solar
3. [ ] Schematics PCB-04 and PCB-03 (SKiDL -> KiCad netlist)
4. [ ] Layout: outline and sensor positions from the 3D model (DXF), placement script, routing in KiCad
5. [ ] Board STEP back into the 3D model, fit check
6. [ ] Order (JLCPCB, 0.8 mm, assembly), bring-up

Risks:
- **Antenna near metal:** the E73 antenna is 5–8 mm from the M4 bolt, nut and bearings of the vane unit ->
  early range test with a prototype; fallback: module with an external antenna.
- 14.2 mm board width leaves little room on the back for parts and the SWD pads.

Rev B board set (PCB-01 sensor disc, PCB-02 Hall strip, PCB-03 main, 5-core cable): [`../_bak/electronics/README_revB.md`](../_bak/electronics/README_revB.md).
