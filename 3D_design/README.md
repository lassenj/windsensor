# 3D design

Rev C5 (rotor below the body, vane on top, one bearing unit for both, body in two bolted halves) is modelled in code: [`tern_head.py`](tern_head.py),
using [build123d](https://github.com/gumyr/build123d) (OpenCascade B-rep, exact STEP).

```
pip install build123d
python tern_head.py
```

The script builds the printed and purchased parts in one coordinate system (z = 0 at the body
top, Z = spindle axis, rod towards −X), solves the brass counterweight for static balance of
the vane, checks every pair of parts for interference and the moving parts for clearance over a
full turn, and writes STEP, STL, the section drawing, the pictures and the assembly pictures
(`../assembly/images/`). A full run takes about 45 s.

**3D view:** [complete head rev C5](stl/tern_head_assembly_revC5.stl) (opens in GitHub's STL viewer).

| Path | Content |
|---|---|
| `tern_head.py` | head model, current revision C5 (build123d); all dimensions are constants at the top or in the part functions |
| `model.py` | parametric CadQuery model (**rev A**, superseded) |
| `onshape/` | scripts and ids for the Onshape model (rev C1/C2, archive) |
| `step/` | `tern_head_assembly_revC5.step` (all parts, named and coloured); rev C1 from Onshape; `windsensor_head/base.step` from `model.py` (rev A) |
| `stl/` | rev C5: `tern_P-01a_body_half_plusY`, `tern_P-01b_body_half_minusY` (split face down, ready to print), `tern_P-02_vane`, `tern_P-03_rotor` (mm); rev C1: `tern_P-01_body`, `tern_P-02_vane`, `tern_P-03_rotor`; both and `tern_head_assembly` (all parts incl. purchased, for viewing) |
| `drawings/head_revC5_section.*` | section Y = 0 through the head, PDF 1:1 on A4 and DXF (one layer per part) |
| `drawings/` | ZWCAD drawing set rev B (`windsensor_rev_B.dwg`, not in the repository – generate it as below): geometry 1:1 in model space, one paper-space layout per sheet (A2/A3) |
| `cad_tools/` | Python and AutoLISP scripts that generate the drawing set |

## Regenerating the drawing set
ZWCAD 2025 Standard has no STEP import. The drawing set is therefore generated as AutoLISP:

```
cd 3D_design/cad_tools
python ws_sheets.py        # -> out/windsensor_rev_B.lsp   (geometry from ws_geom.py, dims from model.py)
python ws_measure.py       # -> out/measure.lsp            (clearance measurement)
```

Then, in a new ZWCAD drawing (save it as `drawings/windsensor_rev_B.dwg`):

```lisp
(load "<repo>/3D_design/cad_tools/out/windsensor_rev_B.lsp")
(load "<repo>/3D_design/cad_tools/out/measure.lsp")      ; -> out/measure.csv
(setq *root* "<repo>/" *rev* "B")
(load "<repo>/3D_design/cad_tools/plot_layouts.lsp")      ; -> docs/drawings/*.pdf
```

The plot step opens every PDF in the viewer.

| Script | Purpose |
|---|---|
| `ws_geom.py` | 2D section geometry (shapely) from `model.py`, plus the rev B design changes |
| `ws_draft.py` | LISP writer: layers, ISO text and dimension styles, layouts, viewports, title block |
| `ws_sheets.py` | the 11 sheets |
| `ws_measure.py` | measures clearances on the drawn geometry inside ZWCAD |
| `step_slice.py` | slices the STEP files (OCP) into `*_slice.json`, which sit on the REFERENCE layer |
| `check_vs_step.py` | compares the drawn sections with the STEP slices |

Requirements: Python 3.13 with `shapely`; `OCP` only for `step_slice.py`; CadQuery for `model.py`.
