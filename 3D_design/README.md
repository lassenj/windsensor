# 3D design

Rev C (E73 nRF52840 module moved into the sensor head) is modelled in Onshape: [windsensor Tern](https://cad.onshape.com/documents/d537baeb9c5f2f2ad3964226/w/0bbbae7386d6a837981e5246).
STL/STEP exports from Onshape go into `stl/` and `step/`.

| Path | Content |
|---|---|
| `model.py` | parametric CadQuery model; dict `P` is the source of truth for all dimensions (**still rev A**) |
| `step/` | STEP export of head and base from `model.py` (rev A) |
| `stl/` | print-ready STL files (to come) |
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
