"""Tern masthead wind sensor - head, modelled in build123d (OpenCascade B-rep).

    python tern_head.py            build, check, export STEP/STL, section drawing and preview

Rev C4. Layout, bottom to top: cup rotor below the body (clear of the 30 deg rod), body with the
electronics, vane on top with a triangular fin close to the axis.

Coordinates in mm. Z = spindle axis (up), +X = forward, the rod runs aft-down (-X) at 30 deg below
horizontal and meets the axis at z = -28. z = 0 is the top face of the body.

One bearing unit, used twice (vane: body top, pointing up; rotor: body bottom, pointing down):
  shaft D4 x 30 (1.4301), glued into the hub, turns with it
  2 ball bearings SMR74ZZ 4x7x2.5 pressed into the body, 5 mm apart -> takes load up and down
  the hub touches the outer bearing's inner ring; a brass sleeve 5x4.1x2 glued on the inner shaft end
  holds the inner bearing's inner ring -> shaft captive both ways
  magnet D4x2 diametric on the inner shaft end; the sensor sits on the axis in front of it:
  TMAG5273 (vane angle) at the top and DRV5032 (rotor pulses) at the bottom of the E73 carrier PCB-04
"""
import math
from pathlib import Path

from build123d import (Axis, Box, Color, Compound, Location, Plane, Polyline, Pos, Rot, Solid, Sphere,
                       export_step, export_stl, extrude, make_face, revolve, section)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REV = "revC4"

RHO_PRINT = 1.27e-3   # g/mm3, PETG solid (ASA 1.07)
RHO_BRASS = 8.47e-3   # g/mm3, CuZn39Pb3

# ---------------------------------------------------------------- parameters (mm)
ROD_ANG, JOINT_Z = 30.0, -28.0          # rod: deg below horizontal (aft), meets the axis at this z
SOCK_R, SOCK_END = 5.5, 27.5            # rod socket on the body
RODBORE_R, RODBORE_S0 = 4.05, 11.0      # rod bore (rod end at s 11, outside the cavity)
RODPASS_R = 3.0                         # wire passage into the cavity
ROD_R, ROD_ID_R, ROD_SHOWN = 4.0, 3.0, 150.0

# bearing unit, local coordinate u = depth into the body from its outer face
SHAFT_R, SHAFT_L = 2.0, 30.0
BRG_RO, BRG_W = 3.5, 2.5                # SMR74ZZ 4x7x2.5
BRG_OUT_U, BRG_IN_U = 0.2, 5.2          # bearing start depths (outer, inner)
SHOULDER_R = 3.0                        # bore shoulder behind the inner bearing
COLLAR_RO, COLLAR_L = 2.5, 2.0          # brass sleeve 5x4.1x2
MAG_R, MAG_L = 2.0, 2.0                 # magnet D4x2 diametric
HUB_GAP = 0.5                           # hub face to body face
U_SHAFT_END = BRG_IN_U + BRG_W + COLLAR_L          # 9.7: shaft end = collar end
U_MAG_END = U_SHAFT_END + MAG_L                    # 11.7

Z_VANE_FACE = 0.0                       # body top
Z_ROTOR_FACE = -50.0                    # bottom face of the rotor bearing boss
BODY_BOT = Z_ROTOR_FACE + BRG_IN_U + BRG_W         # -42.3: body bottom = boss top
CAV_FLOOR = BODY_BOT + 1.0              # -41.3
BOSS_R = 5.0

Z_ARM = -67.0                           # cup centre height
CUP_RAD, CUP_SR, CUP_WALL = 34.0, 9.0, 0.8
ARM_R, ARM_X0 = 1.25, 5.0

