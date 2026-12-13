"""Tern masthead wind sensor - head, modelled in build123d (OpenCascade B-rep).

    python tern_head.py            build, check, export STEP/STL, section drawing, preview and assembly images

Rev C5. Layout, bottom to top: cup rotor below the body (clear of the 30 deg rod), body with the
electronics, vane on top: one plate from the tail to the hub, counterweight (M8 stainless) opposite.
Vane and rotor print standing upright on a flat bottom, no overhang flatter than 45 deg.

Coordinates in mm. Z = spindle axis (up), +X = forward, the rod runs aft-down (-X) at 30 deg below
horizontal. z = 0 is the top face of the body.

Body: two halves split on the XZ plane (Y = 0), each printed split face down, held by 5 bolts M2x6
(ISO 4762 A4) with nuts M2 (ISO 4032 A4) in hex pockets of the -Y half. Bearings, shafts, carrier PCB
and rod are laid into the open -Y half; the rod is clamped between the halves. Both halves have a 45 deg
bevel 0.8 mm on the outer edge of the split face: closed, the seam is a V-groove 1.6 x 0.8 all round,
filled with silicone sealant (stepped in 0.2 mm = print layers, Y is the print direction).

One bearing unit, used twice (vane: body top, pointing up; rotor: body bottom, pointing down):
  shaft = hex bolt M4x30 ISO 4014 / DIN 931 A4, used as bought (shank 16, thread 14)
  head inside the body, brass spacer 5x4.1x1 under the head on the inner bearing's inner ring
  2 polymer ball bearings igus xiros BB-684-B180-30-GL 4x9x4 (glass balls) in the body, 2 mm shoulder between them, lips on both sides
  thread out of the body: brass spacer 5x4.1x5.5 on the outer bearing's inner ring, nyloc nut M4
  (ISO 10511 / DIN 985 A4) -> both inner rings clamped; set in the open body half, thread end held with pliers
  hub (vane / rotor) = housing: hex pocket open towards the body slides over the nut, blind bore over the
  thread end, filled with epoxy -> the hub is glued onto nut and bolt, closed on top
  magnet D4x2 diametric glued on the bolt head; the sensor sits on the axis in front of it:
  TMAG5273 (vane angle) at the top and a TMR latch (rotor pulses) at the bottom of the head board PCB-04
"""
import math
from pathlib import Path

from build123d import (Axis, Box, Color, Compound, Cone, Plane, Polyline, Pos, RegularPolygon, Rot, Solid, Sphere,
                       export_step, export_stl, extrude, make_face, revolve, section)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REV = "revC5"

RHO_PRINT = 1.27e-3   # g/mm3, PETG solid (ASA 1.07)
RHO_BRASS = 8.47e-3   # g/mm3, CuZn39Pb3 (spacers)
RHO_STEEL = 7.95e-3   # g/mm3, stainless A2/A4

# ---------------------------------------------------------------- parameters (mm)
# bearing unit, local coordinate u = depth into the body from its outer face (negative = into the hub)
SHAFT_R = 2.0
BOLT_L, BOLT_B = 30.0, 14.0             # M4x30 ISO 4014: length under head, thread length
HEAD_K, HEX_E = 2.8, 7.66               # hex head M4: height, across corners (s 7)
NUT_M = 5.0                             # nyloc M4 ISO 10511 height (s 7)
BRG_RO, BRG_W = 4.5, 4.0                # igus xiros BB-684-B180-30-GL 4x9x4 (B180 rings and cage, glass balls)
LIP, LIP_R = 0.5, 3.0                   # lip in front of the outer bearing (touches the outer ring only)
BRG_OUT_U = LIP                         # 0.5
BRG_IN_U = BRG_OUT_U + BRG_W + 2.0      # 6.5 (2 mm shoulder between the bearings)
U_LIP2 = BRG_IN_U + BRG_W + 0.6         # 11.1: inner lip ends, head chamber starts
SPACER_RO, SPACER_L = 2.5, 1.0          # brass tube 5x4.1, 1 mm slice
U_HEAD = BRG_IN_U + BRG_W + SPACER_L    # 11.5: bearing face of the bolt head
U_HEAD_END = U_HEAD + HEAD_K            # 14.3
MAG_R, MAG_L = 2.0, 2.0                 # magnet D4x2 diametric, glued on the head
U_MAG_END = U_HEAD_END + MAG_L          # 16.3
U_THREAD = U_HEAD - (BOLT_L - BOLT_B)   # -4.5: thread starts (shank 16)
U_BOLT_END = U_HEAD - BOLT_L            # -18.5
U_NUT = U_THREAD - 0.5                  # -5.0: nut face (0.5 mm past the thread start)
U_NUT_END = U_NUT - NUT_M               # -10.0: nut top = bottom of the hub pocket
SPACER2_L = BRG_OUT_U - U_NUT           # 5.5: outer spacer, outer bearing inner ring to nut
HUB_GAP = 0.5                           # hub face to body face
HUB_R = 5.6                             # hub round the nut pocket
POCKET_RC = 7.3 / math.sqrt(3)          # hex pocket s 7.3, corner radius 4.21
CHAMBER_R = 4.6                         # body chamber round the turning head

SENSOR_GAP, CAR_LEN = 1.5, 23.6         # magnet face to carrier edge; carrier length (E73 + sensors)
Z_VANE_FACE = 0.0                       # body top
Z_ROTOR_FACE = -(2 * U_MAG_END + 2 * SENSOR_GAP + CAR_LEN)   # -59.2: bottom face of the body

