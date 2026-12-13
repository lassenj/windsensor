# Electronics

## Rev C plan (2026-12-13)
Decided: **all electronics in the head**, the base is power only; **TMR switch** for the rotor;
circuit in **Python → KiCad 10** schematics, outline and sensor positions scripted from
[`3D_design/tern_head.py`](../3D_design/tern_head.py); **JLCPCB assembly** (E73, TMAG5273 and cable soldered by hand).
Parts, prices and cost: [`../bom/`](../bom/).

| Board | Size | Content |
|---|---|---|
| PCB-04 head carrier ([`PCB-04_head/`](PCB-04_head/)) | 14.2 × 23.6 × 0.8, in the groove of body half −Y | front: E73-2G4M08S1C (nRF52840, antenna end up), TMAG5273A1 at the top edge on the axis (vane, Hall element 3.2 mm from the magnet), TMR latch at the bottom edge on the axis (rotor); back: BMP390, LIS2DW12 accelerometer (heel, pitch), I²C pull-ups, decoupling, SWD and USB pads, cable pads |
| PCB-03 base ([`PCB-03_base/`](PCB-03_base/)) | 16 × 16 × 1.6 (provisional, until the base housing exists) | BQ25504 harvester; wire pads for solar cells, the LiFePO4 14250 cell and the rod cable |

2-core cable through the rod: VBAT and GND. The LiFePO4 cell (2.5–3.6 V) feeds the head directly: every chip
on PCB-04 runs from 1.7–1.8 V up to 3.6 V, so no regulator is needed, and the nRF52840 measures its own supply
(= battery voltage) internally. (BQ25570's 3.3 V buck cannot work from a 3.2 V cell anyway, hence the boost-only
BQ25504.) PCB-01 and PCB-02 (rev B) are dropped.

**Rotor sensor:** the DRV5032 samples at 20 Hz (80 Hz for the DG version), which counts the rotor only up to
about 13 m/s wind. At 40 m/s the rotor turns about 62 times a second (cup centre at about 1/3 of the wind speed,
r = 34 mm). A **bipolar TMR latch** samples at 1 kHz at 1.5 µA and toggles at ±3.5 mT (±4.0 mT worst case): high for half a turn, low
for the other half, i.e. 8 ms per state at 40 m/s = 8 samples. An *omnipolar* switch does not work here: with
the turning magnet it is off only near the zero crossings, and that window is shorter than 2 samples wherever
the field is strong enough to switch safely ([`calc/magnet_field.py`](calc/magnet_field.py)).

Steps:
1. [x] Decisions and block diagram (this section)
2. [x] Part selection and datasheet checks (2026-12-13), scripts in [`calc/`](calc/):

   | Function | Part | Why |
   |---|---|---|
   | vane angle | **TMAG5273A1** (SOT-23-6), ±40/±80 mT range | 26 mT at the Hall element (19–36 mT for ±0.5 mm element position); the other magnet adds at most 0.36° error |
   | rotor | **TMR1215S** (MultiDimension), bipolar TMR latch, SOT-23-3, 1.8–5.5 V, 1.5 µA, push-pull; datasheet TMR121x V2.0.1: pins 1 VCC, 2 VOUT, 3 GND, sensing axis along the package's long side, sensor area 0.475 mm off centre towards pin 1 | 16 mT peak = 4 × the worst-case switch point (datasheet asks ≥ 2 ×); 8 samples per state at 40 m/s |
   | radio | **E73-2G4M08S1C** (nRF52840), 43 castellated pads, 1.27 mm pitch – hand-solderable | VDD 1.7 V and up; SWDIO pin 37, SWCLK pin 39, RESET (P0.18) pin 26 |
   | 32 kHz clock | none on the module (XL1/XL2 pins 11/13 are free): use the internal RC (LFRC), footprint for a 2012 crystal as an option | saves space; crystal saves ~0.5 µA |
   | heel/pitch | **LIS2DW12** (LGA-12 2 × 2), accelerometer only | 0.38 µA at 1.6 Hz (datasheet), gravity is enough for heel/pitch; LSM6DSO adds a gyro and more current |
   | air | **BMP390** (LGA-10 2.0 × 2.0), pressure + temperature, I²C 0x77 (SDO high) | by the vent; no humidity (the BME280 had it), BMP280 is being discontinued; footprint `tern:Bosch_LGA-10_2x2mm_P0.5mm` drawn from the Bosch datasheet (BST-BMP390-DS002, fig. 23/26) |
   | harvester | **BQ25504** (boost charger only, 330 nA) instead of BQ25570 | the cell feeds the head directly, the buck is not needed |

   Power budget ([`calc/power_budget.py`](calc/power_budget.py)): about **29 µA** average at 6 m/s
   (+3 µA in a storm) = 0.69 mAh a day → 290–400 days on a 200–280 mAh cell without any sun. BLE advertising
   is 72 % of it, so the advertising interval is the main lever.

   Still open: whether the E73 has the DC/DC inductors on board (pin 25 DCCH is brought out and the manual
   quotes TX current "DC/DC, 3 V", so probably yes – test by enabling DCDC and measuring); TMAG5273 Hall element
   position from the TI datasheet; JLCPCB/LCSC stock of the TMR latch.