Z_BOOM, BOOM_R = 5.0, 1.5               # vane booms
FIN = [(-6.0, Z_BOOM - 1.5), (-68.0, Z_BOOM - 1.5), (-68.0, Z_BOOM + 38.5)]   # triangle in XZ
FIN_T = 1.2
X_HOLDER, HOLDER_R, BRASS_R = 8.0, 5.0, 4.0
VANE_HUB_R, SKIRT_R = 4.5, 7.5          # vane hub; rain skirt over the body top (body r 6)

CAR_W, CAR_T, CAR_TOP, CAR_BOT = 13.6, 0.8, -13.2, -36.8   # PCB-04 carrier (y -1.6..-0.8), TMAG/DRV on its front
E73_W, E73_L, E73_T, E73_TOP = 13.0, 18.0, 2.0, -16.6

# ---------------------------------------------------------------- helpers
GREY, STEEL, MAGNET = Color(0.92, 0.92, 0.88), Color(0.65, 0.67, 0.70), Color(0.30, 0.30, 0.33)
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


def rod_pt(s, off=0.0):
    """point on the rod axis at distance s from the joint, shifted off along the rod normal (XZ)"""
    c, sn = math.cos(math.radians(ROD_ANG)), math.sin(math.radians(ROD_ANG))
    return (-c * s - sn * off, 0.0, JOINT_Z - sn * s + c * off)


def part(shape, label, color):
    shape = Solid(shape.solids()[0].wrapped) if len(shape.solids()) == 1 else shape
    shape.label, shape.color = label, color
    return shape


# ---------------------------------------------------------------- bearing unit
def zu(face, d, u):
    """global z of depth u into the body; d = -1 for the top face (inward = down), +1 for the bottom face"""
    return face + d * u


def bearing_unit(face, d, who):
    """purchased parts of one bearing unit"""
    z = lambda u: zu(face, d, u)
    return [
        part(zcyl(SHAFT_R, z(U_SHAFT_END - SHAFT_L), z(U_SHAFT_END)), f"Shaft D4x{SHAFT_L:.0f} h6 1.4301 ({who})", STEEL),
        part(ring(SHAFT_R, BRG_RO, z(BRG_OUT_U), z(BRG_OUT_U + BRG_W)), f"Ball bearing SMR74ZZ 4x7x2.5 outer ({who})", BEARING),
        part(ring(SHAFT_R, BRG_RO, z(BRG_IN_U), z(BRG_IN_U + BRG_W)), f"Ball bearing SMR74ZZ 4x7x2.5 inner ({who})", BEARING),
        part(ring(SHAFT_R, COLLAR_RO, z(BRG_IN_U + BRG_W), z(U_SHAFT_END)), f"Brass sleeve 5x4.1x2 glued ({who})", BRASS),
        part(zcyl(MAG_R, z(U_SHAFT_END), z(U_MAG_END)), f"Magnet D4x2 diametric N35 ({who})", MAGNET),
    ]


def bearing_seat(face, d):
    """cutting tool in the body: bearing bore and the shoulder hole behind it"""
    z = lambda u: zu(face, d, u)
    return zcyl(BRG_RO, z(-0.1), z(BRG_IN_U + BRG_W)) + zcyl(SHOULDER_R, z(BRG_IN_U + BRG_W - 0.1), z(BRG_IN_U + BRG_W + 1.1))


def hub_seat(face, d, length):
    """hub features common to both units: contact ring on the inner race, shaft bore (glued); returns (add, cut)"""
    z = lambda u: zu(face, d, u)
    add = ring(SHAFT_R, 2.55, z(BRG_OUT_U), z(-HUB_GAP))
    cut = zcyl(SHAFT_R, z(BRG_OUT_U), z(U_SHAFT_END - SHAFT_L))
    return add, cut