ROD_ANG, JOINT_Z = 30.0, Z_ROTOR_FACE / 2 - 3.0               # rod: deg below horizontal, meets the axis here
SOCK_R, SOCK_END = 5.5, 27.5            # rod socket on the body
RODBORE_R, RODBORE_S0 = 4.0, 11.0       # rod bore = rod (clamped by the halves), rod end at s 11
RODPASS_R = 3.0                         # wire passage into the cavity
ROD_R, ROD_ID_R, ROD_SHOWN = 4.0, 3.0, 150.0

# rotor: 3 cups, each a "teardrop" half shell (sphere band +-45 deg, 45 deg cone roof, flat floor on the print bed)
# so the rotor prints upright without support; inner volume = the rev C4 hemisphere cup (r 8.2)
CUP_RAD, CUP_WALL = 34.0, 0.8
CUP_VOL = 2 / 3 * math.pi * 8.2 ** 3    # 1155 mm3 per cup
CUP_TOP = Z_ROTOR_FACE - 8.0            # -67.2: cup top as rev C4 (keeps the clearance to the rod)
ARM_X0, ARM_W, ARM_H = 5.0, 10.0, 2.0   # arm: flat strip 10 wide, 2 high, lying on the print bed (low drag)

# vane: one plate (fin) from the tail to the hub, over the full hub height; prints upright on its flat bottom
SKIRT_R = 7.5                           # vane rain skirt over the body top (body r 6)
Z_VBED = -2.0                           # vane bottom = skirt bottom = print bed
FIN_T, WEB_T = 1.2, 2.0                 # fin plate; web carrying the counterweight holder
FIN_TOP, FIN_FLAT = 43.5, 11.0          # fin height at the tail; flat top at the tail
FIN_REF = [(-6.0, 3.5), (-68.0, 3.5), (-68.0, 43.5)]   # rev C4 fin triangle: the new fin keeps its area moment
Z_BOOM = 5.0                            # counterweight axis
X_HOLDER, HOLDER_R = 8.0, 5.0
CW_D, CW_D2 = 8.0, 7.188                # counterweight: M8 thread (stainless bolt, head cut off); pitch diameter
                                        # for its mass

CAR_W, CAR_T = 14.2, 0.8                # PCB-04 carrier, y -1.6..-0.8, in a groove of the -Y half
CAR_TOP = -U_MAG_END - SENSOR_GAP       # -17.8
CAR_BOT = CAR_TOP - CAR_LEN             # -38.4
E73_W, E73_L, E73_T = 13.0, 18.0, 3.0        # Ebyte drawing: 13 x 18 x 3.0
E73_TOP = CAR_TOP - 3.4

SEAL = 0.8                              # sealing bevel on the split edge, per half (V-groove 1.6 x 0.8)
SEAL_STEP = 0.2                         # = layer height (the halves print with Y up)

# split bolts M2x6 ISO 4762 + nut ISO 4032, along Y; lugs +-3 thick on the split plane
LUG_T, LUG_R, LUG_X = 3.0, 3.2, 10.6
M2_HOLE, M2_HEAD_R, M2_HEAD_K = 1.1, 1.9, 2.0
M2_NUT_RC, M2_NUT_M, M2_POCKET_RC, M2_POCKET_D = 4.0 / math.sqrt(3), 1.6, 4.16 / math.sqrt(3), 1.7

# ---------------------------------------------------------------- helpers
GREY, STEEL, MAGNET = Color(0.92, 0.92, 0.88), Color(0.65, 0.67, 0.70), Color(0.30, 0.30, 0.33)
GREY2 = Color(0.80, 0.82, 0.86)
PCB, BRASS, BEARING = Color(0.10, 0.45, 0.20), Color(0.80, 0.65, 0.25), Color(0.55, 0.57, 0.62)
BLUE, ORANGE, BLACK, CHIP = Color(0.15, 0.40, 0.75), Color(0.95, 0.55, 0.10), Color(0.12, 0.12, 0.12), Color(0.2, 0.2, 0.22)


def profile(pts):
    """closed (x, z) polygon as a face in the XZ plane (global coordinates)"""
    return make_face(Plane.XZ * Polyline(*pts, close=True))


def rev_z(pts):
    """turned part: (r, z) half-profile revolved about the Z axis"""
    return revolve(profile(pts), Axis.Z, 360)