3. [x] Schematics PCB-04 and PCB-03 (2026-12-13): written in Python, generated as native KiCad 10 schematics
   (every pin carries a net label), checked with KiCad's ERC, exported to PDF, netlist and BOM:
   - PCB-04 head: [schematic PDF](PCB-04_head/PCB-04_head.pdf), [nets](PCB-04_head/nets.md),
     [BOM](PCB-04_head/PCB-04_head_bom.csv) – ERC: 0 errors, 1 warning (power-output/bidirectional pins on one net, intended; as before)
   - PCB-03 base: [schematic PDF](PCB-03_base/PCB-03_base.pdf), [nets](PCB-03_base/nets.md),
     [BOM](PCB-03_base/PCB-03_base_bom.csv) – ERC clean; BQ25504: VBAT_OV 3.50 V (3.39–3.56 V over the VBIAS
     tolerance, always below the nRF52840's 3.6 V), VBAT_UV 2.69 V, MPPT 78 %
   - nRF52840 pins (chosen in step 4 for the layout): SDA P1.11 (pad 1), SCL P0.10/NFC2 (pad 43), ACC_INT P0.02,
     ROTOR P1.09; SWD and reset on test pads; USB (VBUS, D−, D+) on test pads for flashing
     CircuitPython (see `../software/`). The TMAG5273 is polled (its INT is not used) and there is no
     32.768 kHz crystal (internal RC), both to keep the wiring past the antenna to four tracks
   - E73 footprint from the Ebyte drawing: the 28 castellated edge pads only (the even pins 12–24 and 28–42 are
     bottom-only pads); antenna keep-out in the footprint. The module is **3.0 mm** thick (3D model: 2.0 – fix in step 5)
4. [x] Layout (2026-12-13): [`PCB-04_head/layout.py`](PCB-04_head/layout.py) builds the board in KiCad from the
   3D model's numbers – outline 14.2 × 23.6 mm, placement, routing – and checks it with KiCad's DRC:
   **0 violations, 0 unconnected, board matches the schematic.**

   ![PCB-04 front and back](../docs/images/pcb04_revC1_front_back.png)

   - Front (left): E73 with the antenna end up, 3.4 mm below the top edge; TMAG5273 above it, turned so its
     Hall elements sit on the vane axis, 1.15 mm below the edge (2.65 mm from the magnet face).
   - Back (right): TMR latch on the rotor axis, 2.15 mm above the bottom edge (3.65 mm from the magnet);
     LIS2DW12, BMP390, decoupling, I²C pull-ups, SWD pads (3 round), USB pads (3 round: VBUS by
     the SWD pads, D−/D+ at the bottom edge left), 4.7 µF on VBUS, GND fill, and the cable pads VBAT/GND
     (2 square) at the bottom on the rod side. Seen from the front the board's right is the model's −X, where
     the rod enters.
   - The four TMAG5273 wires pass the antenna in the 0.6 mm strips between module and board edge
     (SDA/SCL on the front, VBAT/GND on the back). No copper under the antenna end (keep-out in the footprint).
   - Front tracks only under the middle of the module, clear of the E73's own bottom pads; vias there tented.
   - Rules: 0.15 mm tracks and gaps, 0.6/0.3 mm vias, 0.2 mm copper to the edge (JLCPCB 2-layer standard).
   - Tracks only at 0°, 45° and 90° (each stretch of a found path: one straight run plus one 45° run).
   - Fields at the layout positions ([`calc/magnet_field.py`](calc/magnet_field.py)): TMAG5273 35.6 mT, up to
     51 mT with tolerances → A1 in its **80 mT range**; TMR latch 16.1 mT = 4 × its worst-case switch point (4.0 mT), 8 ms per state at 40 m/s.
   - The routing is done by a small grid router ([`tools/kipcb.py`](tools/kipcb.py)) – fine for 13 nets on a
     tiny board, but worth a look in KiCad before ordering (`PCB-04_head/PCB-04_head.kicad_pcb`).
5. [x] Fit check (2026-12-13): the board's KiCad STEP (`PCB-04_head/PCB-04_head.step`, exported by hand with
   `kicad-cli pcb export step --user-origin 100x100mm --subst-models`) is placed in `3D_design/tern_head.py`
   together with a 13 × 18 × 3.0 mm block for the E73 (now 3.0 mm, as in the Ebyte drawing). No interference.
   Gaps: E73 to the +Y half 0.44 mm, board in its groove 0.10 mm at the ends, carbon rod end to the board
   edge 0.48 mm, electronics to the M2 bolts 1.23 mm, turning bolt/nut/magnet to anything 0.40 mm; magnets to
   the nearest chip 1.6 mm (vane) and 2.4 mm (rotor).
   - PCB-03 base laid out the same way (2026-12-13, [`PCB-03_base/layout.py`](PCB-03_base/layout.py)):
     **DRC 0 violations, 0 unconnected, matches the schematic.**

     ![PCB-03 front and back](../docs/images/pcb03_revC1_front_back.png)

     16 × 16 × 1.6 mm for now – the base housing isn't designed yet; the size and the pad positions are
     constants at the top of the script. All parts on the front (one-sided assembly), BQ25504 in the middle
     as its datasheet layout asks: input capacitor at VIN_DC/VSS, the switching node LBST 2 mm long straight
     to the inductor, CBYP/CSTOR at VSTOR, the 4–15 MΩ dividers short and away from LBST. GND fill on both
     sides with a via at every GND pad and in the exposed pad. The six wire pads (1.5 mm) are on the back,
     labelled: SUN+/− top left, HEAD+/− (rod cable) top right, CELL+/− bottom right (seen from the back).
     Tracks 0.2 mm.