# ---------------------------------------------------------------- printed parts
def body():
    outer = rev_z([(0, 0), (6, 0), (6, -9), (8.5, -11.5), (8.5, BODY_BOT), (BOSS_R, BODY_BOT), (BOSS_R, Z_ROTOR_FACE),
                   (0, Z_ROTOR_FACE)])
    outer += cyl(rod_pt(0), rod_pt(SOCK_END), SOCK_R)
    sh = -(BRG_IN_U + BRG_W + 1.0)                                  # -8.7: below the vane shoulder
    cavity = rev_z([(0, sh), (SHOULDER_R, sh), (7.3, sh - (7.3 - SHOULDER_R)), (7.3, CAV_FLOOR), (0, CAV_FLOOR)])
    b = outer - cavity - bearing_seat(Z_VANE_FACE, -1) - bearing_seat(Z_ROTOR_FACE, +1)
    b -= cyl(rod_pt(RODBORE_S0), rod_pt(SOCK_END + 1), RODBORE_R)  # rod bore
    b -= cyl(rod_pt(-1), rod_pt(RODBORE_S0 + 0.5), RODPASS_R)      # wire passage
    b -= cyl((0, 5, -32), (0, 9.5, -32), 1.5)                      # vent
    return part(b, f"P-01 Body ({REV})", GREY)


def vane_without_counterweight():
    add, cut = hub_seat(Z_VANE_FACE, -1, SHAFT_L)
    top = U_SHAFT_END - SHAFT_L                                     # shaft end in the hub (u < 0 -> z > 0)
    hub = rev_z([(0, HUB_GAP), (SKIRT_R - 1.0, HUB_GAP), (SKIRT_R - 1.0, -2.0), (SKIRT_R, -2.0), (SKIRT_R, HUB_GAP + 1.2),
                 (VANE_HUB_R, HUB_GAP + 2.7), (VANE_HUB_R, -top + 1.0), (0, -top + 1.0)])
    boom = cyl((FIN[1][0], 0, Z_BOOM), (-VANE_HUB_R + 0.5, 0, Z_BOOM), BOOM_R)
    fin = extrude(profile(FIN), amount=FIN_T / 2, both=True)
    return hub + add + boom + fin - cut


def counterweight(L):
    """printed boom + holder for a brass D8 x L (holder minus bore), and the brass itself"""
    x0 = X_HOLDER
    printed = cyl((VANE_HUB_R - 0.5, 0, Z_BOOM), (x0 + 0.5, 0, Z_BOOM), BOOM_R)
    printed += cyl((x0, 0, Z_BOOM), (x0 + L + 1, 0, Z_BOOM), HOLDER_R)
    printed -= cyl((x0 + 1, 0, Z_BOOM), (x0 + L + 2, 0, Z_BOOM), BRASS_R + 0.1)
    brass = cyl((x0 + 1, 0, Z_BOOM), (x0 + 1 + L, 0, Z_BOOM), BRASS_R)
    return printed, brass


def moment_x(shape, rho):
    return rho * shape.volume * shape.center().X


def vane():
    """vane + brass, brass length solved for static balance about the axis (centre of mass on Z)"""
    base = vane_without_counterweight()
    m_tail = moment_x(base, RHO_PRINT)

    def total(L):
        p, b = counterweight(L)
        return moment_x(base + p, RHO_PRINT) + moment_x(b, RHO_BRASS)
    lo, hi = 1.0, 60.0
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if total(mid) > 0 else (mid, hi)
    L = round((lo + hi) / 2, 1)
    p, b = counterweight(L)
    v = base + p
    return (part(v, f"P-02 Vane ({REV})", BLUE), part(b, f"Brass counterweight D8x{L} (vane)", BRASS), L, m_tail)


