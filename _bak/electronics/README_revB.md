# Electronics rev B (superseded)

Drawings: [sheet 08 wiring](../docs/drawings/windsensor_rev_B_sheet08_Wiring_and_block_diagram.pdf),
[sheet 10 PCB-01/02](../docs/drawings/windsensor_rev_B_sheet10_PCB-01_sensor_disc.pdf),
[sheet 11 PCB-03](../docs/drawings/windsensor_rev_B_sheet11_PCB-03_main_board.pdf).
The ECAD projects (KiCad) go into the PCB folders. Placement and nets are fixed on the drawings; routing is still to do.

## Boards
| Board | Size | Parts |
|---|---|---|
| PCB-01 sensor disc | Ø9.2 × 0.8 FR4 | U1 TMAG5273 (SOT-23-6), C1/C2 100 nF 0402, pads W1–W3 (strip), P1–P5 (cable, bottom) |
| PCB-02 Hall strip | 2 × 3.2 × 0.4 FR4 | U2 DRV5032 (X2SON), pads S1–S3 |
| PCB-03 main | 36 × 18 × 1.0 FR4 | U1 E73-2G4M08S1C (nRF52840), U2 BQ25570, U3 LSM6DSO, U4 BME280, L1 22 µH, L2 10 µH, J1 head cable, J2 cell, J3 solar, TP1–5 SWD |

## 5-core cable head → base
| Core | Signal | Head (PCB-01) | Base (PCB-03) |
|---|---|---|---|
| 1 | 3V3 | P1: U1-4 VCC, W1 (DRV VCC) | J1-1: BQ25570 VOUT |
| 2 | GND | P2: U1-2, U1-3, W2 | J1-2: GND |
| 3 | SDA | P3: U1-6 | J1-3: nRF52840 SDA |
| 4 | SCL | P4: U1-1 | J1-4: nRF52840 SCL |
| 5 | SPEED | P5: W3 = DRV5032 OUT | J1-5: nRF52840 GPIO (IRQ) |

TMAG5273 INT (U1-5) is not connected; use polling. One I²C bus serves TMAG5273, LSM6DSO and
BME280, with 4.7 k pull-ups on PCB-03. DRV5032 OUT is open drain: enable a pull-up on the GPIO.

## Pin-outs used (TI datasheets)
- TMAG5273 DBV (SOT-23-6): 1 SCL, 2 GND, 3 GND/TEST, 4 VCC, 5 INT, 6 SDA ([SLYS045](https://www.ti.com/lit/pdf/SLYS045))
- DRV5032 X2SON: 1 VCC, 2 GND, 4 OUT (FA/FB/AJ variants; pin 3 n.c.), thermal pad n.c.; 100 nF on VCC ([SLVSDC7](https://www.ti.com/lit/gpn/drv5032))

## Open
- TMAG5273 Hall element position inside the package (assumed: centre).
- DRV5032 variant: BOP must be below approx. 18 mT (N52 Ø2 × 2 magnet at 3.3 mm).
- BQ25570 resistor values for LiFePO4 (VBAT_OV 3.6 V).
