"""Wind sensor geometry for the drawing set.

Source of truth: dict P in ../model.py (parsed with ast; cadquery is not needed).
Values model.py derives inline (sleeve pocket positions, jewel level, ...) are
re-derived here with the same formulas and listed in D.
All 2D sections are (X, Z) shapely polygons in model mm; plan views are (X, Y).
"""
import ast, math, os
from shapely.geometry import Polygon, box, Point, LineString
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "..", "model.py")


def load_P(path=MODEL):
    tree = ast.parse(open(path, encoding="utf-8").read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "P":
            return {kw.arg: ast.literal_eval(kw.value) for kw in node.value.keywords}
    raise RuntimeError("P not found in model.py")


P = load_P()
p = P
# ---- derived values (same formulas as model.py) ----
D = dict(
    cav_r=P["body_od"] / 2 - P["body_wall"],            # 4.8
    cav_bot=P["body_bot"] + 1.5,                         # -32.5
    sock_r=P["rod_od"] / 2 + 1.5, sock_len=22.0,         # Ø11 x 22
    rodbore_r=P["rod_od"] / 2 + 0.05, rodbore_s0=4.0,    # Ø8.05 from s=4
    rodpass_r=P["rod_id"] / 2, rodpass_s=(-2.0, 6.0),    # Ø6
    # rev B: wire channel moved out x 2.9 -> 3.5 (web to tube seat 0.3 -> 0.9)
    wirech_x=3.5, wirech_r=0.6, wirech_z=(P["cavity_top"] - 0.5, P["cavity_top"] + 1.5),
    slot_body=(0.3, 3.9, -3.2, -2.0, 0.6),               # x0,x1,z0,z1,half-y
    slot_tube=(0.5, 2.5, -3.2, -2.0, 0.5),
    pin_bot=26.0, pin_cyl_top=P["tube_top"] + 0.9, pin_tip=P["tube_top"] + 0.9 + 1.1, pin_tip_r=0.05,
    # rev B: speed magnet / DRV5032 plane z 23.5 -> 22.5 (between the cup hub sleeves)
    sliver=(-0.55, -0.15, 20.9, 24.1, 1.0), drv=(-0.15, 0.25, 21.8, 23.2, 0.55), drv_zc=22.5,
    tmag_h=1.45, tmag_l=2.9, tmag_w=1.6,
    bore_r=2.3,
    ring_z0=P["washer_t"] + 0.5,
    # rev B: vane hub sleeves pressed from the top through a continuous %%c5.5 bore, lower one
    # seated on a shoulder at z 5.1 (magnet roof 0.5 -> 0.8)
    vs1=5.1, vs2=P["vane_hub_top"] - P["sleeve_len"],
    # rev B: booms, fin and counterweight holder sit on the print bed (z 0.8) -> no support
    boom_z=P["washer_t"] + 1.5, boom_r=1.5, boom_x=(-108.0, -5.8), cwboom_x=(5.8, 26.0),
    cw_x=(26.0, 39.0), cw_r=5.0, cw_zc=P["washer_t"] + 5.0,          # printed holder %%c10 x 13
    brass_x=(27.0, 39.0), brass_r=4.0,                               # brass rod %%c8 x 12, glued
    fin=(-109.0, -67.0, P["washer_t"], P["washer_t"] + 30.0, 0.6),
    jewel_z=(30.4, 31.9), jewel_r=1.5, jewel_cone=(0.9, 0.6),
    # rev B: cup hub sleeves pressed from below through a continuous %%c5.5 bore to a shoulder at 28.5
    cs1=P["cup_hub_bot"], cs2=24.5, cbore_top=28.5,
    smag_x=(3.55, 5.55), smag_hole_x=(3.55, 6.5), smag_z=22.5, smag_r=1.0,
    arm_r0=5.0,
    pcb_stop_r=4.2,                                    # rev B: %%c8.4 stop ring locates the disc PCB
)
D["pcb_top"] = P["cavity_top"] - 0.2 - D["tmag_h"]          # -5.65
D["pcb_bot"] = D["pcb_top"] - P["pcb_t"]
D["ring_z1"] = D["ring_z0"] + P["ring_h"]


def rect(x0, x1, z0, z1):
    return box(min(x0, x1), min(z0, z1), max(x0, x1), max(z0, z1))


def along(p0, ang_deg, s0, s1, hw):
    """Rectangle along direction ang (deg, from +X, CCW) from s0 to s1, half width hw."""
    a = math.radians(ang_deg)
    d = (math.cos(a), math.sin(a)); n = (-d[1], d[0])
    pts = []
    for s, w in ((s0, -hw), (s1, -hw), (s1, hw), (s0, hw)):
        pts.append((p0[0] + d[0] * s + n[0] * w, p0[1] + d[1] * s + n[1] * w))
    return Polygon(pts)


def along_pt(p0, ang_deg, s, w=0.0):
    a = math.radians(ang_deg)
    return (p0[0] + math.cos(a) * s - math.sin(a) * w, p0[1] + math.sin(a) * s + math.cos(a) * w)


def sym(x0, x1, z0, z1):
    """Rotationally symmetric ring cut by the XZ plane: two rectangles +-x."""
    return unary_union([rect(x0, x1, z0, z1), rect(-x1, -x0, z0, z1)])


def circle_pts(cx, cy, r, a0=0, a1=360, n=None):
    n = n or max(8, int(abs(a1 - a0) / 3))
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


# =====================================================================
# HEAD, section y = 0 (XZ), viewed from -Y (X right, Z up)
# =====================================================================
HEAD_ROD_ANG = 180 + P["rod_angle"]        # aft-down: direction (-cos30, -sin30)
J0 = (0.0, P["rod_joint_z"])


def head_sections(variant="A"):
    R = P["body_od"] / 2
    S = {}
    body_bot = P["body_bot"]; jz = P["rod_joint_z"]
    if variant == "B":                     # shortened body, joint moved up
        body_bot, jz = VB["body_bot"], VB["joint_z"]
    j0 = (0.0, jz)
    cav_bot = body_bot + 1.5
    body = unary_union([rect(-R, R, body_bot, 0), along(j0, HEAD_ROD_ANG, 0, D["sock_len"], D["sock_r"])])
    body = body.difference(rect(-D["cav_r"], D["cav_r"], cav_bot, D["pcb_top"]))
    body = body.difference(rect(-D["pcb_stop_r"], D["pcb_stop_r"], D["pcb_top"] - 0.01, P["cavity_top"]))
    body = body.difference(along(j0, HEAD_ROD_ANG, D["rodbore_s0"], 34, D["rodbore_r"]))
    body = body.difference(along(j0, HEAD_ROD_ANG, *D["rodpass_s"], D["rodpass_r"]))
    if variant == "B":                     # potting cavity between rod end and body cavity
        body = body.difference(along(j0, HEAD_ROD_ANG, VB["pot_s"][0], VB["pot_s"][1], VB["pot_r"]))
    body = body.difference(rect(-P["tube_od"] / 2, P["tube_od"] / 2, P["tube_bot"], P["tube_bot"] + 10))
    body = body.difference(rect(D["wirech_x"] - D["wirech_r"], D["wirech_x"] + D["wirech_r"], *D["wirech_z"]))
    x0, x1, z0, z1, _ = D["slot_body"]
    body = body.difference(rect(x0, x1, z0, z1))
    S["body"] = body
    tube = sym(P["tube_id"] / 2, P["tube_od"] / 2, P["tube_bot"], P["tube_top"])
    x0, x1, z0, z1, _ = D["slot_tube"]
    S["tube"] = tube.difference(rect(x0, x1, z0, z1))
    r = P["tube_id"] / 2
    S["pin"] = Polygon([(-r, D["pin_bot"]), (r, D["pin_bot"]), (r, D["pin_cyl_top"]),
                        (D["pin_tip_r"], D["pin_tip"]), (-D["pin_tip_r"], D["pin_tip"]), (-r, D["pin_cyl_top"])])
    x0, x1, z0, z1, _ = D["sliver"]; S["sliver"] = rect(x0, x1, z0, z1)
    x0, x1, z0, z1, _ = D["drv"]; S["drv"] = rect(x0, x1, z0, z1)
    S["disc"] = rect(-P["pcb_d"] / 2, P["pcb_d"] / 2, D["pcb_bot"], D["pcb_top"])
    S["tmag"] = rect(-D["tmag_l"] / 2, D["tmag_l"] / 2, D["pcb_top"], D["pcb_top"] + D["tmag_h"])
    S["washer"] = sym(P["washer_id"] / 2, P["washer_od"] / 2, 0, P["washer_t"])
    rod_s0 = 4.0
    S["rod"] = unary_union([along(j0, HEAD_ROD_ANG, rod_s0, rod_s0 + P["rod_len_shown"], P["rod_od"] / 2)]).difference(
        along(j0, HEAD_ROD_ANG, rod_s0 - 1, rod_s0 + P["rod_len_shown"] + 1, P["rod_id"] / 2))
    S["cable"] = along(j0, HEAD_ROD_ANG, -1, P["rod_len_shown"] + 4, 1.4)
    # ---- vane ----
    z0v = P["washer_t"]
    hub = rect(-R, R, z0v, P["vane_hub_top"])
    if variant == "B":
        hub = unary_union([hub, sym(R, VB["skirt_or"], VB["vskirt_z0"], z0v + 1.0)])
        hub = unary_union([hub, rect(-VB["skirt_ir"], VB["skirt_ir"], VB["vskirt_z0"], z0v + 1.0)]).difference(
            rect(-VB["skirt_ir"], VB["skirt_ir"], VB["vskirt_z0"] - 1, z0v))
    hub = hub.difference(rect(-P["ring_od"] / 2, P["ring_od"] / 2, D["ring_z0"], D["ring_z1"]))
    hub = hub.difference(rect(-D["bore_r"], D["bore_r"], z0v - 1, P["vane_hub_top"] + 1))
    hub = hub.difference(rect(-P["sleeve_od"] / 2, P["sleeve_od"] / 2, D["vs1"], P["vane_hub_top"] + 1))
    bz, br = D["boom_z"], D["boom_r"]
    boom = rect(D["boom_x"][0], D["boom_x"][1], bz - br, bz + br)
    cwb = rect(D["cwboom_x"][0], D["cwboom_x"][1], bz - br, bz + br)
    cz = D["cw_zc"]
    cw = rect(D["cw_x"][0], D["cw_x"][1], cz - D["cw_r"], cz + D["cw_r"]).difference(
        rect(D["brass_x"][0], D["cw_x"][1] + 1, cz - D["brass_r"] - 0.1, cz + D["brass_r"] + 0.1))
    S["brass"] = rect(D["brass_x"][0], D["brass_x"][1], cz - D["brass_r"], cz + D["brass_r"])
    S["cw_solid"] = rect(D["cw_x"][0], D["cw_x"][1], cz - D["cw_r"], cz + D["cw_r"])
    fx0, fx1, fz0, fz1, _ = D["fin"]
    fin = rect(fx0, fx1, fz0, fz1)
    S["vane_hub"] = hub
    S["vane"] = unary_union([hub, boom, cwb, cw, fin])
    S["boom"], S["cwboom"], S["cw"], S["fin"] = boom, cwb, cw, fin
    S["ring"] = sym(P["ring_id"] / 2, P["ring_od"] / 2, D["ring_z0"], D["ring_z1"])
    S["vsl1"] = sym(P["sleeve_id"] / 2, P["sleeve_od"] / 2, D["vs1"], D["vs1"] + P["sleeve_len"])
    S["vsl2"] = sym(P["sleeve_id"] / 2, P["sleeve_od"] / 2, D["vs2"], D["vs2"] + P["sleeve_len"])
    # ---- cups ----
    cb, ct = P["cup_hub_bot"], P["cup_hub_top"]
    ch = rect(-R, R, cb, ct)
    if variant == "B":
        ch = unary_union([ch, sym(R, VB["skirt_or"], VB["cskirt_z0"], cb + 1.0),
                          rect(-VB["skirt_ir"], VB["skirt_ir"], VB["cskirt_z0"], cb + 1.0)]).difference(
            rect(-VB["skirt_ir"], VB["skirt_ir"], VB["cskirt_z0"] - 1, cb))
    ch = ch.difference(rect(-D["bore_r"], D["bore_r"], cb - 3, D["jewel_z"][0]))
    ch = ch.difference(rect(-D["jewel_r"], D["jewel_r"], *D["jewel_z"]))
    ch = ch.difference(rect(-P["sleeve_od"] / 2, P["sleeve_od"] / 2, cb - 3, D["cbore_top"]))
    ch = ch.difference(rect(D["smag_hole_x"][0], D["smag_hole_x"][1], D["smag_z"] - D["smag_r"], D["smag_z"] + D["smag_r"]))
    az, ar = P["arm_z"], P["arm_d"] / 2
    arm0 = rect(D["arm_r0"], P["cup_r"], az - ar, az + ar)
    S["cup_hub"] = ch
    S["cup"] = unary_union([ch, arm0])
    S["arm0"] = arm0
    S["csl1"] = sym(P["sleeve_id"] / 2, P["sleeve_od"] / 2, D["cs1"], D["cs1"] + P["sleeve_len"])
    S["csl2"] = sym(P["sleeve_id"] / 2, P["sleeve_od"] / 2, D["cs2"], D["cs2"] + P["sleeve_len"])
    jr, (cr, ch_) = D["jewel_r"], D["jewel_cone"]
    jz0, jz1 = D["jewel_z"]
    t = D["pin_tip_r"]           # model.py: makeCone(0.9, 0.05, 0.6) -> flat r0.05 at the apex
    S["jewel"] = Polygon([(-jr, jz0), (-cr, jz0), (-t, jz0 + ch_), (t, jz0 + ch_), (cr, jz0), (jr, jz0), (jr, jz1), (-jr, jz1)])
    S["smag"] = rect(D["smag_x"][0], D["smag_x"][1], D["smag_z"] - D["smag_r"], D["smag_z"] + D["smag_r"])
    return S


# variant B proposals (drawn on layer VARIANT_B only; rev A unchanged)
VB = dict(
    body_bot=-26.5,         # ~20 mm below the sensor disc (disc bottom -6.45)
    joint_z=-18.5,          # rod joint moved up 7.5 mm
    pot_s=(-1.0, 4.0), pot_r=3.6,   # Ø7.2 potting cavity between cable passage and rod end
    skirt_or=7.2, skirt_ir=6.4,     # drip skirt Ø14.4 / Ø12.8 -> 0.4 radial gap over Ø12
    vskirt_z0=-1.6,                 # vane-hub skirt hangs 1.6 below body top (over body)
    cskirt_z0=13.6,                 # cup-hub skirt overlaps vane hub top by 1.4
)


def head_exterior():
    """Outlines for the 1:1 side view (from -Y)."""
    R = P["body_od"] / 2
    E = {}
    E["body"] = unary_union([rect(-R, R, P["body_bot"], 0), along(J0, HEAD_ROD_ANG, 0, D["sock_len"], D["sock_r"])])
    E["washer"] = rect(-P["washer_od"] / 2, P["washer_od"] / 2, 0, P["washer_t"])
    S = head_sections()
    E["vane"] = unary_union([rect(-R, R, P["washer_t"], P["vane_hub_top"]), S["boom"], S["cwboom"], S["cw_solid"], S["fin"]])
    E["cup_hub"] = rect(-R, R, P["cup_hub_bot"], P["cup_hub_top"])
    E["rod"] = along(J0, HEAD_ROD_ANG, D["sock_len"], 4 + P["rod_len_shown"], P["rod_od"] / 2)
    return E


def cup_projection(k):
    """Projection of cup k (0,120,240 deg) onto XZ, seen from -Y. Returns (centre_x, y_depth, o)."""
    a = math.radians(120 * k)
    cx, cy = P["cup_r"] * math.cos(a), P["cup_r"] * math.sin(a)
    o = (math.sin(a), -math.cos(a))           # opening direction (model: -Y rotated by a)
    return cx, cy, o


# =====================================================================
# BASE
# =====================================================================
BL, BW, BH, BWALL, BR = 70.0, 44.0, 26.0, 2.0, 4.0
B_SP = (BL / 2 - 3, 11.0)            # socket start (x, z), y = 0
B_ANG = 30.0
LID_T, SOLAR = 1.6, (64.0, 38.0, 0.6)
CELL = dict(x0=-30.0, x1=-5.0, y=8.0, z=BWALL + 7.6, r=7.25)
PCB = dict(cx=10.0, cy=-10.0, l=36.0, w=18.0, t=1.0, z0=BWALL + 4)
COMP = {  # name: (cx, cy, sx, sy, sz)  on top of PCB, z0 = 7
    "E73": (17, -10, 18, 13, 2.2), "BQ25570": (2, -14, 3.5, 3.5, 0.9),
    "LSM6DSO": (2, -6, 2.5, 3.0, 0.9), "BME280": (-2, -17.5, 2.5, 2.5, 0.95)}   # rev B: BME280 off the standoff at (-6,-17)
STANDOFFS = ((-6, -17), (26, -17), (-6, -3), (26, -3))
VENT = dict(x=-5.0, z=8.0, r=3.0)
PLATE = (90.0, 50.0, 3.0)


def base_section_y0():
    """Section B-B (y = 0, XZ)."""
    S = {}
    outer = rect(-BL / 2, BL / 2, 0, BH)
    sock = along(B_SP, B_ANG, 0, 26, 5.5)
    housing = unary_union([outer, sock]).difference(rect(-BL / 2 + BWALL, BL / 2 - BWALL, BWALL, BH + 5))
    a = math.radians(B_ANG)
    bore0 = (B_SP[0] + 4 * math.cos(a), B_SP[1] + 4 * math.sin(a))
    pass0 = (B_SP[0] - 8 * math.cos(a), B_SP[1] - 8 * math.sin(a))
    housing = housing.difference(along(bore0, B_ANG, 0, 40, 4.05)).difference(along(pass0, B_ANG, 0, 30, 3.0))
    S["housing"] = housing
    S["lid"] = rect(-BL / 2, BL / 2, BH, BH + LID_T)
    S["solar"] = rect(-SOLAR[0] / 2, SOLAR[0] / 2, BH + LID_T, BH + LID_T + SOLAR[2])
    S["rod"] = along(bore0, B_ANG, 0, 60, 4).difference(along(bore0, B_ANG, -1, 61, 3))
    S["plate"] = rect(-PLATE[0] / 2, PLATE[0] / 2, -PLATE[2], 0)
    S["cradle_cut"] = None
    return S


def base_cradle_xz():
    """Battery cradle seen from -Y (it starts at y=0 -> lies on the cutting plane)."""
    c = rect(CELL["x0"] - 1, CELL["x1"] + 1, BWALL, BWALL + 3)
    return c


if __name__ == "__main__":
    print(P)
    print(D)
    S = head_sections()
    for k, v in S.items():
        print(k, round(v.area, 3), [round(b, 3) for b in v.bounds])
