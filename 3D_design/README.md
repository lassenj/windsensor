# 3D design

Rev C5 (rotor below the body, vane on top, one bearing unit for both, body in two bolted halves) is modelled in code: [`tern_head.py`](tern_head.py),
using [build123d](https://github.com/gumyr/build123d) (OpenCascade B-rep, exact STEP).

```
pip install build123d
python tern_head.py
```

The script builds the printed and purchased parts in one coordinate system (z = 0 at the body
top, Z = spindle axis, rod towards −X), solves the counterweight (M8 stainless) for static balance of
the vane, checks every pair of parts for interference and the moving parts for clearance over a
full turn, and writes STEP, STL, the section drawing, the pictures and the assembly pictures
(`../assembly/images/`). A full run takes about 5 minutes (the head board's KiCad STEP is loaded from
`../electronics/PCB-04_head/PCB-04_head.step`).

**3D view:** [complete head rev C5](stl/tern_head_assembly_revC5.stl) (opens in GitHub's STL viewer).

| Path | Content |
|---|---|
| `tern_head.py` | head model, current revision C5 (build123d); all dimensions are constants at the top or in the part functions |
| `step/` | `tern_head_assembly_revC5.step` (all parts, named and coloured) |
| `stl/` | rev C5: `tern_P-01a_body_half_plusY`, `tern_P-01b_body_half_minusY` (split face down, ready to print), `tern_P-02_vane`, `tern_P-03_rotor` (mm); and `tern_head_assembly` (all parts incl. purchased, for viewing) |
| `drawings/head_revC5_section.*` | section Y = 0 through the head, PDF 1:1 on A4 and DXF (one layer per part) |

Older models and tools (rev A CadQuery model, rev B ZWCAD drawing scripts, Onshape scripts rev C1–C3): [`../_bak/3D_design/`](../_bak/3D_design/).
