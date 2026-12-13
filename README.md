# windsensor – Tern

**Tern** is a slim, solar-powered BLE masthead wind sensor for DIY.
(The name is a slender seabird – and sounds like the German *Törn*, a sailing trip.)

<p>
<img src="docs/images/head_revC5_iso.png" alt="Tern head rev C5" height="420">
<img src="docs/images/head_revC5_section.png" alt="Tern head rev C5, section" height="420">
</p>

**3D view:** [head rev C5 in GitHub's STL viewer](3D_design/stl/tern_head_assembly_revC5.stl) ·
**model:** [`3D_design/tern_head.py`](3D_design/tern_head.py) (build123d, Python) ·
**section:** [PDF, 1:1 on A4](3D_design/drawings/head_revC5_section.pdf) ·
**build it:** [assembly guide](assembly/)

## How it works
- **Head** on a carbon rod (8 × 6) at the masthead, from bottom to top: cup rotor, body with
  the electronics, wind vane. The rotor hangs below the body, clear of the 30° rod.
- **Body:** two printed halves, split along the rod plane and held by five M2 bolts. The
  bearings, shafts, carrier board and rod are laid into the open half, and the halves clamp
  the rod. A bevel on both halves makes the seam a V-groove that is filled with silicone
  sealant.
- **Bearings – one unit, used twice:** vane and rotor each sit on the same parts, mirrored
  (vane at the body top, rotor at the body bottom). The shaft is a plain M4 × 25 A4 hex bolt
  (ISO 4014), used as bought: its head is inside the body, its shank runs in two SMR74ZZ ball
  bearings (4 × 7 × 2.5), and its thread comes out of the body. Brass spacers under the head
  and under a nyloc nut on the thread clamp both inner rings. The shaft is then captive both
  ways, so the same unit works standing (vane) and hanging (rotor). The vane and rotor hubs
  are housings: a hex pocket slides over the nut and the thread end and is glued with epoxy.
- **Sensing:** a Ø4 × 2 diametric magnet is glued on each bolt head, on the axis.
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

## Status – 3D model rev C5 (2026-12-13)
The head is modelled in code with [build123d](https://github.com/gumyr/build123d) (OpenCascade):
`python 3D_design/tern_head.py` builds all parts, checks them and writes STEP, STL, the
section drawing (PDF/DXF), the pictures above and the assembly pictures. Current results:

| | |
|---|---|
| printed parts (PETG) | body 3.3 g + 3.2 g (two halves), vane 4.6 g, rotor 4.1 g |
| body | 53.2 mm long (axis), Ø17, lugs ±3 mm on the split plane |
| vane | brass Ø8 × 13.6 (5.8 g), centre of mass 0.04 mm from the axis |
| interference | none between any two parts |
| clearance (full turn) | rotor–rod 5.2 mm, hub–body 0.5 mm, bolt head and nut–body 0.4 mm |
| magnet to sensor | 1.7 mm (TMAG5273), 1.9 mm (DRV5032) |

Rev C5 splits the body into two halves so the bearings and the carrier board can be laid in,
and uses uncut M4 A4 hex bolts as shafts. The head is inside and the thread points out into
the hub: the bolt's 14 mm thread inside the body would have made it 24 mm longer.
Rev C4 replaced C3's two different bearings by this one ball-bearing unit (C3's rotor
could not have worked: its downward cone tip cannot carry a hub hanging below it) and put
both sensors on the E73 carrier.

Next steps: [`backlog.md`](backlog.md).

Earlier revisions: C1 (vane below the rotor) was modelled in
[Onshape](https://cad.onshape.com/documents/d537baeb9c5f2f2ad3964226/w/0bbbae7386d6a837981e5246);
its exports stay in [`3D_design/stl/`](3D_design/stl/) and [`3D_design/step/`](3D_design/step/).
The Onshape document is no longer maintained and is left half-way between C2 and C3.

## Repository
| Folder | Content |
|---|---|
| [`3D_design/`](3D_design/) | rev C5 model (`tern_head.py`), STEP/STL exports, section drawing, the scripts that generate the ZWCAD drawing set (rev B), Onshape scripts (rev C1/C2, archive) |
| [`electronics/`](electronics/) | block diagram, cable pin-out, PCB-01/02/03 nets and placement; ECAD projects to come |
| [`assembly/`](assembly/) | step-by-step assembly guide with pictures |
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
size and the FDM print size (rev B). Rev C5: no print pauses (all magnets sit on the bolt
heads). The body halves are exported ready to print, split face down on the bed, without
supports (the cavity roof bridges about 10 mm). FDM allowances for the bearing seats are
still open (see the backlog).

## Licence
Hardware: CERN-OHL-P-2.0 · Software: MIT – see [LICENSE](LICENSE).
