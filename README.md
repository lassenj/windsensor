# windsensor – Tern

**Tern** is a slim, solar-powered BLE masthead wind sensor for DIY.
(The name is a slender seabird – and sounds like the German *Törn*, a sailing trip.)

<p>
<img src="docs/images/head_revC4_iso.png" alt="Tern head rev C4" height="420">
<img src="docs/images/head_revC4_section.png" alt="Tern head rev C4, section" height="420">
</p>

**3D view:** [head rev C4 in GitHub's STL viewer](3D_design/stl/tern_head_assembly_revC4.stl) ·
**model:** [`3D_design/tern_head.py`](3D_design/tern_head.py) (build123d, Python) ·
**section:** [PDF, 1:1 on A4](3D_design/drawings/head_revC4_section.pdf)

## How it works
- **Head** on a carbon rod (8 × 6) at the masthead, from bottom to top: cup rotor, body with
  the electronics, wind vane. The rotor hangs below the body, clear of the 30° rod.
- **Bearings – one unit, used twice:** vane and rotor each sit on the same parts, mirrored
  (vane at the body top, rotor at the body bottom). A Ø4 × 30 stainless shaft is glued into
  the hub and turns with it, in two SMR74ZZ ball bearings (4 × 7 × 2.5) pressed into the
  body. The hub bears on the outer bearing's inner ring; a brass sleeve glued on the inner
  shaft end holds the other. The shaft is captive both ways, so the same unit works standing
  (vane) and hanging (rotor).
- **Sensing:** each shaft carries a Ø4 × 2 diametric magnet on its inner end, on the axis.
  The E73 carrier board PCB-04 holds both sensors: a TMAG5273 3D Hall sensor (I²C) at its
  top end reads the vane angle, a DRV5032 Hall switch at its bottom end counts rotor turns
  (2 pulses per turn).
- **Vane:** triangular fin (1240 mm², centroid 47 mm aft of the axis), balanced by a brass
  Ø8 counterweight whose length the model solves.
- **Base** at the mast top: BQ25570 solar harvester, LiFePO4 14250 cell, flexible solar
  cells on the lid. Rev A/B also had the radio in the base; from rev C the **E73 nRF52840
  module sits in the head** (PCB-04 carrier, antenna end up), clear of the aluminium mast top.
  Rev A/B: LSM6DSO IMU (heel/pitch) and BME280 (pressure, temperature, humidity) on the
  base board. In rev C the BME280 moves into the head as well (vent in the body); the IMU
  location is still open.

## Status – 3D model rev C4 (2026-12-13)
The head is modelled in code with [build123d](https://github.com/gumyr/build123d) (OpenCascade):
`python 3D_design/tern_head.py` builds all parts, checks them and writes STEP, STL, the
section drawing (PDF/DXF) and the pictures above. Current results:

| | |
|---|---|
| printed parts (PETG) | body 5.2 g, vane 4.6 g, rotor 3.7 g |
| vane | brass Ø8 × 13.6 (5.8 g), centre of mass 0.04 mm from the axis |
| interference | none between any two parts |
| clearance (full turn) | rotor–rod 3.8 mm, hub–body 0.5 mm (vane and rotor) |

Rev C4 replaced C3's two different bearings (spindle tube with sleeves and jewel for the
vane, fixed shaft with a downward cone tip for the rotor) by one ball-bearing unit. C3's
rotor could not have worked: the downward tip cannot carry a hub hanging below it. C4 also
drops PCB-01 and the separate speed board: both sensors now sit on the E73 carrier.

Next steps: [`backlog.md`](backlog.md).

Earlier revisions: C1 (vane below the rotor) was modelled in
[Onshape](https://cad.onshape.com/documents/d537baeb9c5f2f2ad3964226/w/0bbbae7386d6a837981e5246);
its exports stay in [`3D_design/stl/`](3D_design/stl/) and [`3D_design/step/`](3D_design/step/).
The Onshape document is no longer maintained and is left half-way between C2 and C3.

## Repository
| Folder | Content |
|---|---|
| [`3D_design/`](3D_design/) | rev C4 model (`tern_head.py`), STEP/STL exports, section drawing, the scripts that generate the ZWCAD drawing set (rev B), Onshape scripts (rev C1/C2, archive) |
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
size and the FDM print size (rev B). Rev C4 has no print pauses (all magnets sit on the
shafts). Print orientation, supports and FDM allowances for rev C4 are still open (see the
backlog).

## Licence
Hardware: CERN-OHL-P-2.0 · Software: MIT – see [LICENSE](LICENSE).