def rect(x0, z0, x1, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def cyl(p0, p1, r):
    """solid cylinder from point p0 to p1"""
    d = [b - a for a, b in zip(p0, p1)]
    h = math.sqrt(sum(c * c for c in d))
    return Solid.make_cylinder(r, h, Plane(origin=p0, z_dir=d))


def zcyl(r, z0, z1, x=0.0, y=0.0):
    return cyl((x, y, min(z0, z1)), (x, y, max(z0, z1)), r)


def ring(ri, ro, z0, z1):
    return rev_z(rect(ri, min(z0, z1), ro, max(z0, z1)))


def box(x0, y0, z0, x1, y1, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def hex_prism(rc, p0, axis, h):
    """hexagonal prism, corner radius rc, base centre p0, height h along a unit axis"""
    x_dir = (1, 0, 0) if abs(axis[0]) < 0.9 else (0, 1, 0)
    return extrude(Plane(origin=p0, x_dir=x_dir, z_dir=axis) * RegularPolygon(rc, 6), amount=h)


def rod_pt(s, off=0.0):
    """point on the rod axis at distance s from the joint, shifted off along the rod normal (XZ)"""
    c, sn = math.cos(math.radians(ROD_ANG)), math.sin(math.radians(ROD_ANG))
    return (-c * s - sn * off, 0.0, JOINT_Z - sn * s + c * off)


def part(shape, label, color):
    shape = Solid(shape.solids()[0].wrapped) if len(shape.solids()) == 1 else shape
    shape.label, shape.color = label, color
    return shape


def moved(p, x=0.0, y=0.0, z=0.0):
    q = Pos(x, y, z) * p
    q.label, q.color = p.label, p.color
    return q


# ---------------------------------------------------------------- bearing unit
def zu(face, d, u):
    """global z of depth u into the body; d = -1 for the top face (inward = down), +1 for the bottom face"""
    return face + d * u


def bearing_unit(face, d, who):
    """purchased parts of one bearing unit, as a dict"""
    z = lambda u: zu(face, d, u)
    head = hex_prism(HEX_E / 2, (0, 0, z(U_HEAD)), (0, 0, d), HEAD_K)
    bolt = head + zcyl(SHAFT_R, z(U_HEAD), z(U_BOLT_END))
    nut = hex_prism(HEX_E / 2, (0, 0, z(U_NUT)), (0, 0, -d), NUT_M) - zcyl(SHAFT_R, z(U_NUT + 1), z(U_NUT - NUT_M - 1))
    return {
        "bolt": part(bolt, f"Hex bolt M4x30 ISO 4014 A4 = shaft ({who})", STEEL),
        "brg_out": part(ring(SHAFT_R, BRG_RO, z(BRG_OUT_U), z(BRG_OUT_U + BRG_W)), f"Ball bearing igus xiros BB-684-B180-30-GL 4x9x4 outer ({who})", BEARING),
        "brg_in": part(ring(SHAFT_R, BRG_RO, z(BRG_IN_U), z(BRG_IN_U + BRG_W)), f"Ball bearing igus xiros BB-684-B180-30-GL 4x9x4 inner ({who})", BEARING),
        "spacer": part(ring(SHAFT_R, SPACER_RO, z(BRG_IN_U + BRG_W), z(U_HEAD)), f"Brass spacer 5x4.1x1 ({who})", BRASS),
        "spacer2": part(ring(SHAFT_R, SPACER_RO, z(BRG_OUT_U), z(U_NUT)), f"Brass spacer 5x4.1x5.5 ({who})", BRASS),
        "magnet": part(zcyl(MAG_R, z(U_HEAD_END), z(U_MAG_END)), f"Magnet D4x2 diametric N35 ({who})", MAGNET),
        "nut": part(nut, f"Nyloc nut M4 ISO 10511 A4 ({who})", STEEL),
    }


def bearing_seat(face, d):
    """cutting tool in the body: front lip hole, two bearing bores, shoulder hole, rear lip hole"""
    z = lambda u: zu(face, d, u)
    t = zcyl(LIP_R, z(-0.1), z(U_LIP2 + 0.1))
    t += zcyl(BRG_RO, z(BRG_OUT_U), z(BRG_OUT_U + BRG_W))
    t += zcyl(BRG_RO, z(BRG_IN_U), z(BRG_IN_U + BRG_W))
    return t


def hub_seat(face, d):
    """cutting tool for the hub (the bolt housing): hex pocket open towards the body over spacer and nut,
    blind bore over the thread end"""
    z = lambda u: zu(face, d, u)
    u0 = -HUB_GAP + 0.3                                             # starts in the gap -> open
    cut = hex_prism(POCKET_RC, (0, 0, z(u0)), (0, 0, -d), u0 - U_NUT_END)
    cut += zcyl(SHAFT_R + 0.1, z(U_NUT_END + 0.1), z(U_BOLT_END - 0.3))
    return cut


# ---------------------------------------------------------------- printed parts
def lug(c, a):
    """bolt lug on the split plane: round end at c=(x, z), bar back to the anchor a, +-LUG_T in Y"""
    dx, dz = c[0] - a[0], c[1] - a[1]
    n = math.hypot(dx, dz)
    nx, nz = -dz / n * LUG_R, dx / n * LUG_R
    bar = extrude(profile([(a[0] + nx, a[1] + nz), (c[0] + nx, c[1] + nz), (c[0] - nx, c[1] - nz), (a[0] - nx, a[1] - nz)]),
                  amount=LUG_T, both=True)
    return bar + cyl((c[0], -LUG_T, c[1]), (c[0], LUG_T, c[1]), LUG_R)


def bolt_positions():
    F, zb = Z_ROTOR_FACE, U_LIP2 + 6.4                                # zb 17.5: bolts just past the neck
    lo, hi = rod_pt(16, -6.6), rod_pt(22, 6.6)
    return [  # (bolt (x, z), lug anchor (x, z))
        ((LUG_X, -zb), (6.5, -zb)),
        ((-LUG_X, -zb), (-6.5, -zb)),
        ((LUG_X, F + zb), (6.5, F + zb)),
        ((lo[0], lo[2]), (rod_pt(16)[0], rod_pt(16)[2])),       # under the rod, by the body
        ((hi[0], hi[2]), (rod_pt(22)[0], rod_pt(22)[2])),       # over the rod, socket end
    ]


def seal_groove(outer):
    """cutting tool: 45 deg bevel along the outer edge of the split plane, as 0.2 mm steps (print layers).
    At height |y| = h the band within (SEAL - h) of the outline is removed; offsets done in shapely."""
    from shapely.geometry import Polygon
    S = section(outer, section_by=Plane.XZ).faces()[0]
    pts = []
    for e in S.outer_wire().order_edges():
        k = 2 if e.geom_type.name == "LINE" else 48
        pts += [(q.X, q.Z) for q in (e.position_at(i / k) for i in range(k))]
    P = Polygon(pts).buffer(0)
    tool, h = None, 0.0
    while h < SEAL - 1e-6:
        w = SEAL - h - SEAL_STEP / 2
        inner = profile(list(P.buffer(-w, join_style=2).simplify(0.02).exterior.coords)[:-1])
        sl = extrude(S, amount=h + SEAL_STEP, both=True) - extrude(inner, amount=h + SEAL_STEP + 0.1, both=True)
        tool = sl if tool is None else tool + sl
        h += SEAL_STEP
    return tool


def body():
    F = Z_ROTOR_FACE
    S = U_LIP2 + 0.9                                                 # 12.0: end of the slim neck (r 6) round the bearings
    outer = rev_z([(0, 0), (6, 0), (6, -S), (8.5, -S - 2.5), (8.5, F + S + 2.5), (6, F + S), (6, F), (0, F)])
    outer += cyl(rod_pt(0), rod_pt(SOCK_END), SOCK_R)
    for c, a in bolt_positions():
        outer += lug(c, a)
    seal = seal_groove(outer)
    cavity = rev_z([(0, -U_LIP2), (CHAMBER_R, -U_LIP2), (CHAMBER_R, -S - 1.0), (7.3, -S - 3.7), (7.3, F + S + 3.7),
                    (CHAMBER_R, F + S + 1.0), (CHAMBER_R, F + U_LIP2), (0, F + U_LIP2)])
    b = outer - cavity - bearing_seat(Z_VANE_FACE, -1) - bearing_seat(F, +1)
    b -= cyl(rod_pt(RODBORE_S0), rod_pt(SOCK_END + 1), RODBORE_R)  # rod bore
    b -= cyl(rod_pt(-1), rod_pt(RODBORE_S0 + 0.5), RODPASS_R)      # wire passage
    zm = (CAR_TOP + CAR_BOT) / 2
    b -= cyl((0, 5, zm), (0, 9.5, zm), 1.5)                         # vent (+Y half)
    b -= box(-CAR_W / 2 - 0.2, -1.75, CAR_BOT - 0.1, CAR_W / 2 + 0.2, -0.65, CAR_TOP + 0.1)   # carrier groove (-Y half)
    for (x, z), _ in bolt_positions():
        b -= cyl((x, -LUG_T - 0.1, z), (x, LUG_T + 0.1, z), M2_HOLE)
        b -= hex_prism(M2_POCKET_RC, (x, -LUG_T - 0.1, z), (0, 1, 0), M2_POCKET_D + 0.1)
    return b - seal


def body_halves(b):
    big = 200
    hp = part(b & box(-big, 0, -big, big, big, big), f"P-01a Body half +Y, bolt heads ({REV})", GREY)
    hn = part(b & box(-big, -big, -big, big, 0, big), f"P-01b Body half -Y, nuts + carrier ({REV})", GREY2)
    return hp, hn


def area_moment(pts):
    """area and first moment about the Z axis (sum of area * x) of a closed (x, z) polygon"""
    A = Mx = 0.0
    for (x0, z0), (x1, z1) in zip(pts, pts[1:] + pts[:1]):
        c = x0 * z1 - x1 * z0
        A += c / 2
        Mx += (x0 + x1) * c / 6
    return abs(A), Mx if A > 0 else -Mx


def vane_top():
    return -(U_BOLT_END - 1.0)                                      # hub end 1 mm past the bolt end: 19.5


def fin_pts(x_tail):
    return [(-HUB_R + 0.5, Z_VBED), (x_tail, Z_VBED), (x_tail, FIN_TOP), (x_tail + FIN_FLAT, FIN_TOP),
            (-HUB_R + 0.5, vane_top())]


def web_pts(L):
    xe = X_HOLDER + L + 1
    return [(HUB_R - 0.5, Z_VBED), (xe, Z_VBED), (xe, Z_BOOM + HOLDER_R), (HUB_R - 0.5, vane_top())]


def fin_tail():
    """tail position: the fin's side area has the same moment about the axis (area x lever arm) as rev C4's"""
    ref = area_moment(FIN_REF)[1]
    lo, hi = -120.0, -20.0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if area_moment(fin_pts(mid))[1] < ref else (lo, mid)
    return round((lo + hi) / 2, 1)


def teardrop_x(r, zc, x0, x1):
    """bar along X with a teardrop section (circle + 45 deg roof), for holes printed with X horizontal"""
    c = cyl((x0, 0, zc), (x1, 0, zc), r)
    k = r / math.sqrt(2)
    tri = make_face(Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) *
                    Polyline((-k, zc + k), (k, zc + k), (0, zc + r * math.sqrt(2)), close=True))
    return c + extrude(tri, amount=x1 - x0)


def vane_without_counterweight(x_tail):
    top = vane_top()
    cut = hub_seat(Z_VANE_FACE, -1)
    hub = rev_z([(0, HUB_GAP), (SKIRT_R - 1.0, HUB_GAP), (SKIRT_R - 1.0, Z_VBED), (SKIRT_R, Z_VBED),
                 (SKIRT_R, HUB_GAP + 1.2), (HUB_R, HUB_GAP + 3.1), (HUB_R, top), (0, top)])
    fin = extrude(profile(fin_pts(x_tail)), amount=FIN_T / 2, both=True)
    fin -= zcyl(SKIRT_R - 1.0, Z_VBED - 1, HUB_GAP)                 # keep the skirt free inside
    return hub + fin - cut


def counterweight(L):
    """printed web + holder for an M8 x L stainless counterweight (holder minus bore), and the counterweight.
    Holder: teardrop section on a flat foot down to the print bed; bore teardrop too (no support)."""
    x0, xe = X_HOLDER, X_HOLDER + L + 1
    printed = extrude(profile(web_pts(L)), amount=WEB_T / 2, both=True)
    printed -= zcyl(SKIRT_R - 1.0, Z_VBED - 1, HUB_GAP)
    printed += teardrop_x(HOLDER_R, Z_BOOM, x0, xe) + box(x0, -HOLDER_R, Z_VBED, xe, HOLDER_R, Z_BOOM)
    printed -= teardrop_x(CW_D / 2 + 0.1, Z_BOOM, x0 + 1, xe + 1)
    weight = cyl((x0 + 1, 0, Z_BOOM), (x0 + 1 + L, 0, Z_BOOM), CW_D2 / 2)
    return printed, weight


def moment_x(shape, rho):
    return rho * shape.volume * shape.center().X


def vane():
    """vane + counterweight: tail from the fin area moment (as rev C4), counterweight length solved for static
    balance about the axis (centre of mass on Z)"""
    x_tail = fin_tail()
    base = vane_without_counterweight(x_tail)

    def total(L):
        p, b = counterweight(L)
        return moment_x(base + p, RHO_PRINT) + moment_x(b, RHO_STEEL)
    lo, hi = 1.0, 60.0
    for _ in range(25):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if total(mid) > 0 else (mid, hi)
    L = round((lo + hi) / 2, 1)
    base = vane_without_counterweight(x_tail)
    m_tail = moment_x(base, RHO_PRINT)
    p, b = counterweight(L)
    v = base + p
    return (part(v, f"P-02 Vane ({REV})", BLUE), part(b, f"Counterweight M8x{L} stainless (vane)", STEEL), L, m_tail,
            x_tail)


def teardrop(r, xc, zc, z_floor):
    """sphere r at (xc, 0, zc) with a 45 deg cone roof (tangent), cut flat at z_floor"""
    k = r / math.sqrt(2)
    t = Pos(xc, 0, zc) * Sphere(r) + Pos(xc, 0, zc + k + k / 2) * Cone(k, 0, k)
    return t - box(xc - r - 1, -r - 1, z_floor - 2 * r, xc + r + 1, r + 1, z_floor)


def cup_geometry():
    """inner radius for the cup volume; outer = inner + wall; centre so the cup top stays at CUP_TOP"""
    def vol(ri):
        ro = ri + CUP_WALL
        zc = CUP_TOP - ro * math.sqrt(2)
        z_bed = zc - ro / math.sqrt(2)
        t = teardrop(ri, 0, zc, z_bed + CUP_WALL)
        return t.volume / 2
    lo, hi = 6.0, 10.0
    for _ in range(25):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if vol(mid) < CUP_VOL else (lo, mid)
    ri = (lo + hi) / 2
    ro = ri + CUP_WALL
    zc = CUP_TOP - ro * math.sqrt(2)
    return ri, ro, zc, zc - ro / math.sqrt(2)


def rotor():
    F = Z_ROTOR_FACE
    ri, ro, zc, z_bed = cup_geometry()
    z_top = F - HUB_GAP
    cut = hub_seat(F, +1)
    hub = rev_z([(0, z_top), (HUB_R, z_top), (HUB_R, z_bed + 10.0), (6.5, z_bed + 7.5), (6.5, z_bed), (0, z_bed)])
    inner = teardrop(ri, CUP_RAD, zc, z_bed + CUP_WALL)
    cup = teardrop(ro, CUP_RAD, zc, z_bed) - inner
    cup -= box(CUP_RAD - ro - 1, -ro - 1, z_bed - 1, CUP_RAD + ro + 1, 0.0, CUP_TOP + 1)    # open towards -Y
    arm_h = ARM_H                                                   # ends half-way into the cup wall
    cup += box(ARM_X0, -ARM_W / 2, z_bed, CUP_RAD, ARM_W / 2, z_bed + arm_h) - teardrop(ro - CUP_WALL / 2, CUP_RAD, zc,
                                                                                         z_bed - 1)
    r = hub
    for a in (0, 120, 240):
        r += Rot(0, 0, a) * cup
    return part(r - cut, f"P-03 Rotor ({REV})", ORANGE), (ri, ro, zc, z_bed, arm_h)


# ---------------------------------------------------------------- purchased parts and electronics
PCB04_STEP = ROOT / "electronics/PCB-04_head/PCB-04_head.step"


def electronics():
    """PCB-04 from its KiCad STEP (electronics/PCB-04_head/layout.py; origin at the board top edge on the axis,
    x to the right seen from the front, y up, z out of the front). The front faces +Y here, so
    board x -> model -X, board y -> model +Z, board z -> model +Y, board back face at y = -1.6.
    Returns [board with passives, TMAG5273, TMR latch, E73 block] (the E73 has no 3D model in KiCad)."""
    if PCB04_STEP.exists():
        from build123d import Location, import_step
        loc = Location(Plane(origin=(0, -1.6, CAR_TOP), x_dir=(-1, 0, 0), z_dir=(0, 1, 0)))
        kids = list(import_step(str(PCB04_STEP)).children)
        pick = lambda name: [c.moved(loc) for c in kids if c.label == name]
        tmag, tmr = pick("SOT-23-6"), pick("SOT-23-3")
        rest = [c.moved(loc) for c in kids if c.label not in ("SOT-23-6", "SOT-23-3")]
        return [
            part(Compound(rest), "PCB-04 head board with passives, LIS2DW12, BMP390 (KiCad STEP)", PCB),
            part(tmag[0], "TMAG5273A1 SOT-23-6 (vane angle)", CHIP),
            part(tmr[0], "TMR bipolar latch SOT-23-3 (rotor)", CHIP),
            part(box(-E73_W / 2, -0.8, E73_TOP - E73_L, E73_W / 2, -0.8 + E73_T, E73_TOP), "E73-2G4M08S1C (antenna end up)",
                 Color(0.75, 0.75, 0.78)),
        ]
    return [
        part(box(-CAR_W / 2, -1.6, CAR_BOT, CAR_W / 2, -1.6 + CAR_T, CAR_TOP), "PCB-04 E73 carrier with TMAG5273 + DRV5032", PCB),
        part(box(-0.8, -0.8, CAR_TOP - 3.1, 0.8, 0.65, CAR_TOP - 0.2), "TMAG5273A2 SOT-23-6 (vane angle, X-Z axes)", CHIP),
        part(box(-0.55, -0.8, CAR_BOT + 0.4, 0.55, -0.4, CAR_BOT + 1.8), "DRV5032 X2SON omnipolar (rotor, 2 pulses/rev)", CHIP),
        part(box(-E73_W / 2, -0.8, E73_TOP - E73_L, E73_W / 2, -0.8 + E73_T, E73_TOP), "E73-2G4M08S1C (antenna end up)", Color(0.75, 0.75, 0.78)),
    ]


def split_bolts():
    bolts, nuts = [], []
    for i, ((x, z), _) in enumerate(bolt_positions(), 1):
        b = cyl((x, -LUG_T, z), (x, LUG_T, z), 1.0) + cyl((x, LUG_T, z), (x, LUG_T + M2_HEAD_K, z), M2_HEAD_R)
        n = hex_prism(M2_NUT_RC, (x, -LUG_T, z), (0, 1, 0), M2_NUT_M) - cyl((x, -LUG_T - 1, z), (x, 0, z), 1.0)
        bolts.append(part(b, f"Bolt M2x6 ISO 4762 A4 #{i}", STEEL))
        nuts.append(part(n, f"Nut M2 ISO 4032 A4 #{i}", STEEL))
    return bolts, nuts


def rod_part(length=ROD_SHOWN):
    r = cyl(rod_pt(RODBORE_S0), rod_pt(RODBORE_S0 + length), ROD_R) - cyl(rod_pt(RODBORE_S0 - 1), rod_pt(RODBORE_S0 + length + 1), ROD_ID_R)
    return part(r, f"Mast rod 8x6 (shown {length:.0f})", BLACK)


# ---------------------------------------------------------------- checks
def interference(parts, tol=1e-2):
    bad = []
    for i, a in enumerate(parts):
        for b in parts[i + 1:]:
            ba, bb = a.bounding_box(), b.bounding_box()
            if (ba.min.X > bb.max.X or bb.min.X > ba.max.X or ba.min.Y > bb.max.Y or bb.min.Y > ba.max.Y
                    or ba.min.Z > bb.max.Z or bb.min.Z > ba.max.Z):
                continue
            v = (a & b).volume
            if v > tol:
                bad.append((a.label, b.label, v))
    return bad


def clearance(moving, static, steps=12, span=360):
    """minimum distance between parts rotating about Z and a set of static parts"""
    mv, st = Compound(moving), Compound(static)
    return min((Rot(0, 0, span * k / steps) * mv).distance_to(st) for k in range(steps))


def inertia_zz(shape, rho):
    return shape.matrix_of_inertia[2][2] * rho


# ---------------------------------------------------------------- outputs
def mesh(shape, tol=0.02, ang=0.1, max_edge=1.5):
    """triangles; long ones are split so the painter's sort in preview_png gets the depth order right"""
    verts, tris = shape.tessellate(tol, ang)
    verts = [(v.X, v.Y, v.Z) for v in verts]
    out = []
    todo = [tuple(t) for t in tris]
    while todo:
        t = todo.pop()
        p = [verts[i] for i in t]
        e = [math.dist(p[k], p[(k + 1) % 3]) for k in range(3)]
        if max(e) <= max_edge:
            out.append(t)
            continue
        k = e.index(max(e))                                # split the longest edge at its middle
        a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
        verts.append(tuple((u + v) / 2 for u, v in zip(verts[a], verts[b])))
        m = len(verts) - 1
        todo += [(a, m, c), (m, b, c)]
    return verts, out


def preview_png(parts, path, elev=18, azim=-60, zoom=1.3, size=(8, 9), labels=()):
    """shaded ortho view; all triangles in one collection so they are depth-sorted together.
    labels: (text, (x, y, z)) callouts"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    fig = plt.figure(figsize=size, dpi=150)
    ax = fig.add_subplot(projection="3d")
    ax.set_proj_type("ortho")
    light = np.array([0.4, -0.6, 0.8]); light /= np.linalg.norm(light)
    tris, cols = [], []
    for p in parts:
        v, t = mesh(p, 0.05, 0.2)
        V = np.array(v); T = np.array(t)
        tri = V[T]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        shade = 0.45 + 0.55 * np.clip(np.abs(n @ light), 0, 1)
        base = np.array(tuple(p.color)[:3])
        tris.append(tri)
        cols.append(np.clip(base[None, :] * shade[:, None], 0, 1))
    tri = np.vstack(tris)
    ax.add_collection3d(Poly3DCollection(tri, facecolors=np.vstack(cols), edgecolors="none"))
    A = tri.reshape(-1, 3)
    lo, hi = A.min(0), A.max(0)
    ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect(tuple(np.maximum(hi - lo, 1e-3)), zoom=zoom)
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    for text, (x, y, z) in labels:
        ax.text(x, y, z, text, fontsize=8, zorder=10,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="0.5", lw=0.4, alpha=0.9))
    fig.tight_layout()
    fig.savefig(path, transparent=False, facecolor="white")
    plt.close(fig)
    crop_png(path)


def crop_png(path, pad=30):
    from PIL import Image, ImageChops
    im = Image.open(path).convert("RGB")
    bb = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
    if bb:
        im.crop((max(bb[0] - pad, 0), max(bb[1] - pad, 0), min(bb[2] + pad, im.width), min(bb[3] + pad, im.height))).save(path)


def section_drawing(parts, png, pdf, dxf, title):
    """cut at Y = 0 (XZ plane), one colour per part, scale 1:1 on A4 in the PDF"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path as MPath
    from build123d import ExportDXF, Unit

    cut_faces = []
    for p in parts:
        s = section(p, section_by=Plane.XZ)
        faces = s.faces() if s is not None else []
        cut_faces.append((p, faces))

    def wire_xy(w, n=64):
        pts = []
        for e in w.order_edges():
            k = 2 if e.geom_type.name == "LINE" else n
            pts += [(q.X, q.Z) for q in (e.position_at(i / k) for i in range(k))]
        return pts

    fig = plt.figure(figsize=(8.27, 11.69))                 # A4 portrait, axes in mm 1:1
    ax = fig.add_axes([0, 0, 1, 1])
    W, H = 210.0, 297.0
    ox, oz = 130.0, 210.0                                    # sheet position of the head origin
    ax.set_xlim(-ox, W - ox); ax.set_ylim(-oz, H - oz); ax.set_aspect("equal"); ax.axis("off")
    dx = ExportDXF(unit=Unit.MM)
    used = set()
    for p, faces in cut_faces:
        layer = "".join(ch if ch.isalnum() or ch in " -_." else "_" for ch in p.label)[:60]
        if layer in used:
            continue
        used.add(layer)
        dx.add_layer(layer)
        for f in faces:
            verts, codes = [], []
            for w in [f.outer_wire()] + f.inner_wires():
                pts = wire_xy(w)
                verts += pts + [pts[0]]
                codes += [MPath.MOVETO] + [MPath.LINETO] * (len(pts) - 1) + [MPath.CLOSEPOLY]
            ax.add_patch(PathPatch(MPath(verts, codes), facecolor=tuple(p.color)[:3], edgecolor="black", lw=0.25,
                                   alpha=0.9))
            dx.add_shape(Rot(90, 0, 0) * f, layer=layer)       # XZ section -> drawing XY
    ax.axvline(0, color="0.4", lw=0.3, ls=(0, (8, 2, 1, 2)))   # spindle axis
    ax.text(W - ox - 8, -oz + 8, title, ha="right", va="bottom", fontsize=8, family="monospace")
    ax.text(-ox + 8, H - oz - 8, "Section Y = 0 (XZ), scale 1:1 on A4, mm", ha="left", va="top", fontsize=7)
    fig.savefig(pdf)
    ax.set_xlim(-75, 50); ax.set_ylim(-85, 45)             # PNG: head only, rod cut off
    for t in ax.texts:
        t.set_visible(False)
    fig.set_size_inches(125 / 25.4, 130 / 25.4)
    fig.savefig(png, dpi=300)
    plt.close(fig)
    dx.write(dxf)


def assembly_images(hp, hn, v, brass, r, U_vane, U_rotor, elec, bolts, nuts, out):
    """step images for assembly/README.md"""
    out.mkdir(parents=True, exist_ok=True)
    F = Z_ROTOR_FACE
    # 1: bearing unit, exploded along the axis (vane unit, shown upside up)
    ex = {"bolt": -22, "spacer": -12, "brg_in": -6, "brg_out": 0, "spacer2": 6, "nut": 14, "magnet": -32}
    parts = [moved(U_vane[k], z=dz) for k, dz in ex.items()]
    hub = part(v & zcyl(SKIRT_R + 0.1, -3, 21), "vane hub (detail)", BLUE)
    parts.append(moved(hub, z=30))
    preview_png(parts, out / "01_bearing_unit.png", elev=12, azim=-55, zoom=1.0, size=(6, 9), labels=[
        ("vane hub, pocket below", (9, 0, 44)), ("nyloc nut M4", (6, 0, 19)), ("spacer 5x4.1x3.5", (6, 0, 7)),
        ("outer bearing", (6, 0, -1)),
        ("inner bearing", (6, 0, -12)), ("spacer 5x4.1x1", (6, 0, -21)), ("bolt M4x30", (6, 0, -36)),
        ("magnet D4x2", (6, 0, -46))])
    # 2: the open -Y half with bearing units, electronics and rod laid in (view into the half)
    units = [p for U in (U_vane, U_rotor) for p in U.values()]
    rod = rod_part(45)
    preview_png([hn] + nuts + units, out / "02_bearings_in_half.png", elev=25, azim=80, zoom=1.2, size=(8, 9))
    preview_png([hn] + nuts + units + elec + [rod], out / "03_carrier_and_rod.png", elev=25, azim=80, zoom=1.2,
                size=(8, 9))
    # 4: close with the +Y half and 5 bolts (exploded in +Y)
    preview_png([hn] + nuts + units + elec + [rod, moved(hp, y=22)] + [moved(b, y=34) for b in bolts],
                out / "04_close_body.png", elev=22, azim=60, zoom=1.2, size=(8, 9))
    # 5: hubs: epoxy in the pocket, push over nut and thread
    body_done = [hn, hp] + bolts + nuts + [rod]
    preview_png(body_done + units + [moved(v, z=30), moved(brass, z=30), moved(r, z=-30)],
                out / "05_hubs.png", elev=15, azim=-60, zoom=1.2, size=(8, 10))
    preview_png(body_done + units + [v, brass, r], out / "06_done.png", elev=18, azim=-60, size=(8, 9))


def main():
    full = body()
    hp, hn = body_halves(full)
    v, brass, L, m_tail, x_tail = vane()
    r, (cri, cro, czc, cbed, carm) = rotor()
    U_vane = bearing_unit(Z_VANE_FACE, -1, "vane")
    U_rotor = bearing_unit(Z_ROTOR_FACE, +1, "rotor")
    elec = electronics()
    bolts, nuts = split_bolts()
    rod = rod_part()
    printed = [hp, hn, v, r]
    purchased = list(U_vane.values()) + list(U_rotor.values()) + [brass] + elec + bolts + nuts
    allp = printed + purchased + [rod]

    print(f"body length {-Z_ROTOR_FACE:.1f} mm, rod joint z {JOINT_Z:.1f}")
    fa, fm = area_moment(fin_pts(x_tail))
    ra, rm = area_moment(FIN_REF)
    print(f"vane fin: tail x {x_tail}, area {fa:.0f} mm2 (rev C4 {ra:.0f}), centroid {fm / fa:+.1f} mm "
          f"(rev C4 {rm / ra:+.1f}), height {FIN_TOP - Z_VBED:.1f}")
    print(f"rotor cups: inner r {cri:.2f}, outer r {cro:.2f}, centre z {czc:.1f}, top {CUP_TOP:.1f}, print bed z "
          f"{cbed:.1f}, arm {ARM_W} wide x {carm:.1f} mm high; rotor height {Z_ROTOR_FACE - HUB_GAP - cbed:.1f} mm")
    print("printed parts (PETG):")
    for p in printed:
        print(f"  {p.label:44s} {p.volume:9.1f} mm3  {RHO_PRINT * p.volume:6.2f} g  solids {len(p.solids())}")
    mv, mb = RHO_PRINT * v.volume, RHO_STEEL * brass.volume
    cg = (mv * v.center().X + mb * brass.center().X) / (mv + mb)
    print(f"vane: tail moment without counterweight {m_tail:.1f} g*mm -> counterweight M8x{L} stainless ({mb:.2f} g),"
          f" vane total {mv + mb:.2f} g, centre of mass x {cg:+.3f} mm")
    print(f"  Izz vane {inertia_zz(v, RHO_PRINT) + inertia_zz(brass, RHO_STEEL):.0f} g*mm2,"
          f" rotor {inertia_zz(r, RHO_PRINT):.0f} g*mm2")

    bad = interference(allp)
    print("interference:", "none" if not bad else "")
    for a, c, vol in bad:
        print(f"  {a}  x  {c}: {vol:.3f} mm3")
    static = [hp, hn] + elec + bolts + nuts
    print(f"clearance over a full turn: rotor-rod {clearance([r], [rod], 24):.2f} mm,"
          f" rotor-body {clearance([r], [hp, hn] + bolts + nuts, 24):.2f} mm,"
          f" vane-body {clearance([v], [hp, hn], 24):.2f} mm")
    for who, U in (("vane", U_vane), ("rotor", U_rotor)):
        turning = [U["bolt"], U["spacer"], U["spacer2"], U["nut"], U["magnet"]]
        print(f"  {who} unit: bolt/spacers/nut/magnet to body + electronics {clearance(turning, static, 12):.2f} mm,"
              f" magnet to sensor {min(U['magnet'].distance_to(e) for e in elec[1:3]):.2f} mm")

    asm = Compound(children=allp, label=f"Tern head {REV}")
    (ROOT / "3D_design/step").mkdir(exist_ok=True)
    (ROOT / "3D_design/stl").mkdir(exist_ok=True)
    export_step(asm, str(ROOT / f"3D_design/step/tern_head_assembly_{REV}.step"))
    # STLs print-ready: body halves split face down on z = 0
    stl = {"P-01a_body_half_plusY": Rot(90, 0, 0) * hp, "P-01b_body_half_minusY": Rot(-90, 0, 0) * hn,
           "P-02_vane": v, "P-03_rotor": r}
    for tag, p in stl.items():
        export_stl(p, str(ROOT / f"3D_design/stl/tern_{tag}_{REV}.stl"), tolerance=0.01, angular_tolerance=0.1)
    export_stl(Compound(children=allp), str(ROOT / f"3D_design/stl/tern_head_assembly_{REV}.stl"),
               tolerance=0.02, angular_tolerance=0.15)
    img = ROOT / "docs/images"
    preview_png(printed + purchased + [rod_part(60)], img / f"head_{REV}_iso.png")
    full_p = part(full, f"P-01 Body ({REV})", GREY)
    section_drawing([full_p, v, r] + purchased + [rod], img / f"head_{REV}_section.png",
                    ROOT / f"3D_design/drawings/head_{REV}_section.pdf",
                    str(ROOT / f"3D_design/drawings/head_{REV}_section.dxf"),
                    f'TAKE FIVE wind sensor "Tern" - head {REV}\nsection Y=0, counterweight M8x{L}')
    assembly_images(hp, hn, v, brass, r, U_vane, U_rotor, elec, bolts, nuts, ROOT / "assembly/images")
    print("exported STEP, STL, preview, section and assembly images")


if __name__ == "__main__":
    main()
