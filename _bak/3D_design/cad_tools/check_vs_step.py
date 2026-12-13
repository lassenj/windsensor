"""Compare drawing section polygons (ws_geom) with the STEP slices (step_slice.py output)."""
import json, os
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize, unary_union
import ws_geom as G

HERE = os.path.dirname(os.path.abspath(__file__))


def step_region(polys, drop_axis):
    lines = []
    for pl in polys:
        pts = [(q[0], q[2]) if drop_axis == "y" else (q[0], q[1]) for q in pl]
        if len(pts) >= 2:
            lines.append(LineString(pts))
    merged = unary_union(lines)
    faces = list(polygonize(merged))
    # odd-even fill: a face belongs to the solid if it is covered an odd number of times by rings
    reg = None
    for f in faces:
        reg = f if reg is None else reg.symmetric_difference(f)
    return reg


def compare(mine, step):
    if step is None or step.is_empty:
        return None
    d = mine.symmetric_difference(step).area
    return round(mine.area, 3), round(step.area, 3), round(d, 4)


if __name__ == "__main__":
    H = json.load(open(os.path.join(HERE, "head_slice.json")))
    S = G.head_sections()
    pairs = {"body": "body", "spindle_tube_316": "tube", "pivot_pin_hardened": "pin", "drv_sliver_pcb": "sliver",
             "DRV5032_X2SON": "drv", "sensor_disc_pcb": "disc", "TMAG5273_SOT23": "tmag",
             "thrust_washer_iglidur": "washer", "rod_carbon_8x6": "rod", "cable_5core_2.8": "cable",
             "vane_hub_boom_fin": "vane", "ring_magnet_10x5x3_diametric": "ring", "vane_sleeve_1": "vsl1",
             "vane_sleeve_2": "vsl2", "cup_sleeve_1": "csl1", "cup_sleeve_2": "csl2",
             "sapphire_cup_jewel": "jewel", "speed_magnet_2x2": "smag"}
    rows = []
    for sn, mn in pairs.items():
        st = step_region(H[sn]["y0"], "y")
        rows.append((sn, mn, compare(S[mn], st)))
    # cup hub: STEP section also contains the 0deg cup rim -> compare inside r<=33 only
    from shapely.geometry import box
    st = step_region(H["cup_hub_arms_cups"]["y0"], "y")
    w = box(-30, 10, 25, 40)
    rows.append(("cup_hub_arms_cups (x<25)", "cup", compare(S["cup"].intersection(w), st.intersection(w))))
    for r in rows:
        print(f"{r[0]:32s} {r[1]:8s} mine/step/symdiff = {r[2]}")
    B = json.load(open(os.path.join(HERE, "base_slice.json")))
    SB = G.base_section_y0()
    for sn, mn in (("base_housing", "housing"), ("lid", "lid"), ("solar_cells_64x38", "solar"),
                   ("rod_stub", "rod"), ("masthead_plate", "plate")):
        st = step_region(B[sn]["y0"], "y")
        print(f"{sn:32s} {mn:8s} mine/step/symdiff = {compare(SB[mn], st)}")