def rotor():
    add, cut = hub_seat(Z_ROTOR_FACE, +1, SHAFT_L)
    z_top = Z_ROTOR_FACE - HUB_GAP
    z_bot = zu(Z_ROTOR_FACE, +1, U_SHAFT_END - SHAFT_L) - 1.0      # 1 mm below the shaft end
    hub = rev_z([(0, z_top), (4.0, z_top), (4.0, Z_ARM + 6.0), (6.5, Z_ARM + 3.5), (6.5, z_bot), (0, z_bot)])
    cup = Pos(CUP_RAD, 0, Z_ARM) * Sphere(CUP_SR) - Pos(CUP_RAD, 0, Z_ARM) * Sphere(CUP_SR - CUP_WALL)
    cup -= box(CUP_RAD - CUP_SR - 1, -CUP_SR - 1, Z_ARM - CUP_SR - 1, CUP_RAD + CUP_SR + 1, 0.0, Z_ARM + CUP_SR + 1)
    cup += cyl((ARM_X0, 0, Z_ARM), (CUP_RAD - CUP_SR + 0.6, 0, Z_ARM), ARM_R)
    r = hub + add
    for a in (0, 120, 240):
        r += Rot(0, 0, a) * cup
    return part(r - cut, f"P-03 Rotor ({REV})", ORANGE)


# ---------------------------------------------------------------- purchased parts and electronics
def purchased(L_brass_part):
    P = bearing_unit(Z_VANE_FACE, -1, "vane") + bearing_unit(Z_ROTOR_FACE, +1, "rotor") + [
        L_brass_part,
        part(box(-CAR_W / 2, -1.6, CAR_BOT, CAR_W / 2, -1.6 + CAR_T, CAR_TOP), "PCB-04 E73 carrier with TMAG5273 + DRV5032", PCB),
        part(box(-0.8, -0.8, CAR_TOP - 3.1, 0.8, 0.65, CAR_TOP - 0.2), "TMAG5273A2 SOT-23-6 (vane angle, X-Z axes)", CHIP),
        part(box(-0.55, -0.8, CAR_BOT + 0.4, 0.55, -0.4, CAR_BOT + 1.8), "DRV5032 X2SON omnipolar (rotor, 2 pulses/rev)", CHIP),
        part(box(-E73_W / 2, -0.8, E73_TOP - E73_L, E73_W / 2, -0.8 + E73_T, E73_TOP), "E73-2G4M08S1C (antenna end up)", Color(0.75, 0.75, 0.78)),
    ]
    rod = cyl(rod_pt(RODBORE_S0), rod_pt(RODBORE_S0 + ROD_SHOWN), ROD_R) - cyl(rod_pt(RODBORE_S0 - 1), rod_pt(RODBORE_S0 + ROD_SHOWN + 1), ROD_ID_R)
    return P, part(rod, f"Mast rod 8x6 (shown {ROD_SHOWN:.0f})", BLACK)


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
    """minimum distance between a part rotating about Z and a set of static parts"""
    st = Compound(static)
    return min((Rot(0, 0, span * k / steps) * moving).distance_to(st) for k in range(steps))


def inertia_zz(shape, rho):
    return shape.matrix_of_inertia[2][2] * rho


# ---------------------------------------------------------------- outputs
def mesh(shape, tol=0.02, ang=0.1):
    verts, tris = shape.tessellate(tol, ang)
    return [(v.X, v.Y, v.Z) for v in verts], tris


def preview_png(parts, path, elev=18, azim=-60):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    fig = plt.figure(figsize=(8, 9), dpi=150)
    ax = fig.add_subplot(projection="3d")
    ax.set_proj_type("ortho")
    light = np.array([0.4, -0.6, 0.8]); light /= np.linalg.norm(light)
    allv = []
    for p in parts:
        v, t = mesh(p, 0.05, 0.2)
        V = np.array(v); T = np.array(t)
        tri = V[T]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        shade = 0.45 + 0.55 * np.clip(n @ light, 0, 1)
        base = np.array(tuple(p.color)[:3])
        cols = np.clip(base[None, :] * shade[:, None], 0, 1)
        ax.add_collection3d(Poly3DCollection(tri, facecolors=cols, edgecolors="none"))
        allv.append(V)
    A = np.vstack(allv)
    lo, hi = A.min(0), A.max(0)
    ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect(tuple(hi - lo), zoom=1.3)
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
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
    from build123d import ExportDXF, LineType, Unit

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
    for p, faces in cut_faces:
        layer = "".join(ch if ch.isalnum() or ch in " -_." else "_" for ch in p.label)[:60]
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
    ax.set_xlim(-75, 50); ax.set_ylim(-80, 50)             # PNG: head only, rod cut off
    for t in ax.texts:
        t.set_visible(False)
    fig.set_size_inches(125 / 25.4, 130 / 25.4)
    fig.savefig(png, dpi=300)
    plt.close(fig)
    dx.write(dxf)


