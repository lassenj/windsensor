# Onshape model (rev C1/C2 – archive)

> Not maintained. From rev C3 the head is modelled in [`../tern_revC3.py`](../tern_revC3.py)
> (build123d). The Onshape document was left half-way between C2 and C3 when the API quota
> ran out; `build_revC2.py` and `build_revC3.py` are kept as a record of the API approach.

Public document: [windsensor Tern](https://cad.onshape.com/documents/d537baeb9c5f2f2ad3964226/w/0bbbae7386d6a837981e5246)

| Element | Content |
|---|---|
| P-01 Body | head body: one half-profile revolve (cavities, PCB stop ring, tube seat, 45° step), rod socket 30°, rod bore, cable passage, wire slot and channel, BME280 vent |
| P-02 Vane | hub, tail boom, fin, counterweight boom and brass holder |
| P-03 Rotor | hub, three arms and cups (circular pattern), speed-magnet hole |
| Head purchased | spindle tube, pivot pin, jewel, sleeves, thrust washer, magnets, brass, PCB-01/02/04, TMAG5273, DRV5032, E73 – each a named part, in head coordinates |
| Rod | 8 × 6 mast rod (300 mm shown) |
| Head assembly | groups body / vane / rotor; vane and rotor on revolute mates about the spindle axis |
| Tern features | Feature Studio with a FeatureScript version of the head (`tern.fs`, paused) |

All parts are modelled in one coordinate system (origin = top of body on the spindle axis,
z up, rod towards −X), so the assembly needs no positioning.

## Scripts
The model is built with ordinary Onshape features (sketches, revolve, extrude, chamfer,
circular pattern) created through the REST API, so every feature stays editable in the UI.

| File | Purpose |
|---|---|
| `onshape_sync.py` | API access (keys from the environment or a `.env` file, never in the repository), `info`, `status`, Feature Studio upload |
| `osfeat.py` | helpers: sketch polygons/circles/lines in mm, construction axes, revolve and extrude, rename elements and parts, volume check |
| `onshape.json` | public ids of the document, Part Studios and assemblies |
| `tern.fs` | FeatureScript version of the head (compiles; paused) |

Keys: set `ONSHAPE_ACCESS_KEY` and `ONSHAPE_SECRET_KEY`, or point `ONSHAPE_ENV` at a `.env` file.
Python with `httpx`.

## Exports
`../stl/` and `../step/` hold exports of rev C1 (vane below the cup rotor).
`tern_head_assembly_revC1.stl` is the complete head; GitHub shows it as an interactive 3D view.
