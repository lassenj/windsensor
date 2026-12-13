# _bak – superseded revisions

Kept for reference; nothing here is needed for the current design (rev C5, see the [main README](../README.md)).
The folders mirror the original paths, so the old scripts still find each other.

| Path | Content |
|---|---|
| `3D_design/model.py` | rev A parametric CadQuery model |
| `3D_design/step/windsensor_head.step`, `windsensor_base.step` | rev A exports of `model.py` |
| `3D_design/step/`, `3D_design/stl/` `*_revC1.*` | rev C1 (vane below the rotor), exported from Onshape |
| `3D_design/onshape/` | Onshape API scripts and ids, rev C1–C3; the Onshape document is no longer maintained |
| `3D_design/cad_tools/` | Python/AutoLISP scripts that generate the rev B ZWCAD drawing set |
| `docs/drawings/` | rev B drawing set, one PDF per sheet |
| `docs/clearances.csv` | clearances measured in ZWCAD on the rev B geometry |
| `docs/images/` | rev C1 and rev A/B pictures |
| `electronics/README_revB.md` | rev B boards PCB-01/02/03 and the 5-core cable |

Earlier revisions: C1 (vane below the rotor) was modelled in
[Onshape](https://cad.onshape.com/documents/d537baeb9c5f2f2ad3964226/w/0bbbae7386d6a837981e5246);
its exports stay in `3D_design/stl/` and `3D_design/step/` here.
The Onshape document is no longer maintained and is left half-way between C2 and C3.


## Drawing set rev B (2026-12-12)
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


## Regenerating the rev B drawing set
ZWCAD 2025 Standard has no STEP import. The drawing set is therefore generated as AutoLISP:

```
cd _bak/3D_design/cad_tools
python ws_sheets.py        # -> out/windsensor_rev_B.lsp   (geometry from ws_geom.py, dims from model.py)
python ws_measure.py       # -> out/measure.lsp            (clearance measurement)
```

Then, in a new ZWCAD drawing (save it as `_bak/3D_design/drawings/windsensor_rev_B.dwg`):

```lisp
(load "<repo>/_bak/3D_design/cad_tools/out/windsensor_rev_B.lsp")
(load "<repo>/_bak/3D_design/cad_tools/out/measure.lsp")      ; -> out/measure.csv
(setq *root* "<repo>/_bak/" *rev* "B")
(load "<repo>/_bak/3D_design/cad_tools/plot_layouts.lsp")      ; -> docs/drawings/*.pdf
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
