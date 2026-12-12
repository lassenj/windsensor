# windsensor – Tern

**Tern** is a slim, solar-powered BLE masthead wind sensor for DIY sailors:
easy to 3D-print, easy to build, made from off-the-shelf parts.
(The name is a slender seabird – and sounds like the German *Törn*, a sailing trip.)

![Tern head rev C1](docs/images/head_revC1_iso.png)

**3D view:** [head rev C1 in GitHub's STL viewer](3D_design/stl/tern_head_assembly_revC1.stl) ·
**3D model (Onshape, public):** [windsensor Tern](https://cad.onshape.com/documents/d537baeb9c5f2f2ad3964226/w/0bbbae7386d6a837981e5246) – rev C, work in progress.

## How it works
- **Head** on a carbon rod (8 × 6) at the masthead: cup anemometer and wind vane on one
  stainless spindle tube, running in iglidur sleeves with a sapphire jewel pivot at the top.
- **Wind direction:** a diametric ring magnet in the vane hub above a TMAG5273 3D Hall sensor
  (I²C) in the body.
- **Wind speed:** a Ø2 × 2 magnet in the cup hub passes a DRV5032 Hall switch on a small
  strip PCB inside the spindle tube.
- **Base** at the mast top: BQ25570 solar harvester, LiFePO4 14250 cell, flexible solar
  cells on the lid. Rev A/B also had the radio in the base; from rev C the **E73 nRF52840
  module sits in the head** (PCB-04 carrier, antenna end up), clear of the aluminium mast top.
  Rev A/B: LSM6DSO IMU (heel/pitch) and BME280 (pressure, temperature, humidity) on the
  base board. In rev C the BME280 moves into the head as well (vent in the body); the IMU
  location is still open.

## Status – 3D model rev C (Onshape)
- **Rev C1** (this repo): E73 module in the head; Ø17 body with a 30° rod socket; vane below
  the cup rotor, as in rev B. Exports in [`3D_design/stl/`](3D_design/stl/) and
  [`3D_design/step/`](3D_design/step/).
- **Rev C2** (next): vane on top, cup rotor below. The fin is then out of the cup wake and the
  tail can be shorter. The TMAG5273 moves onto a sensor strip inside a 5 × 4 spindle tube.

## Repository
| Folder | Content |
|---|---|
| [`3D_design/`](3D_design/) | parametric model (`model.py`), STEP files, the scripts that generate the ZWCAD drawing set; rev C model in [Onshape](https://cad.onshape.com/documents/d537baeb9c5f2f2ad3964226/w/0bbbae7386d6a837981e5246) |
| [`electronics/`](electronics/) | block diagram, cable pin-out, PCB-01/02/03 nets and placement; ECAD projects to come |
| [`software/`](software/) | firmware (to come) |
| [`docs/`](docs/) | drawing PDFs, clearance table, images |

## Status – drawing set rev B (2026-12-12)
11 sheets, ISO 128 / ISO 129, A2/A3 – see [`docs/drawings/`](docs/drawings/):

| Sheet | Content |
|---|---|
| 01 (A2) | Head assembly, parts list |
| 02 | Head details 10:1 (pivot, magnet air gap, speed sensor) |
| 03–05 | Printed parts P-01 body, P-02 vane, P-03 cup rotor |
| 06–07 | Base housing, lid, base assembly |
| 08 | Wiring and block diagram |
| 09 | Variant B proposals |
| 10–11 | PCB-01 sensor disc, PCB-02 Hall strip, PCB-03 main board |

Open points:
- upward retention of the hubs (gravity only today, see sheet 9);
- TMAG5273 Hall element position (assumed at the package centre);
- DRV5032 variant: check BOP against approx. 18 mT at 3.3 mm;
- `model.py` and the STEP files still show rev A geometry; the drawings are rev B;
- PCB routing and BQ25570 resistor values (ECAD).

## Printing
Printed parts in ASA (UV-stable) or PETG. Every hole on the drawings gives the function
size and the FDM print size. The vane part (P-02) prints without support. Pause at
z 4.3 to drop in the ring magnet.

## Licence
Hardware: CERN-OHL-P-2.0 · Software: MIT – see [LICENSE](LICENSE).
