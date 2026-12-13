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
**build it:** [assembly guide](assembly/) · **cost:** [bill of materials](bom/) ·
**electronics:** [PCB plan, schematics, head board](electronics/)

## How it works
- **Head** on a carbon rod (8 × 6) at the masthead, from bottom to top: cup rotor, body with
  the electronics, wind vane. The rotor hangs below the body, clear of the 30° rod.
- **Body:** two printed halves, split along the rod plane and held by five M2 bolts. The
  bearings, shafts, carrier board and rod are laid into the open half, and the halves clamp
  the rod. A bevel on both halves makes the seam a V-groove that is filled with silicone
  sealant.
- **Bearings – one unit, used twice:** vane and rotor each sit on the same parts, mirrored
  (vane at the body top, rotor at the body bottom). The shaft is a plain M4 × 30 A4 hex bolt
  (ISO 4014), used as bought: its head is inside the body, its shank runs in two igus xiros
  polymer ball bearings (BB-684-B180-30-GL, 4 × 9 × 4, glass balls, no rust), and its thread
  comes out of the body. Brass spacers under the head
  and under a nyloc nut on the thread clamp both inner rings. The shaft is then captive both
  ways, so the same unit works standing (vane) and hanging (rotor). The vane and rotor hubs
  are housings: a hex pocket slides over the nut and the thread end and is glued with epoxy.
- **Sensing:** a Ø4 × 2 diametric magnet is glued on each bolt head, on the axis.
  The E73 carrier board PCB-04 holds both sensors: a TMAG5273 3D Hall sensor (I²C) at its
  top end reads the vane angle, a TMR latch at its bottom end counts rotor turns
  (2 edges per turn).
- **Vane:** one plate from the tail to the hub, joined to the hub over its full height (stiff);
  1787 mm², centroid 33 mm aft of the axis (the same area × lever arm as the earlier 1240 mm²
  triangle at 47 mm). Balanced by an M8 stainless counterweight – a bolt with its head cut off,
  cut to the length the model solves – in a holder on the opposite side.
- **Rotor:** three cups on flat strips (10 mm wide, 2 mm high, low drag). Each cup is a "teardrop" half
  shell – a sphere band with a 45° roof and a flat floor – with the same volume as the earlier
  hemisphere (1155 mm³).
- **Electronics – all in the head:** the head board PCB-04 (14.2 × 23.6 mm) carries the
  E73 nRF52840 BLE module (antenna end up, clear of the aluminium mast top), both magnet
  sensors, a BMP390 (pressure, temperature; vent in the body) and a LIS2DW12
  accelerometer (heel, pitch). No regulator: every chip runs straight from the cell.
- **Base** at the mast top, power only: BQ25504 solar harvester (PCB-03), LiFePO4 14250 cell,
  flexible solar cells on the lid. A 2-core cable (VBAT, GND) runs up through the rod.

## Status – 3D model rev C5 (2026-12-13)
The head is modelled in code with [build123d](https://github.com/gumyr/build123d) (OpenCascade):
`python 3D_design/tern_head.py` builds all parts, checks them and writes STEP, STL, the
section drawing (PDF/DXF), the pictures above and the assembly pictures. Current results:

| | |
|---|---|
| printed parts (PETG) | body 3.3 g + 3.1 g (two halves), vane 6.1 g, rotor 6.2 g |
| body | 59.2 mm long (axis), Ø17, lugs ±3 mm on the split plane |
| vane | counterweight M8 × 13.7 stainless (4.4 g), centre of mass 0.01 mm from the axis |
| interference | none between any two parts |
| clearance (full turn) | rotor–rod 9.0 mm, hub–body 0.5 mm, bolt head and nut–body 0.4 mm |
| magnet to sensor | 1.6 mm (TMAG5273, vane), 2.4 mm (TMR latch, rotor) |
| head board | PCB-04 from KiCad (STEP) in the model, E73 to body 0.44 mm |

Rev C5 splits the body into two halves so the bearings and the carrier board can be laid in,
and uses uncut M4 A4 hex bolts as shafts. The head is inside and the thread points out into
the hub: the bolt's 14 mm thread inside the body would have made it 24 mm longer.
Rev C4 replaced C3's two different bearings by this one ball-bearing unit (C3's rotor
could not have worked: its downward cone tip cannot carry a hub hanging below it) and put
both sensors on the E73 carrier.

## Status – electronics and cost (2026-12-13)
- **Schematics** for PCB-04 (head) and PCB-03 (base) are written in Python and generated as
  KiCad 10 projects, ERC clean.
- **PCB-04 layout** is placed and routed by a script: DRC clean, tracks at 0/45/90°, checked
  in the 3D model.
- **PCB-03 layout** (base, 16 × 16 mm for now) is done the same way, DRC clean.
- The base housing, ordering the boards and the firmware are next.
- **Cost estimate:** about 72 USD per sensor when building five, about 213 USD for a single
  one (PCB orders, set-up fees and shipping are fixed) – see [`bom/`](bom/).

<img src="docs/images/pcb04_revC1_front_back.png" alt="PCB-04 head board, front and back" height="300">

Next steps: [`backlog.md`](backlog.md).

Older revisions (rev A model, rev B drawing set, rev C1 Onshape exports) are in [`_bak/`](_bak/).

## Repository
| Folder | Content |
|---|---|
| [`3D_design/`](3D_design/) | rev C5 model (`tern_head.py`), STEP/STL exports, section drawing |
| [`assembly/`](assembly/) | step-by-step assembly guide with pictures |
| [`bom/`](bom/) | bill of materials and cost estimate |
| [`electronics/`](electronics/) | rev C PCB plan; PCB-04 head (schematic, layout) and PCB-03 base (schematic) |
| [`software/`](software/) | firmware in CircuitPython (to come), flashing |
| [`docs/images/`](docs/images/) | pictures for this README |
| [`_bak/`](_bak/) | superseded revisions, kept for reference |

## Printing
Printed parts in ASA (UV-stable) or PETG. Rev C5: no print pauses (all magnets sit on the bolt
heads). The body halves are exported ready to print, split face down on the bed, without
supports (the cavity roof bridges about 10 mm). Vane and rotor print standing upright on their
flat bottoms, without supports: no surface flatter than 45°. FDM allowances for the bearing
seats are still open (see the backlog).

## Licence
Hardware: CERN-OHL-P-2.0 · Software: MIT – see [LICENSE](LICENSE).