6. [ ] Order (JLCPCB: PCB-04 0.8 mm, PCB-03 1.6 mm, one-sided assembly each), bring-up.
   Order files ready (2026-12-13), made by [`tools/jlc_fab.py`](tools/jlc_fab.py) in `PCB-0*/fab/`:
   `*_gerbers.zip` (copper, mask, paste, silk, outline, drill), `*_bom_jlc.csv` and `*_cpl_jlc.csv` (placement).
   - PCB-04: JLCPCB fits the **back** (10 parts: LIS2DW12, BMP390, passives). By hand: E73 and TMAG5273
     (front, from LCSC) and the TMR latch U3 (back; LCSC doesn't stock it – DigiKey/Mouser). Board 0.8 mm.
   - PCB-03: JLCPCB fits the **front** (13 parts). Board 1.6 mm.
   - LCSC numbers set for the ICs (E73 C356849, TMAG5273A1 C3716049, LIS2DW12 C189624, BMP390 C5124834,
     BQ25504 C2876746), 100 nF (C1525) and the inductor (Taiyo Yuden CBC3225T220MR, 22 µH, 620 mA, C90320).
     The other passives are left for JLCPCB's BOM tool to match by value; check its choices, and that the
     10 nF CREF (PCB-03 C5) is C0G.
   - In JLCPCB's placement preview, check the rotation of every IC (their reel orientation can differ from
     KiCad's).
   - TMR latch checked against the MultiDimension TMR121x datasheet (V2.0.1): pin-out 1 VCC, 2 VOUT, 3 GND and
     sensing axis along the package's long side (= board x) as assumed; U3 is shifted 0.475 mm so its off-centre
     sensor area sits on the rotor axis.

Risks:
- **Antenna near metal:** the E73 antenna is 5–8 mm from the M4 bolt, nut and bearings of the vane unit; the
  E73 manual asks for the antenna exposed, "preferably vertically upward", away from metal -> early range test
  with a prototype (antenna end up vs. down); fallback: module with an external antenna.
- 14.2 mm board width leaves little room on the back for parts and the SWD pads (solved in the layout).
- The TMR latch on the back sits ~2 mm off the rotor axis (normal to the board); it also sees an alternating
  axial field there, but only its in-plane sensing axis (board x) counts (datasheet).

Rev B board set (PCB-01 sensor disc, PCB-02 Hall strip, PCB-03 main, 5-core cable): [`../_bak/electronics/README_revB.md`](../_bak/electronics/README_revB.md).

## Files
| Path | Content |
|---|---|
| `PCB-04_head/pcb04_head.py`, `PCB-03_base/pcb03_base.py` | the circuits; run them to regenerate schematic, PDF, BOM, nets |
| `lib/make_lib.py` → `lib/tern.kicad_sym`, `lib/tern.pretty/` | parts KiCad does not ship: E73-2G4M08S1C and BMP390 (symbol + footprint), LIS2DW12, TMR latch |
| `PCB-04_head/layout.py`, `PCB-03_base/layout.py` → `*.kicad_pcb` | board layouts: placement and board-specific copper (run with KiCad's Python) |
| `tools/kilayout.py` | shared layout steps: place, route, GND fill, DRC with schematic parity, clean-up |
| `tools/kisch.py` | small KiCad schematic writer used by the scripts |
| `tools/kipcb.py` | small 2-layer grid router used by the layouts |
| `tools/jlc_fab.py` → `PCB-0*/fab/` | JLCPCB order files: Gerbers + drill (zip), assembly BOM, placement |
| `tools/board_png.py`, `tools/drc_summary.py` | board picture from a KiCad PDF plot; short DRC report |
| `calc/` | magnet field and power budget |

Regenerate (needs KiCad 10; `KICAD_DIR` = the KiCad installation folder):

```
python lib/make_lib.py
python PCB-04_head/pcb04_head.py
python PCB-03_base/pcb03_base.py
"%KICAD_DIR%/bin/python.exe" PCB-04_head/layout.py
"%KICAD_DIR%/bin/python.exe" PCB-03_base/layout.py
python tools/jlc_fab.py PCB-04_head
python tools/jlc_fab.py PCB-03_base
```

`kicad-cli` needs a writable documents folder; if it crashes on start, set `KICAD_DOCUMENTS_HOME` to any folder.