def main():
    b = body()
    v, brass, L, m_tail = vane()
    r = rotor()
    P, rod = purchased(brass)
    printed = [b, v, r]
    allp = printed + P + [rod]

    print("printed parts (PETG):")
    for p in printed:
        print(f"  {p.label:28s} {p.volume:9.1f} mm3  {RHO_PRINT * p.volume:6.2f} g")
    mv, mb = RHO_PRINT * v.volume, RHO_BRASS * brass.volume
    cg = (mv * v.center().X + mb * brass.center().X) / (mv + mb)
    print(f"vane: tail moment without counterweight {m_tail:.1f} g*mm -> brass D8x{L} ({mb:.2f} g),"
          f" vane total {mv + mb:.2f} g, centre of mass x {cg:+.3f} mm")
    fin_area = 0.5 * (FIN[0][0] - FIN[1][0]) * (FIN[2][1] - FIN[1][1])
    fin_c = sum(p[0] for p in FIN) / 3
    print(f"  fin {fin_area:.0f} mm2, centroid {abs(fin_c):.1f} mm aft of the axis;"
          f" Izz vane {inertia_zz(v, RHO_PRINT) + inertia_zz(brass, RHO_BRASS):.0f} g*mm2")
    print(f"rotor: Izz {inertia_zz(r, RHO_PRINT):.0f} g*mm2")

    bad = interference(allp)
    print("interference:", "none" if not bad else "")
    for a, c, vol in bad:
        print(f"  {a}  x  {c}: {vol:.3f} mm3")
    print(f"clearance over a full turn: rotor-rod {clearance(r, [rod], 24):.2f} mm, rotor-body {clearance(r, [b], 24):.2f} mm,"
          f" vane-body {clearance(v, [b], 24):.2f} mm")

    asm = Compound(children=allp, label=f"Tern head {REV}")
    (ROOT / "3D_design/step").mkdir(exist_ok=True)
    (ROOT / "3D_design/stl").mkdir(exist_ok=True)
    export_step(asm, str(ROOT / f"3D_design/step/tern_head_assembly_{REV}.step"))
    for tag, p in (("P-01_body", b), ("P-02_vane", v), ("P-03_rotor", r)):
        export_stl(p, str(ROOT / f"3D_design/stl/tern_{tag}_{REV}.stl"), tolerance=0.01, angular_tolerance=0.1)
    export_stl(Compound(children=allp), str(ROOT / f"3D_design/stl/tern_head_assembly_{REV}.stl"),
               tolerance=0.02, angular_tolerance=0.15)
    img = ROOT / "docs/images"
    rod_short = part(cyl(rod_pt(RODBORE_S0), rod_pt(70), ROD_R) - cyl(rod_pt(RODBORE_S0 - 1), rod_pt(71), ROD_ID_R), "rod", BLACK)
    preview_png(printed + P + [rod_short], img / f"head_{REV}_iso.png")
    section_drawing(allp, img / f"head_{REV}_section.png", ROOT / f"3D_design/drawings/head_{REV}_section.pdf",
                    str(ROOT / f"3D_design/drawings/head_{REV}_section.dxf"),
                    f'TAKE FIVE wind sensor "Tern" - head {REV}\nsection Y=0, brass D8x{L}')
    print("exported STEP, STL, preview and section")


if __name__ == "__main__":
    main()
