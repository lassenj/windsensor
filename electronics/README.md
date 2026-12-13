# Electronics

## Rev C plan (2026-12-13)
Decided: **all electronics in the head**, the base is power only; **TMR switch** for the rotor;
circuit in **Python → KiCad 10** schematics, outline and sensor positions scripted from
[`3D_design/tern_head.py`](../3D_design/tern_head.py); **JLCPCB assembly** (E73 and cable soldered by hand).

| Board | Size | Content |
|---|---|---|
| PCB-04 head carrier ([`PCB-04_head/`](PCB-04_head/)) | 14.2 × 23.6 × 0.8, in the groove of body half −Y | front: E73-2G4M08S1C (nRF52840, antenna end up), TMAG5273A1 at the top edge on the axis (vane, Hall element 3.2 mm from the magnet), TMR latch at the bottom edge on the axis (rotor, 2.6 mm from the magnet); back: BME280, accelerometer/IMU (heel, pitch), I²C pull-ups, decoupling, SWD pads, cable pads |
| PCB-03 base ([`PCB-03_base/`](PCB-03_base/)) | to be sized | BQ25504 harvester, LiFePO4 14250, solar pads, cable pads |

2-core cable through the rod: VBAT and GND. The LiFePO4 cell (2.5–3.6 V) feeds the head directly: every chip
on PCB-04 runs from 1.7–1.8 V up to 3.6 V, so no regulator is needed, and the nRF52840 measures its own supply
(= battery voltage) internally. (BQ25570's 3.3 V buck cannot work from a 3.2 V cell anyway, hence the boost-only
BQ25504.) PCB-01 and PCB-02 (rev B) are dropped.

**Rotor sensor:** the DRV5032 samples at 20 Hz (80 Hz for the DG version), which counts the rotor only up to
about 13 m/s wind. At 40 m/s the rotor turns about 62 times a second (cup centre at about 1/3 of the wind speed,
r = 34 mm). A **bipolar TMR latch** samples at 1 kHz at 1.5 µA and toggles at ±1.7 mT: high for half a turn, low
for the other half, i.e. 8 ms per state at 40 m/s = 8 samples. An *omnipolar* switch does not work here: with
the turning magnet it is off only near the zero crossings, and that window is shorter than 2 samples wherever
the field is strong enough to switch safely ([`calc/magnet_field.py`](calc/magnet_field.py)).

Steps:
1. [x] Decisions and block diagram (this section)
2. [x] Part selection and datasheet checks (2026-12-13), scripts in [`calc/`](calc/):

   | Function | Part | Why |
   |---|---|---|
   | vane angle | **TMAG5273A1** (SOT-23-6), ±40/±80 mT range | 26 mT at the Hall element (19–36 mT for ±0.5 mm element position); the other magnet adds at most 0.36° error |
   | rotor | **TMR1215S** (MDT) or **LF11215TMR** (Littelfuse), bipolar TMR latch, SOT-23-3, 1.8–5.5 V, 1.5 µA, push-pull | 37 mT at 2.6 mm = 22 × the switching point; 8 samples per state at 40 m/s |
   | radio | **E73-2G4M08S1C** (nRF52840), 43 castellated pads, 1.27 mm pitch – hand-solderable | VDD 1.7 V and up; SWDIO pin 37, SWCLK pin 39, RESET (P0.18) pin 26 |
   | 32 kHz clock | none on the module (XL1/XL2 pins 11/13 are free): use the internal RC (LFRC), footprint for a 2012 crystal as an option | saves space; crystal saves ~0.5 µA |
   | heel/pitch | **LIS2DW12** (LGA-12 2 × 2), accelerometer only | 0.38 µA at 1.6 Hz (datasheet), gravity is enough for heel/pitch; LSM6DSO adds a gyro and more current |
   | air | **BME280** (LGA-8 2.5 × 2.5) | as before, by the vent |
   | harvester | **BQ25504** (boost charger only, 330 nA) instead of BQ25570 | the cell feeds the head directly, the buck is not needed |

   Power budget ([`calc/power_budget.py`](calc/power_budget.py)): about **28 µA** average at 6 m/s
   (+3 µA in a storm) = 0.66 mAh a day → 300–420 days on a 200–280 mAh cell without any sun. BLE advertising
   is 72 % of it, so the advertising interval is the main lever.

   Still open: whether the E73 has the DC/DC inductors on board (pin 25 DCCH is brought out and the manual
   quotes TX current "DC/DC, 3 V", so probably yes – test by enabling DCDC and measuring); TMAG5273 Hall element
   position from the TI datasheet; JLCPCB/LCSC stock of the TMR latch.
3. [x] Schematics PCB-04 and PCB-03 (2026-12-13): written in Python, generated as native KiCad 10 schematics
   (every pin carries a net label), checked with KiCad's ERC, exported to PDF, netlist and BOM:
   - PCB-04 head: [schematic PDF](PCB-04_head/PCB-04_head.pdf), [nets](PCB-04_head/nets.md),
     [BOM](PCB-04_head/PCB-04_head_bom.csv) – ERC: 0 errors, 1 warning (BME280 address pin tied to GND, intended)
   - PCB-03 base: [schematic PDF](PCB-03_base/PCB-03_base.pdf), [nets](PCB-03_base/nets.md),
     [BOM](PCB-03_base/PCB-03_base_bom.csv) – ERC clean; BQ25504: VBAT_OV 3.50 V (3.39–3.56 V over the VBIAS
     tolerance, always below the nRF52840's 3.6 V), VBAT_UV 2.69 V, MPPT 78 %
   - nRF52840 pins: SDA P0.28, SCL P1.11, TMAG_INT P0.03, ACC_INT P0.02, ROTOR P1.09; SWD and reset on test pads;
     32.768 kHz crystal footprint not fitted (internal RC)
   - E73 footprint from the Ebyte drawing: the 28 castellated edge pads only (the even pins 12–24 and 28–42 are
     bottom-only pads); antenna keep-out in the footprint. The module is **3.0 mm** thick (3D model: 2.0 – fix in step 5)
4. [ ] Layout: outline and sensor positions from the 3D model (DXF), placement script, routing in KiCad
5. [ ] Board STEP back into the 3D model, fit check
6. [ ] Order (JLCPCB, 0.8 mm, assembly), bring-up

Risks:
- **Antenna near metal:** the E73 antenna is 5–8 mm from the M4 bolt, nut and bearings of the vane unit; the
  E73 manual asks for the antenna exposed, "preferably vertically upward", away from metal -> early range test
  with a prototype (antenna end up vs. down); fallback: module with an external antenna.
- 14.2 mm board width leaves little room on the back for parts and the SWD pads.

Rev B board set (PCB-01 sensor disc, PCB-02 Hall strip, PCB-03 main, 5-core cable): [`../_bak/electronics/README_revB.md`](../_bak/electronics/README_revB.md).

## Files
| Path | Content |
|---|---|
| `PCB-04_head/pcb04_head.py`, `PCB-03_base/pcb03_base.py` | the circuits; run them to regenerate schematic, PDF, BOM, nets |
| `lib/make_lib.py` → `lib/tern.kicad_sym`, `lib/tern.pretty/` | parts KiCad does not ship: E73-2G4M08S1C (symbol + footprint), LIS2DW12, TMR latch |
| `tools/kisch.py` | small KiCad schematic writer used by the scripts |
| `calc/` | magnet field and power budget |

Regenerate (needs KiCad 10; `KICAD_DIR` = the KiCad installation folder):

```
python lib/make_lib.py
python PCB-04_head/pcb04_head.py
python PCB-03_base/pcb03_base.py
```
