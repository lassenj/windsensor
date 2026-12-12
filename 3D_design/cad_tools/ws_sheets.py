"""Build the TAKE FIVE wind sensor drawing set (rev B) as one LISP file for ZWCAD.

Model space: all geometry at true size.  Each sheet = one paper-space layout (A3 / A2) with
viewports, dimensions, balloons, tables and notes.

python ws_sheets.py  ->  out/windsensor_rev_B.lsp   (load it in ZWCAD)
"""
import math, os, json
from shapely.geometry import box, Polygon, LineString, Point
from shapely.ops import unary_union
from shapely import affinity
import ws_geom as G
from ws_geom import P, D, rect, along, along_pt, sym, VB
from ws_draft import Lisp, View, Sheet, balloon, leader_note, table, wavy, fmtv

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
DATE = "2026-12-12"
NSHEETS = 11
REV = "B"

# hatch styles (pattern, angle offset, spacing in paper mm)
H_BODY = ("ANSI31", 0, 2.0)
H_VANE = ("ANSI31", 90, 2.0)
H_CUP = ("ANSI31", 0, 1.2)
H_HOUSING = ("ANSI31", 0, 2.0)
H_LID = ("ANSI31", 90, 1.5)

AA_WIN = box(-24.0, -40.5, 16.0, 35.0)     # head section A-A in model space (true origin)


def MO(k, j):
    """model-space placement of view j of sheet k (sheet 1 section A-A sits at the true origin)"""
    return (j * 300.0, -k * 300.0)


def notes_at(L, x, y, lines, dy=4.6):
    for i, s in enumerate(lines):
        L.text("TEXT", (x, y - i * dy), 2.5 if i == 0 else 2.2, s)


def ps(d):
    """print size for FDM holes: +0.2 up to 6 mm, +0.15 above"""
    return d + (0.15 if d > 6 else 0.2)


def bview(L):
    return View(L, None, 0, 0, 1, vp=False, target="BLOCKS")


# =====================================================================
# Blocks: one per purchased part (true size, insertion at scale 1 in model space)
# =====================================================================
def make_blocks(L, S):
    with L.at("BLOCKS"):
        def blk(name, items):
            L.begin_block(name)
            v = bview(L)
            for poly, hatch in items:
                v.region(poly, lay="0", hatch=hatch, win=None)
            L.end_block()

        sh = lambda g, dx, dz: affinity.translate(g, -dx, -dz)
        hs = lambda sp, ang=0, pat="ANSI31": (pat, ang, sp, "SECTION_HATCH")
        blk("TUBE_316_4x2.5x32.5", [(sh(S["tube"], 0, P["tube_bot"]), hs(0.24, 0))])
        blk("PIVOT_PIN_2.5", [(sh(S["pin"], 0, D["pin_bot"]), None)])
        blk("JEWEL_SAPPHIRE_3x1.5", [(sh(S["jewel"], 0, D["jewel_z"][0]), hs(0.12, 90))])
        blk("SLEEVE_IGLIDUR_4x5.5x4", [(sym(P["sleeve_id"] / 2, P["sleeve_od"] / 2, 0, P["sleeve_len"]), hs(0.16, 90))])
        blk("WASHER_IGLIDUR_4.2x8x0.8", [(sym(P["washer_id"] / 2, P["washer_od"] / 2, 0, P["washer_t"]), hs(0.16, 90))])
        blk("MAGNET_RING_10x5x3_DIAM", [(sym(P["ring_id"] / 2, P["ring_od"] / 2, 0, P["ring_h"]), hs(0.25, 0, "ANSI37"))])
        blk("MAGNET_2x2_SPEED", [(rect(0, 2, -1, 1), hs(0.25, 0, "ANSI37"))])
        blk("BRASS_ROD_8x12", [(rect(0, 12, -4, 4), hs(0.5, 90, "ANSI37"))])
        blk("PCB_DISC_9.2x0.8", [(rect(-P["pcb_d"] / 2, P["pcb_d"] / 2, 0, P["pcb_t"]), ("SOLID", 0, 1, "0"))])
        blk("PCB_SLIVER_0.4x2x3.2", [(rect(-0.2, 0.2, -1.6, 1.6), ("SOLID", 0, 1, "0"))])
        L.begin_block("IC_TMAG5273_SOT23")
        v = bview(L)
        v.region(rect(-1.45, 1.45, 0.1, 1.45), lay="0", win=None)
        for x in (-0.95, 0.95):
            v.lines("0", [(x - 0.2, 0.0), (x - 0.2, 0.35), (x + 0.2, 0.35), (x + 0.2, 0.0)])
        L.end_block()
        L.begin_block("IC_DRV5032_X2SON")
        v = bview(L)
        v.region(rect(0, 0.4, -0.7, 0.7), lay="0", win=None)
        v.region(rect(0.3, 0.4, -0.15, 0.15), lay="0", hatch=("SOLID", 0, 1, "0"), win=None)
        L.end_block()
        # --- base parts (plan / section), base point = centre ---
        L.begin_block("CELL_LIFEPO4_14250")
        v = bview(L)
        v.region(rect(-12.5, 12.5, -7.25, 7.25), lay="0", win=None)
        v.lines("0", [(11.5, -7.25), (11.5, 7.25)])
        v.region(rect(12.5, 13.0, -2.5, 2.5), lay="0", win=None)
        L.end_block()
        L.begin_block("PCB_MAIN_36x18x1")
        v = bview(L)
        v.region(rect(-18, 18, -9, 9), lay="0", win=None)
        for q in ((-16, -7), (16, -7), (-16, 7), (16, 7)):
            v.circle("0", q, 1.1)
        L.end_block()
        L.begin_block("MOD_E73_NRF52840")
        v = bview(L)                                          # 13 (X) x 18 (Y), antenna end at -Y
        v.region(rect(-6.5, 6.5, -9, 9), lay="0", win=None)
        v.region(rect(-6.5, 6.5, -9, -5), lay="0", hatch=("ANSI31", 0, 0.5, "SECTION_HATCH"), win=None)
        L.end_block()
        for nm, (cx, cy, sx, sy, sz) in G.COMP.items():
            if nm == "E73":
                continue
            L.begin_block("IC_" + nm)
            v = bview(L)
            v.region(rect(-sx / 2, sx / 2, -sy / 2, sy / 2), lay="0", win=None)
            v.circle("0", (-sx / 2 + 0.45, sy / 2 - 0.45), 0.2)
            L.end_block()
        L.begin_block("SOLAR_FLEX_64x38x0.6_SEC")
        bview(L).region(rect(-32, 32, 0, 0.6), lay="0", hatch=("SOLID", 0, 1, "0"), win=None)
        L.end_block()
        L.begin_block("VENT_EPTFE_10")
        bview(L).region(rect(-5, 5, 0, 0.3), lay="0", hatch=("SOLID", 0, 1, "0"), win=None)
        L.end_block()


def insert_head_parts(v, tags=True):
    t = (lambda n: n) if tags else (lambda n: None)
    v.insert("OUTLINE", "TUBE_316_4x2.5x32.5", (0, P["tube_bot"]), tag=t("tube"))
    v.insert("BEARINGS", "PIVOT_PIN_2.5", (0, D["pin_bot"]), tag=t("pin"))
    v.insert("BEARINGS", "JEWEL_SAPPHIRE_3x1.5", (0, D["jewel_z"][0]), tag=t("jewel"))
    for nm, z in (("vsl1", D["vs1"]), ("vsl2", D["vs2"]), ("csl1", D["cs1"]), ("csl2", D["cs2"])):
        v.insert("BEARINGS", "SLEEVE_IGLIDUR_4x5.5x4", (0, z), tag=t(nm))
    v.insert("BEARINGS", "WASHER_IGLIDUR_4.2x8x0.8", (0, 0), tag=t("washer"))
    v.insert("MAGNETS", "MAGNET_RING_10x5x3_DIAM", (0, D["ring_z0"]), tag=t("ring"))
    v.insert("MAGNETS", "MAGNET_2x2_SPEED", (D["smag_x"][0], D["smag_z"]), tag=t("smag"))
    v.insert("ELECTRONICS", "PCB_DISC_9.2x0.8", (0, D["pcb_bot"]), tag=t("disc"))
    v.insert("ELECTRONICS", "IC_TMAG5273_SOT23", (0, D["pcb_top"]), tag=t("tmag"))
    v.insert("ELECTRONICS", "PCB_SLIVER_0.4x2x3.2", (-0.35, D["drv_zc"]), tag=t("sliver"))
    v.insert("ELECTRONICS", "IC_DRV5032_X2SON", (-0.15, D["drv_zc"]), tag=t("drv"))
    v.insert("OUTLINE", "BRASS_ROD_8x12", (D["brass_x"][0], D["cw_zc"]), tag=t("brass"))


def head_assembly_geometry(v, S, layer="OUTLINE", tags=True):
    t = (lambda n: n) if tags else (lambda n: None)
    hl = None if layer == "OUTLINE" else layer
    v.region(S["body"], layer, H_BODY + ((hl,) if hl else ()), tag=t("body"))
    v.region(S["vane"], layer, None, tag=t("vane_outline"))
    v.region(S["vane_hub"], None, H_VANE + ((hl,) if hl else ()), brk=False, tag=t("vane_hub"))
    v.region(S["cw"], None, H_VANE + ((hl,) if hl else ()), brk=False)
    v.region(S["cup"], layer, None, tag=t("cup_outline"))
    v.region(S["cup_hub"], None, H_CUP + ((hl,) if hl else ()), brk=False, tag=t("cup_hub"))
    v.region(S["rod"], layer, ("ANSI31", 90, 1.2), tag=t("rod"))
    v.region(S["cable"], "ELECTRONICS", None, tag=t("cable"))
    insert_head_parts(v, tags)


# =====================================================================
# Sheet 1: head assembly (A2)
# =====================================================================
def sheet1(L):
    S = G.head_sections()
    sh = Sheet(L, 1, "Head assembly", "TF-WS-001", "5:1 (A-A), 1:1", NSHEETS, size="A2")
    sh.frame(DATE)
    v = View(L, sh, 215, 217, 5, win=AA_WIN, mo=(0.0, 0.0))
    head_assembly_geometry(v, S)
    v.cl((0, -40.5), (0, 35), ext=4)
    v.cl((-24, D["boom_z"]), (16, D["boom_z"]))
    v.cl((5.5, P["arm_z"]), (16, P["arm_z"]))
    v.cl(G.J0, along_pt(G.J0, G.HEAD_ROD_ANG, 27.5), ext=0)
    v.title_p((430, 398), "SECTION A-A  (5:1)", "plane y = 0 (XZ), viewed from -Y; booms, arm and rod broken")
    for c, r, lab in (((0, 30.6), 2.6, "X"), ((0, -1.6), 6.8, "Y"), ((2.2, 22.5), 3.4, "Z")):
        v.mark_circle(c, r)
        q = v.m((c[0] - r * 0.75, c[1] + r * 0.75))
        L.text("TEXT", (q[0] - 2, q[1] + 2), 5, lab, 0, "R")
    x1, x2, x3, x4 = 19.0, 21.6, 24.2, 26.8
    v.dim((6, 0), (6, P["washer_t"]), (x1, 0), "V")
    v.dim((6, P["washer_t"]), (6, P["vane_hub_top"]), (x1, 0), "V")
    v.dim((6, P["vane_hub_top"]), (6, P["cup_hub_bot"]), (x1, 0), "V", tag="dim_hubgap")
    v.dim((6, P["cup_hub_bot"]), (6, P["cup_hub_top"]), (x1, 0), "V")
    v.dim((6, 0), (6, P["cavity_top"]), (x1, 0), "V")
    v.dim((4.6, P["cavity_top"]), (4.6, D["pcb_top"]), (x1, 0), "V")
    v.dim((2, 0), (2, P["tube_top"]), (x2, 0), "V")
    v.dim((2, P["tube_bot"]), (2, 0), (x2, 0), "V")
    v.dim((0, 0), (0, D["pin_tip"]), (x3, 0), "V")
    v.dim((6, 0), (6, G.J0[1]), (x3, 0), "V")
    v.dim((6, 0), (6, P["body_bot"]), (x4, 0), "V")
    v.dim((-6, P["cup_hub_top"]), (6, P["cup_hub_top"]), (0, 36.4), "H", "%%c<>")
    v.dim((-2, P["tube_bot"]), (2, P["tube_bot"]), (0, -12.0), "H", "%%c<>")
    bl = [(1, (-5.4, -16.0), (-32, -16)), (14, along_pt(G.J0, G.HEAD_ROD_ANG, 16, 0.6), (-32, -28)),
          (13, along_pt(G.J0, G.HEAD_ROD_ANG, 20, -3.5), (-32, -38)),
          (12, (-3.0, -6.1), (-32, -8)), (8, (-3.6, 0.4), (-32, -2.5)),
          (9, (-4.3, 2.8), (-32, 3)), (2, (-4.5, 10.0), (-32, 8.5)), (7, (-2.4, 13.0), (-32, 14)),
          (4, (-1.62, 18.0), (-32, 19.5)), (3, (-4.5, 21.5), (-32, 25)), (5, (-0.6, 28.0), (-32, 30.5)),
          (6, (-1.0, 31.6), (-32, 36)),
          (10, (4.6, 22.0), (30, 22)), (11, (0.05, 22.2), (30, 14))]
    for n, tgt, at in bl:
        balloon(L, v.m(tgt), v.m(at), n)
    # ---------- side view 1:1 ----------
    sv = View(L, sh, 490, 300, 1, mo=MO(1, 1))
    E = G.head_exterior()
    for k in ("body", "washer", "vane", "cup_hub"):
        sv.region(E[k], "OUTLINE", None, win=None, tag="sv_" + k)
    a0, a1 = D["sock_len"], 62.0
    for w in (-P["rod_od"] / 2, P["rod_od"] / 2):
        sv.lines("OUTLINE", [along_pt(G.J0, G.HEAD_ROD_ANG, a0, w), along_pt(G.J0, G.HEAD_ROD_ANG, a1, w)])
    with sv.geo():
        wavy(L, sv.g(along_pt(G.J0, G.HEAD_ROD_ANG, a1, -4)), sv.g(along_pt(G.J0, G.HEAD_ROD_ANG, a1, 4)))
    sv.cl(G.J0, along_pt(G.J0, G.HEAD_ROD_ANG, a1), ext=3)
    az, ar = P["arm_z"], P["arm_d"] / 2
    sv.lines("OUTLINE", [(6, az - ar), (P["cup_r"] - 8.2, az - ar)])
    sv.lines("OUTLINE", [(6, az + ar), (P["cup_r"] - 8.2, az + ar)])
    sv.lines("OUTLINE", [(-3.0, az - ar), (-17 + 9 * 0.5, az - ar)])
    sv.lines("OUTLINE", [(-3.0, az + ar), (-17 + 9 * 0.5, az + ar)])
    sv.circle("OUTLINE", (P["cup_r"], az), P["cup_d"] / 2, tag="sv_cup0")
    sv.circle("OUTLINE", (P["cup_r"], az), P["cup_d"] / 2 - P["cup_wall"])
    sv.circle("OUTLINE", (-17.0, az), P["cup_d"] / 2)
    sv.lines("OUTLINE", [(-17 + 4.5 * math.cos(math.radians(t)), az + 9 * math.sin(math.radians(t))) for t in range(90, 271, 6)])
    for sx in (-1, 1):
        sv.circle("THIN", (sx * P["cup_r"], az), P["cup_d"] / 2, lt="ISO05W100", tag="sweep" if sx > 0 else None)
    cz = D["cw_zc"]
    sv.lines("HIDDEN", [(D["brass_x"][0], cz - 4.1), (D["cw_x"][1], cz - 4.1)])
    sv.lines("HIDDEN", [(D["brass_x"][0], cz + 4.1), (D["cw_x"][1], cz + 4.1)])
    sv.lines("HIDDEN", [(D["brass_x"][0], cz - 4.1), (D["brass_x"][0], cz + 4.1)])
    sv.text((-P["cup_r"], az - 12.5), "cup sweep (phantom)", h=2.0, just="C")
    sv.cl((0, -40), (0, 38))
    sv.cl((-110, D["boom_z"]), (40, D["boom_z"]))
    sv.cl((-3, az), (44, az))
    sv.title((-35, 55), "VIEW FROM -Y  (1:1)", "vane and cups shown at 0 deg; rod fixed")
    sv.lines("THIN", [G.J0, (-40, G.J0[1])], paper=True)
    sv.dim_ang(G.J0, (-30, G.J0[1]), along_pt(G.J0, G.HEAD_ROD_ANG, 30), (-28, -34))
    sv.dim((6, 0), (6, G.J0[1]), (14, 0), "V")
    sv.dim((0, az), (P["cup_r"], az), (0, 39.5), "H")
    sv.dim((D["cw_x"][0], cz + D["cw_r"]), (P["cup_r"], az - 9), (47, 0), "V", "<> (min 6)", tag="dim_cw_sweep")
    f = D["fin"]
    sv.dim((f[0], f[3]), (f[1], f[3]), (0, f[3] + 4), "H")
    sv.dim((f[0], f[2]), (f[0], f[3]), (-114, 0), "V")
    sv.dim((f[0], f[2]), (0, f[2]), (0, -8), "H")
    sv.dim((0, f[2]), (D["cw_x"][1], f[2]), (0, -4), "H")
    balloon(L, sv.m(along_pt(G.J0, G.HEAD_ROD_ANG, 45, 4)), sv.m((-28, -60)), 13)
    balloon(L, sv.m(along_pt(G.J0, G.HEAD_ROD_ANG, 40, 0)), sv.m((-10, -55)), 14)
    balloon(L, sv.m((-88, 20)), sv.m((-88, 44)), 2)
    balloon(L, sv.m((P["cup_r"], az + 8.6)), sv.m((44, 44)), 3)
    balloon(L, sv.m((36, cz)), sv.m((54, -8)), 15)
    # ---------- BOM ----------
    cols = [("Item", 10), ("Qty", 9), ("Description", 78), ("Material / spec", 55), ("Ref", 28)]
    rows = [
        [1, 1, "Body with rod socket, P-01", "ASA (or PETG), FDM", "TF-WS-003"],
        [2, 1, "Vane hub, booms, fin, cw holder, P-02", "ASA, FDM", "TF-WS-004"],
        [3, 1, "Cup hub with 3 arms and cups, P-03", "ASA, FDM", "TF-WS-005"],
        [4, 1, "Spindle tube %%c4 x %%c2.5 x 32.5", "1.4401 (316), pressed", "purchased"],
        [5, 1, "Pivot pin %%c2.5 x 5.0, cone tip", "hardened steel / ZrO2", "purchased"],
        [6, 1, "Cup jewel %%c3 x 1.5, cone recess", "sapphire", "purchased"],
        [7, 4, "Plain bearing sleeve 4 x 5.5 x 4", "iglidur (igus)", "purchased"],
        [8, 1, "Thrust washer 4.2 / 8 x 0.8", "iglidur (igus)", "purchased"],
        [9, 1, "Ring magnet 10 x 5 x 3, diametric", "NdFeB, Ni coated", "purchased"],
        [10, 1, "Speed magnet %%c2 x 2, axially magn.", "NdFeB N52", "purchased"],
        [11, 1, "Hall strip PCB-02 + DRV5032", "FR4 0.4, X2SON", "TF-WS-010"],
        [12, 1, "Sensor PCB-01 %%c9.2 + TMAG5273", "FR4 0.8, SOT-23-6", "TF-WS-010"],
        [13, 1, "Mast rod 8 x 6", "carbon tube", "purchased"],
        [14, 1, "Cable 5-core %%c2.8", "3V3/GND/SDA/SCL/SPEED", "TF-WS-008"],
        [15, 1, "Counterweight %%c8 x 12, glued", "brass CuZn39Pb3", "purchased"],
    ]
    L.text("TEXT", (404, 171), 3.5, "PARTS LIST - HEAD", 0, "L")
    table(L, 404, 167, cols, rows, h=2.0, rowh=5.0, header_h=5.0)
    notes_at(L, 360, 228, [
        "NOTES",
        "1  Rev B: sleeves pressed in through continuous %%c5.5 H7 bores (vane hub from",
        "   the top to a shoulder at z 5.1, cup hub from below to a shoulder at z 28.5).",
        "2  Rev B: speed magnet and DRV5032 at z 22.5 (between the cup hub sleeves).",
        "3  Rev B: booms, fin and counterweight holder start at the hub face z 0.8",
        "   (print without support); brass counterweight balances the vane.",
        "4  Rev B: disc PCB located by a %%c8.4 stop ring in the body (z -5.65).",
        "5  Hubs are held down by gravity only - see open point on sheet 9."])


# =====================================================================
# Sheet 2: details 10:1 (viewports onto the A-A model at the origin)
# =====================================================================
def sheet2(L):
    S = G.head_sections()
    sh = Sheet(L, 2, "Head details", "TF-WS-002", "10:1", NSHEETS)
    sh.frame(DATE)
    # (a) pivot and jewel
    cX = (0.0, 30.5)
    v = View(L, sh, 255 - 10 * cX[0], 225 - 10 * cX[1], 10, mo=(0.0, 0.0), circ=(cX, 3.6))
    v.title((0, 30.5 + 4.9), "DETAIL X  (10:1)", "(a) pivot pin and cup jewel")
    v.dim((-1.25, 29.9), (1.25, 29.9), (0, 27.3), "H", "%%c<>")
    v.dim((-1.5, 31.9), (1.5, 31.9), (0, 33.6), "H", "%%c<>")
    v.dim((1.5, 30.4), (1.5, 31.9), (3.9, 30), "V")
    v.dim((1.25, P["tube_top"]), (1.25, 29.9), (3.9, 0), "V", tag="dim_pin_proj")
    v.dim((-1.25, 29.9), (-1.25, 30.4), (-3.9, 0), "V", "<> axial", tag="dim_pin_jewel")
    v.dim_ang((0, 31.0), (-1.25, 29.9), (1.25, 29.9), (0, 28.4), "97%%d")
    # (c) DRV5032 vs speed magnet
    cZ = (2.2, 22.5)
    vz = View(L, sh, 255 - 10 * cZ[0], 115 - 10 * cZ[1], 10, mo=(0.0, 0.0), circ=(cZ, 3.8))
    vz.title((2.2, 22.5 + 5.2), "DETAIL Z  (10:1)", "(c) DRV5032 aligned with speed magnet, z 22.5")
    vz.dim((0.25, 21.0), (D["smag_x"][0], 21.0), (0, 18.4), "H", "<> gap", tag="dim_drv_gap")
    vz.dim((P["tube_od"] / 2, 24.1), (D["smag_x"][0], 24.1), (0, 25.2), "H", "<>")
    vz.dim((D["smag_x"][0], 23.5), (D["smag_x"][1], 23.5), (0, 26.0), "H")
    vz.dim((6.0, 21.5), (6.0, 23.5), (6.6, 0), "V", "%%c<>")
    for xx in (-2.4, 6.4):                      # cutting plane C-C (view from +Z)
        q = vz.m((xx, D["smag_z"]))
        L.pline("OUTLINE", [(q[0] - 3, q[1]), (q[0] + 3, q[1])])
        L.pline("THIN", [(q[0], q[1] + 3.8), (q[0], q[1] + 8)])
        L.hatch("THIN", [[(q[0], q[1] + 0.8), (q[0] - 1, q[1] + 3.8), (q[0] + 1, q[1] + 3.8)]], "SOLID")
        L.text("TEXT", (q[0] + 1.5, q[1] + 5.0), 5, "C")
    # section C-C (z = 22.5), own model geometry
    w = box(-3.2, -3.6, 6.6, 3.6)
    v = View(L, sh, 355 - 17, 225, 10, win=w, mo=MO(2, 1))
    ring = lambda ro, ri: Point(0, 0).buffer(ro, 128).difference(Point(0, 0).buffer(ri, 128))
    hub = ring(6.0, P["sleeve_od"] / 2).difference(box(D["smag_hole_x"][0], -1, D["smag_hole_x"][1], 1))
    v.region(hub, "OUTLINE", ("ANSI31", 0, 2.5))
    v.region(ring(2.0, 1.25), "OUTLINE", ("ANSI31", 90, 1.2))
    v.region(box(-0.55, -1.0, -0.15, 1.0), "ELECTRONICS", ("SOLID", 0, 1, "ELECTRONICS"))
    v.region(box(-0.15, -0.55, 0.25, 0.55), "ELECTRONICS")
    v.region(box(D["smag_x"][0], -1, D["smag_x"][1], 1), "MAGNETS", ("ANSI37", 0, 1.2))
    v.region(box(D["smag_x"][1], -1, 6.0, 1), "THIN", ("ANSI37", 90, 0.8))
    v.cl((-3.2, 0), (6.6, 0), ext=2)
    v.cl((0, -3.6), (0, 3.6), ext=2)
    v.title((1.7, 5.3), "SECTION C-C  (10:1)", "plane z 22.5, from +Z, +X forward")
    leader_note(L, v.m((0.05, 0.4)), v.m((-1.6, 3.2)), ["DRV5032 faces +X"], right=False)
    leader_note(L, v.m((5.8, -0.6)), v.m((4.6, -3.0)), ["epoxy cap"])
    # (b) ring magnet -> TMAG5273 stack
    cY = (0.0, -1.0)
    v = View(L, sh, 110, 195 - 10 * cY[1], 10, mo=(0.0, 0.0), circ=(cY, 6.8))
    hz = D["ring_z0"] - 6.2
    v.lines("THIN", [(-2.2, hz), (2.2, hz)], lt="ISO05W100", paper=True)
    leader_note(L, v.m((-1.0, hz)), v.m((-8.5, -9.5)), ["Hall element plane z -4.9 (mid-package, assumed)"])
    v.title((0, 7.4), "DETAIL Y  (10:1)", "(b) ring magnet to TMAG5273 air gap")
    v.dim((0.6, hz), (0.6, D["ring_z0"]), (7.6, 0), "V", "<> air gap", tag="dim_airgap")
    v.dim((5, P["washer_t"]), (5, D["ring_z0"]), (7.6, 0), "V")
    v.dim((4.2, D["pcb_top"] + D["tmag_h"]), (4.2, P["cavity_top"]), (9.2, 0), "V", "<>", tag="dim_tmag_cap")
    v.dim((4.2, P["cavity_top"]), (4.2, D["pcb_top"]), (7.6, 0), "V")
    v.dim((-4.6, D["pcb_bot"]), (4.6, D["pcb_bot"]), (0, -8.6), "H", "%%c<>")
    v.dim((-4.2, -5.0), (4.2, -5.0), (0, -9.9), "H", "%%c<> stop")
    v.dim((-5, 4.3), (5, 4.3), (0, 5.7), "H", "%%c<>")
    v.dim((-1.45, D["pcb_top"]), (-1.45, D["pcb_top"] + D["tmag_h"]), (-7.6, 0), "V")
    v.dim((-6, 0), (-6, P["cavity_top"]), (-7.6, 0), "V")
    notes_at(L, 312, 176, [
        "NOTES",
        "1  Air gap 6.2 = ring magnet underside (z 1.3) to",
        "   Hall element (z -4.9, mid-package assumed: check",
        "   TMAG5273 datasheet sensor location).",
        "2  TMAG5273 top to cap 0.2: static; disc PCB located",
        "   by the %%c8.4 stop ring (rev B), contact harmless.",
        "3  Pin cone 97 deg < jewel recess 113 deg: contact at",
        "   apex only. Pin shoulder to jewel 0.5 axial.",
        "4  Speed magnet r 3.55..5.55 in a blind radial hole",
        "   from outside, 0.8 web to the %%c5.5 bore, epoxy cap.",
        "   DRV5032 face to magnet 3.3: approx. 18 mT (N52,",
        "   on axis) - check against BOP max of the variant.",
        "5  Details X, Y, Z are marked on A-A, sheet 1."])


# =====================================================================
# Sheet 3: P-01 body (5:1)
# =====================================================================
def sheet3(L):
    S = G.head_sections()
    sh = Sheet(L, 3, "P-01 Body", "TF-WS-003", "5:1", NSHEETS)
    sh.frame(DATE, extra="ASA / PETG")
    v = View(L, sh, 150, 240, 5, mo=MO(3, 0))
    v.region(S["body"], "OUTLINE", H_BODY, win=None, tag="p01")
    v.cl((0, -36), (0, 1.5), ext=4)
    v.cl(G.J0, along_pt(G.J0, G.HEAD_ROD_ANG, 24), ext=4)
    v.title((-14, 7.0), "SECTION A-A  (5:1)")
    R = 6.0
    v.dim((R, 0), (R, P["body_bot"]), (10.5, 0), "V")
    v.dim((R, 0), (R, P["cavity_top"]), (8.0, 0), "V")
    v.dim((4.2, P["cavity_top"]), (4.2, D["pcb_top"]), (8.0, 0), "V")
    v.dim((4.8, D["cav_bot"]), (4.8, P["body_bot"]), (8.0, 0), "V")
    v.dim((-2, 0), (-2, P["tube_bot"]), (-8.5, 0), "V", "<> tube seat")
    v.dim((R, 0), (R, G.J0[1]), (13.0, 0), "V")
    v.dim((-R, P["body_bot"] + 4), (R, P["body_bot"] + 4), (0, -37.8), "H", "%%c<>")
    v.dim((-4.8, -14), (4.8, -14), (0, -14), "H", "%%c<>\\P(print %%c9.80)")
    v.dim((-4.2, -5.0), (4.2, -5.0), (0, -9.0), "H", "%%c<> PCB stop\\P(print %%c8.55)")
    v.dim((-2, -1.0), (2, -1.0), (0, 4.6), "H", "%%c<> press fit\\P(print %%c3.95, check)")
    v.dim((2.9, -2.0), (4.1, -2.0), (0, 1.6), "H", "%%c<> (print %%c1.40)")
    v.dim((0, -2.6), (3.5, -2.6), (0, -6.6), "H")
    v.dim((0, -2.6), (0.3, -2.6), (0, -2.6), "H")
    a = G.HEAD_ROD_ANG
    v.dim(along_pt(G.J0, a, 22, -5.5), along_pt(G.J0, a, 22, 5.5), along_pt(G.J0, a, 25.5, 0), "A", "%%c<>")
    v.dim(along_pt(G.J0, a, 14, -4.05), along_pt(G.J0, a, 14, 4.05), along_pt(G.J0, a, 14, 0), "A", "%%c<>\\P(print %%c8.25)")
    v.dim(along_pt(G.J0, a, 2, -3), along_pt(G.J0, a, 2, 3), along_pt(G.J0, a, 2, 0), "A", "%%c<>\\P(print %%c6.20)")
    v.dim(along_pt(G.J0, a, 0, 5.5), along_pt(G.J0, a, 22, 5.5), along_pt(G.J0, a, 11, 9.0), "A")
    v.dim(along_pt(G.J0, a, 0, -5.5), along_pt(G.J0, a, 4, -5.5), along_pt(G.J0, a, 2, -8.0), "A", "<> (bore start)")
    v.lines("THIN", [G.J0, (-14, G.J0[1])], paper=True)
    v.dim_ang(G.J0, (-12, G.J0[1]), along_pt(G.J0, a, 12), (-11.5, -29.5))
    t = View(L, sh, 352, 232, 5, mo=MO(3, 1))
    t.circle("OUTLINE", (0, 0), 6.0)
    t.circle("OUTLINE", (0, 0), 2.0)
    t.circle("HIDDEN", (D["wirech_x"], 0), 0.6)
    t.lines("HIDDEN", [(0.3, -0.6), (3.9, -0.6), (3.9, 0.6), (0.3, 0.6)], closed=True)
    xs = -math.sqrt(36 - 5.5 ** 2); xe = -22 * math.cos(math.radians(30))
    t.lines("OUTLINE", [(xs, -5.5), (xe, -5.5)]); t.lines("OUTLINE", [(xs, 5.5), (xe, 5.5)])
    t.lines("OUTLINE", [(xe - 2.75 * math.cos(math.radians(q)), 5.5 * math.sin(math.radians(q))) for q in range(-90, 91, 6)])
    t.lines("HIDDEN", [(xe + 2.75 * math.cos(math.radians(q)), 5.5 * math.sin(math.radians(q))) for q in range(-90, 91, 6)])
    t.cl((-8, 0), (8, 0), ext=3); t.cl((0, -8), (0, 8), ext=3)
    t.title((-6, 9.5), "VIEW FROM +Z  (5:1)")
    t.text((-6, -9.8), "+X forward (right), socket aft", h=2.5, just="C")
    t.dim_circ((0, 0), 6.0, 45, (8.5, 8.5))
    notes_at(L, 232, 180, [
        "NOTES",
        "1  Material ASA (UV) or PETG, 100 % infill in the cap (z -4 to 0).",
        "2  Print cap face down (z 0 on the bed); support under the socket only.",
        "3  Hole sizes: nominal = function; 'print' = CAD size for FDM",
        "   (+0.2 up to %%c6, +0.15 above). Check with pin gauges.",
        "4  Tube seat %%c4: press fit - print %%c3.95, Loctite 638 if loose.",
        "5  Rev B: wire channel %%c1.2 at x 3.5 (web to tube seat 0.9).",
        "6  Rod bore %%c8.10 x 18 from s = 4 (0.05 radial glue gap), epoxy.",
        "7  Rev B: stop ring %%c8.4 at z -5.65; press disc PCB against it,",
        "   fix with a drop of epoxy, then pot from below.",
        "8  Unspecified edges: break 0.2. Tolerances ISO 2768-m."])


# =====================================================================
# Sheet 4: P-02 vane hub, booms, fin, counterweight holder
# =====================================================================
def balance():
    out = {}
    br = 8.5e-3
    for name, rho in (("ASA", 1.07e-3), ("PETG", 1.27e-3)):
        boom_v = math.pi * 1.5 ** 2 * (108 - 5.8)
        fin_v = 42 * 30 * 1.2
        tail = boom_v * rho * (-(108 + 5.8) / 2) + fin_v * rho * (-88)
        cwb_v = math.pi * 1.5 ** 2 * (26 - 5.8)
        hold_v = math.pi * (25 - 4.1 ** 2) * 12 + math.pi * 25 * 1
        brass_m = br * math.pi * 16 * 12
        fwd = cwb_v * rho * 15.9 + hold_v * rho * 32.5 + brass_m * 33
        out[name] = dict(tail=tail, fwd=fwd, brass=brass_m, res=fwd + tail)
    return out


def sheet4(L):
    S = G.head_sections()
    sh = Sheet(L, 4, "P-02 Vane hub, boom and fin", "TF-WS-004", "5:1, 1:1", NSHEETS)
    sh.frame(DATE, extra="ASA / PETG")
    w = box(-11, 0.2, 11, 15.6)
    v = View(L, sh, 92, 160, 5, win=w, mo=MO(4, 0))
    v.region(S["vane"], "OUTLINE", None, tag="p02")
    v.region(S["vane_hub"], None, H_VANE, brk=False)
    v.cl((0, 0.2), (0, 15.6), ext=5)
    v.cl((-11, D["boom_z"]), (11, D["boom_z"]))
    v.title((0, 23.4), "SECTION A-A  (5:1)", "hub, booms broken")
    z0 = P["washer_t"]
    v.dim((-6, z0), (6, z0), (0, -1.5), "H", "%%c<>")
    v.dim((-5, D["ring_z1"]), (5, D["ring_z1"]), (0, 18.6), "H", "%%c<>\\P(print %%c10.15)")
    v.dim((-2.3, 4.7), (2.3, 4.7), (0, 4.7), "H", "%%c<>\\P(print %%c4.80)")
    v.dim((-2.75, 15), (2.75, 15), (0, 16.0), "H", "%%c<> H7\\P(print %%c5.65)")
    v.dim((6, z0), (6, P["vane_hub_top"]), (12.5, 0), "V")
    v.dim((5, z0), (5, D["ring_z0"]), (17.0, 0), "V")
    v.dim((5, D["ring_z0"]), (5, D["ring_z1"]), (14.6, 0), "V")
    v.dim((5, D["ring_z1"]), (5, D["vs1"]), (14.6, 0), "V")
    v.dim((-2.75, D["vs1"]), (-2.75, P["vane_hub_top"]), (-8.4, 0), "V")
    v.dim((-6, z0), (-6, D["boom_z"]), (-12.4, 0), "V", "<> boom axis")
    # side view 1:1
    s1 = View(L, sh, 155, 100, 1, mo=MO(4, 1))
    s1.region(G.head_exterior()["vane"], "OUTLINE", None, win=None)
    s1.lines("HIDDEN", [(-2.75, D["vs1"]), (-2.75, 15)]); s1.lines("HIDDEN", [(2.75, D["vs1"]), (2.75, 15)])
    cz = D["cw_zc"]
    s1.lines("HIDDEN", [(D["cw_x"][1], cz - 4.1), (D["brass_x"][0], cz - 4.1), (D["brass_x"][0], cz + 4.1), (D["cw_x"][1], cz + 4.1)])
    s1.cl((0, -2), (0, 18)); s1.cl((-112, D["boom_z"]), (42, D["boom_z"]))
    s1.cl((D["cw_x"][0] - 1, cz), (D["cw_x"][1] + 2, cz))
    s1.title((-35, 46), "VIEW FROM -Y  (1:1)")
    f = D["fin"]
    s1.dim((f[0], f[3]), (f[1], f[3]), (0, f[3] + 3), "H")
    s1.dim((f[0], f[2]), (0, f[2]), (0, -6), "H")
    s1.dim((f[0], f[2]), (f[0], f[3]), (-114, 0), "V")
    s1.dim((-100, z0), (-100, z0 + 3), (-104, 0), "V", "%%c<>")
    s1.dim((D["cw_x"][0], cz + 5), (D["cw_x"][1], cz + 5), (0, 14), "H")
    s1.dim((0, cz + 5), (D["cw_x"][1], cz + 5), (0, 18), "H")
    s1.dim((D["cw_x"][1], cz - 5), (D["cw_x"][1], cz + 5), (44, 0), "V", "%%c<>")
    s1.dim((-88, f[3]), (0, f[3]), (0, f[3] + 7.5), "H", "<> (fin centre)")
    # top view 1:1
    t1 = View(L, sh, 155, 60, 1, mo=MO(4, 2))
    t1.circle("OUTLINE", (0, 0), 6.0); t1.circle("HIDDEN", (0, 0), 2.75)
    t1.lines("OUTLINE", [(-108, -1.5), (-5.8, -1.5)]); t1.lines("OUTLINE", [(-108, 1.5), (-5.8, 1.5)])
    t1.lines("OUTLINE", [(-108, -1.5), (-108, 1.5)])
    t1.lines("OUTLINE", [(-109, -0.6), (-67, -0.6), (-67, 0.6), (-109, 0.6)], closed=True)
    t1.lines("OUTLINE", [(5.8, -1.5), (26, -1.5)]); t1.lines("OUTLINE", [(5.8, 1.5), (26, 1.5)])
    t1.lines("OUTLINE", [(26, -5), (39, -5), (39, 5), (26, 5)], closed=True)
    t1.lines("HIDDEN", [(39, -4.1), (27, -4.1), (27, 4.1), (39, 4.1)])
    t1.cl((-112, 0), (42, 0)); t1.cl((0, -8), (0, 8))
    t1.title((-35, 12), "VIEW FROM +Z  (1:1)")
    t1.dim((-90, -0.6), (-90, 0.6), (-96, 0), "V", "<> fin")
    t1.dim((39, -4.1), (39, 4.1), (44, 0), "V", "%%c8.2 (print %%c8.35)")
    b = balance()["ASA"]
    notes_at(L, 232, 272, [
        "NOTES",
        "1  One printed part: hub, %%c3 tail boom, fin 42 x 30 x 1.2, %%c3 boom and",
        "   counterweight holder %%c10 x 13 with blind bore %%c8.2 from the outer end.",
        "2  Print hub axis vertical; hub face, booms, fin and holder start at z 0.8",
        "   (on the bed) - no support (rev B). Bore %%c8.2 horizontal: teardrop ok.",
        "3  Magnet pocket %%c10 x 3, floor 0.5, roof 0.8: PAUSE print at z 4.3",
        "   (3.5 above hub face), insert ring magnet, magnetisation along +X at",
        "   assembly 0 deg, then resume.",
        "4  Rev B: %%c5.5 H7 bore continuous from the top to the shoulder z 5.1.",
        "   Press the lower sleeve (z 5.1-9.1) to the shoulder with a stepped",
        "   mandrel, then the upper sleeve flush (z 11-15). Sleeve ID closes",
        "   after pressing (igus): check running fit with a %%c4.00 pin.",
        f"5  Balance about Z (ASA): tail {-b['tail']:.0f} g.mm, forward {b['fwd']:.0f} g.mm with",
        f"   brass %%c8 x 12 ({b['brass']:.1f} g) glued in the holder: residual {b['res']:+.0f} g.mm.",
        "6  Clearance bore %%c4.6 to tube %%c4: 0.30 radial."])


# =====================================================================
# Sheet 5: P-03 cup hub
# =====================================================================
def sheet5(L):
    S = G.head_sections()
    sh = Sheet(L, 5, "P-03 Cup hub, arms and cups", "TF-WS-005", "5:1, 2:1, 1:1", NSHEETS)
    sh.frame(DATE, extra="ASA / PETG")
    w = box(-9.5, 15.4, 12.5, 34.0)
    v = View(L, sh, 105, 78, 5, win=w, mo=MO(5, 0))
    v.region(S["cup"], "OUTLINE", None, tag="p03")
    v.region(S["cup_hub"], None, H_CUP, brk=False)
    v.cl((0, 15.4), (0, 34), ext=5); v.cl((5, 26), (12.5, 26)); v.cl((3, 22.5), (6.5, 22.5))
    v.title((1.5, 39.6), "SECTION A-A  (5:1)", "arm at 0 deg broken")
    cb, ct = P["cup_hub_bot"], P["cup_hub_top"]
    v.dim((-6, ct), (6, ct), (0, 36.8), "H", "%%c<>")
    v.dim((-2.3, 29.5), (2.3, 29.5), (0, 29.5), "H", "%%c<>\\P(print %%c4.80)")
    v.dim((-1.5, 31.9), (1.5, 31.9), (0, 34.6), "H", "%%c<> H7\\P(print %%c3.10, press)")
    v.dim((-2.75, cb), (2.75, cb), (0, 14.0), "H", "%%c<> H7\\P(print %%c5.65)")
    v.dim((-2.75, D["cs1"]), (-2.75, D["cs1"] + 4), (-8.0, 0), "V")
    v.dim((-2.75, D["cs2"]), (-2.75, D["cbore_top"]), (-8.0, 0), "V")
    v.dim((-1.5, 30.4), (-1.5, 31.9), (-8.0, 0), "V")
    v.dim((-2.75, cb), (-2.75, D["cbore_top"]), (-10.6, 0), "V")
    v.dim((-6, cb), (-1.5, 30.4), (-13.2, 0), "V")
    v.dim((-6, cb), (-6, ct), (-15.8, 0), "V")
    v.dim((6, cb), (6, 26), (16.4, 0), "V")
    v.dim((6, cb), (6, D["smag_z"]), (14.0, 0), "V")
    v.dim((D["smag_x"][0], 21.5), (6.0, 21.5), (0, 19.0), "H", "<> (%%c2, print %%c2.20)")
    v.dim((5, 27.25), (5, 24.75), (8.0, 0), "V", "%%c<>")
    pv = View(L, sh, 320, 200, 1, mo=MO(5, 1))
    pv.circle("OUTLINE", (0, 0), 6.0); pv.circle("HIDDEN", (0, 0), 2.75)
    pv.lines("HIDDEN", [(6.0, -1.0), (D["smag_x"][0], -1.0), (D["smag_x"][0], 1.0), (6.0, 1.0)])
    for k in range(3):
        a = math.radians(120 * k)
        cx, cy, o = G.cup_projection(k)
        u = (math.cos(a), math.sin(a)); n = (-u[1], u[0])
        for sgn in (-1, 1):
            p0 = (u[0] * 5.9 + n[0] * 1.25 * sgn, u[1] * 5.9 + n[1] * 1.25 * sgn)
            p1 = (u[0] * (34 - 8.95) + n[0] * 1.25 * sgn, u[1] * (34 - 8.95) + n[1] * 1.25 * sgn)
            pv.lines("OUTLINE", [p0, p1])
        ang_o = math.degrees(math.atan2(o[1], o[0]))
        pv.arc("OUTLINE", (cx, cy), 9.0, ang_o + 90, ang_o + 270)
        pv.arc("HIDDEN", (cx, cy), 8.2, ang_o + 90, ang_o + 270)
        r0 = (cx - o[1] * 9, cy + o[0] * 9); r1 = (cx + o[1] * 9, cy - o[0] * 9)
        pv.lines("OUTLINE", [r0, r1])
        pv.cl((0, 0), (cx * 1.32, cy * 1.32))
    pv.circle("THIN", (0, 0), 34.0, lt="ISO04W100")
    pv.title((0, 50), "VIEW FROM +Z  (1:1)", "rotation CCW from above (cups open clockwise side)")
    pv.dim((0, 0), (34 * math.cos(math.radians(120)), 34 * math.sin(math.radians(120))), (-30, 30), "A", "R<>")
    pv.dim((25, -9), (43, -9), (0, -14), "H")
    pv.dim_ang((0, 0), (30, 0), (30 * math.cos(math.radians(120)), 30 * math.sin(math.radians(120))), (12, 14))
    cv = View(L, sh, 105, 62 - 6, 2, mo=MO(5, 2))
    shell = Point(0, 0).buffer(9, 128).difference(Point(0, 0).buffer(8.2, 128)).intersection(box(-10, -10, 0, 10))
    cv.region(shell, "OUTLINE", ("ANSI31", 0, 1.2), win=None)
    cv.lines("OUTLINE", [(-8.2, -1.25), (0, -1.25)]); cv.lines("OUTLINE", [(-8.2, 1.25), (0, 1.25)])
    cv.cl((-11, 0), (2, 0)); cv.cl((0, -10), (0, 10))
    cv.title((-4, 13.5), "CUP SECTION D-D  (2:1)", "opening tangential")
    cv.dim((0, 9), (0, -9), (4, 0), "V", "S%%c<>")
    cv.dim((-9, -10.5), (-8.2, -10.5), (-12, -10.5), "H")
    notes_at(L, 232, 145, [
        "NOTES",
        "1  One printed part: hub %%c12, 3 arms %%c2.5 r 5..34 at 0/120/240 deg,",
        "   hemispherical cups S%%c18 wall 0.8, opening tangential (-Y at 0 deg).",
        "2  Rev B: %%c5.5 H7 bore from below to the shoulder z 28.5. Press the",
        "   upper sleeve to the shoulder, the lower one flush (z 16-20). Jewel",
        "   %%c3 H7 pressed in from below through the bore, cone recess down.",
        "3  Rev B: speed magnet %%c2 x 2 at z 22.5 on +X in a blind radial hole",
        "   from outside (r 3.55..6); push to the bottom, epoxy cap flush.",
        "4  Print hub axis vertical; the cups need support.",
        "5  Sleeve ID closes after pressing (igus): check on a %%c4.00 pin."])


# =====================================================================
# Sheet 6: P-04 base housing, P-05 lid (1:1)
# =====================================================================
def rrect(v, lay, x0, y0, x1, y1, r):
    v.lines(lay, [(x0 + r, y0), (x1 - r, y0)]); v.lines(lay, [(x1, y0 + r), (x1, y1 - r)])
    v.lines(lay, [(x1 - r, y1), (x0 + r, y1)]); v.lines(lay, [(x0, y1 - r), (x0, y0 + r)])
    v.arc(lay, (x1 - r, y0 + r), r, 270, 360); v.arc(lay, (x1 - r, y1 - r), r, 0, 90)
    v.arc(lay, (x0 + r, y1 - r), r, 90, 180); v.arc(lay, (x0 + r, y0 + r), r, 180, 270)


def base_plan(v):
    BL, BW, w = G.BL, G.BW, G.BWALL
    rrect(v, "OUTLINE", -BL / 2, -BW / 2, BL / 2, BW / 2, G.BR)
    v.lines("OUTLINE", [(-BL / 2 + w, -BW / 2 + w), (BL / 2 - w, -BW / 2 + w), (BL / 2 - w, BW / 2 - w),
                        (-BL / 2 + w, BW / 2 - w)], closed=True)
    x0 = BL / 2; xe = G.B_SP[0] + 26 * math.cos(math.radians(30))
    v.lines("OUTLINE", [(x0, -5.5), (xe, -5.5)]); v.lines("OUTLINE", [(x0, 5.5), (xe, 5.5)])
    v.lines("OUTLINE", [(xe + 2.75 * math.cos(math.radians(t)), 5.5 * math.sin(math.radians(t))) for t in range(-90, 91, 6)])
    v.lines("OUTLINE", [(xe - 2.75 * math.cos(math.radians(t)), 5.5 * math.sin(math.radians(t))) for t in range(-90, 91, 6)])
    v.lines("HIDDEN", [(G.B_SP[0], -3), (x0 + 6, -3)]); v.lines("HIDDEN", [(G.B_SP[0], 3), (x0 + 6, 3)])
    vx = G.VENT["x"]
    v.lines("HIDDEN", [(vx - 3, -BW / 2), (vx - 3, -BW / 2 + w)]); v.lines("HIDDEN", [(vx + 3, -BW / 2), (vx + 3, -BW / 2 + w)])
    for q in G.STANDOFFS:
        v.circle("OUTLINE", q, 1.8)
        v.circle("OUTLINE", q, 0.8)
    v.lines("OUTLINE", [(-31, 0), (-4, 0), (-4, 16), (-31, 16)], closed=True)
    v.lines("HIDDEN", [(-31, 8 - 6.56), (-4, 8 - 6.56)]); v.lines("HIDDEN", [(-31, 8 + 6.56), (-4, 8 + 6.56)])


def sheet6(L):
    SB = G.base_section_y0()
    sh = Sheet(L, 6, "P-04 Base housing, P-05 lid", "TF-WS-006", "1:1, 2:1", NSHEETS)
    sh.frame(DATE, extra="ASA / PETG")
    fv = View(L, sh, 75, 212, 1, mo=MO(6, 0))
    BL, BH = G.BL, G.BH
    fv.region(unary_union([rect(-BL / 2, BL / 2, 0, BH), along(G.B_SP, 30, 0, 26, 5.5)]), "OUTLINE", None, win=None)
    fv.circle("OUTLINE", (G.VENT["x"], G.VENT["z"]), G.VENT["r"])
    fv.cl((G.VENT["x"] - 5, G.VENT["z"]), (G.VENT["x"] + 5, G.VENT["z"]))
    fv.cl((G.VENT["x"], G.VENT["z"] - 5), (G.VENT["x"], G.VENT["z"] + 5))
    fv.cl(G.B_SP, along_pt(G.B_SP, 30, 30), ext=2)
    fv.title((0, 50), "P-04 VIEW FROM -Y")
    fv.dim((-35, 0), (35, 0), (0, -6), "H")
    fv.dim((-35, 0), (-35, 26), (-40, 0), "V")
    fv.dim((-35, 8), (-5, 8), (0, -11.5), "H", "<> (vent)")
    fv.dim((-5, 0), (-5, 8), (-14, 0), "V")
    fv.dim_circ((G.VENT["x"], G.VENT["z"]), 3.0, 45, (5, 19), text="%%c<> (print %%c6.20)")
    bv = View(L, sh, 210, 212, 1, mo=MO(6, 1))
    bv.region(SB["housing"], "OUTLINE", H_HOUSING, win=None, tag="p04_bb")
    bv.cl(G.B_SP, along_pt(G.B_SP, 30, 30), ext=2)
    bv.title((0, 50), "P-04 SECTION B-B")
    bv.dim((32, 0), (32, 11), (40, -3), "V")
    bv.dim((-35, 11), (32, 11), (0, 33), "H", "<> (socket start)")
    bv.lines("THIN", [G.B_SP, (55, 11)], paper=True)
    bv.dim_ang(G.B_SP, (50, 11), along_pt(G.B_SP, 30, 18), (52, 17))
    a0 = along_pt(G.B_SP, 30, 4)
    bv.dim(along_pt(a0, 30, 12, -4.05), along_pt(a0, 30, 12, 4.05), along_pt(a0, 30, 12, 0), "A", "%%c<>\\P(print %%c8.25)")
    bv.dim(along_pt(G.B_SP, 30, 22, -5.5), along_pt(G.B_SP, 30, 22, 5.5), along_pt(G.B_SP, 30, 26, 0), "A", "%%c<>")
    bv.dim((-33, 2), (-33, 0), (-40, 0), "V")
    bv.dim((-35, 20), (-33, 20), (-30, 20), "H")
    pv = View(L, sh, 75, 140, 1, mo=MO(6, 2))
    base_plan(pv)
    pv.cl((-38, 0), (60, 0))
    pv.title((10, 37), "P-04 VIEW FROM +Z", "lid removed")
    pv.dim((-35, 22), (35, 22), (0, 26), "H")
    pv.dim((35, -22), (35, 22), (62, 0), "V")
    pv.dim_circ((31, -18), 4.0, -45, (44, -30), dia=False)
    pv.dim((-6, -17), (26, -17), (0, -27), "H")
    pv.dim((26, -17), (26, -3), (30, 0), "V")
    pv.dim((-35, -17), (-6, -17), (0, -31.5), "H")
    pv.dim((-31, 16), (-4, 16), (0, 20), "H", "<> cradle")
    leader_note(L, pv.m((-6, -18.8)), pv.m((-24, -38)), ["4x standoff %%c3.6 x 4, pilot %%c1.6 x 3.5"])
    lv = View(L, sh, 210, 140, 1, mo=MO(6, 3))
    rrect(lv, "OUTLINE", -35, -22, 35, 22, 4)
    lv.lines("THIN", [(-32, -19), (32, -19), (32, 19), (-32, 19)], closed=True, lt="ISO05W100")
    lv.title((0, 37), "P-05 LID  (1:1)", "solar cells 64 x 38 x 0.6 on top (phantom)")
    lv.dim((-35, -22), (35, -22), (0, -27), "H")
    lv.dim((-32, 19), (32, 19), (0, 24.5), "H", "<> cells")
    ls = View(L, sh, 210, 92, 2, win=box(-12, -1, 0, 3), mo=MO(6, 4))
    ls.region(rect(-12, 0, 0, 1.6), "OUTLINE", H_LID)
    ls.region(rect(-12, -3, 1.6, 2.2), "ELECTRONICS", ("SOLID", 0, 1, "ELECTRONICS"))
    ls.title((-6, 6.5), "LID EDGE  (2:1)")
    ls.dim((0, 0), (0, 1.6), (3, 0), "V")
    notes_at(L, 282, 272, [
        "NOTES",
        "1  Housing 70 x 44 x 26, wall 2, R4 vertical edges; floor 2.",
        "   Cradle 27 x 16 x 3 (groove R7.35, axis z 9.6) and 4 standoffs",
        "   %%c3.6 x 4 printed with the housing.",
        "2  Rev B: standoffs with pilot %%c1.6 x 3.5 for M2 x 4 PT screws.",
        "3  Rod socket %%c11 from (32, 0, 11), 30 deg up/forward; rod bore",
        "   %%c8.10 from s = 4 (0.05 glue gap), cable passage %%c6 from s = -8.",
        "4  Vent %%c6 in -Y wall at x -5, z 8: ePTFE adhesive vent inside.",
        "5  Lid 1.6 on top (z 26..27.6); sealing see open points.",
        "6  FDM hole print sizes in brackets."])


# =====================================================================
# Sheet 7: base assembly 2:1
# =====================================================================
BB_WIN = box(-45.5, -3.4, 55.5, 38)


def sheet7(L):
    SB = G.base_section_y0()
    sh = Sheet(L, 7, "Base assembly", "TF-WS-007", "2:1", NSHEETS)
    sh.frame(DATE)
    bv = View(L, sh, 113, 192, 2, win=BB_WIN, mo=MO(7, 0))
    bv.region(SB["housing"], "OUTLINE", H_HOUSING, tag="bb_housing")
    bv.region(SB["lid"], "OUTLINE", H_LID)
    bv.insert("ELECTRONICS", "SOLAR_FLEX_64x38x0.6_SEC", (0, G.BH + G.LID_T))
    bv.region(SB["rod"], "OUTLINE", ("ANSI31", 0, 1.0))
    bv.region(SB["plate"], "OUTLINE", ("ANSI31", 90, 2.5))
    bv.region(G.base_cradle_xz(), "OUTLINE", None)
    ccx = (G.CELL["x0"] + G.CELL["x1"]) / 2
    bv.insert("ELECTRONICS", "CELL_LIFEPO4_14250", (ccx, G.CELL["z"]), tag="bb_cell")
    bv.cl(G.B_SP, along_pt(G.B_SP, 30, 40), ext=2)
    bv.text((ccx - 4, G.CELL["z"] - 0.6), "LiFePO4 14250", h=2.5, just="C")
    bv.title((6, 44.5), "SECTION B-B  (2:1)", "viewed toward +Y: cell and cradle behind the plane; PCB (y < 0) removed, see plan")
    bv.dim((-35, 0), (-35, 26), (-40, 0), "V")
    bv.dim((-35, 26), (-35, 28.2), (-40, 0), "V")
    bv.dim((45, -3), (45, 0), (49, 0), "V")
    bv.dim((32, 0), (32, 11), (41, -3), "V")
    bv.lines("THIN", [G.B_SP, (53, 11)], paper=True)
    bv.dim_ang(G.B_SP, (50, 11), along_pt(G.B_SP, 30, 20), (51.5, 16))
    bv.dim((-5, 9.6), (0, 0), (1.5, 0), "V", "<> cell axis")
    pv = View(L, sh, 113, 72, 2, win=box(-45.5, -26, 55.5, 26), mo=MO(7, 1))
    base_plan(pv)
    pl = Polygon([(-45, -25), (45, -25), (45, 25), (-45, 25)])
    pv.region(pl.difference(box(-35, -22, 35, 22)), "OUTLINE", None, brk=False)
    pv.insert("ELECTRONICS", "CELL_LIFEPO4_14250", (ccx, G.CELL["y"]), tag="pl_cell")
    pv.insert("ELECTRONICS", "PCB_MAIN_36x18x1", (G.PCB["cx"], G.PCB["cy"]), tag="pl_pcb")
    pv.insert("ELECTRONICS", "MOD_E73_NRF52840", (17, -10), tag="pl_e73")
    for nm in ("BQ25570", "LSM6DSO", "BME280"):
        cx, cy = G.COMP[nm][:2]
        pv.insert("ELECTRONICS", "IC_" + nm, (cx, cy), tag="pl_" + nm)
    pv.insert("ELECTRONICS", "VENT_EPTFE_10", (G.VENT["x"], -G.BW / 2 + G.BWALL))
    pv.text((ccx - 4, G.CELL["y"] - 0.6), "LiFePO4 14250", h=2.5, just="C")
    pv.text((17, -2.5), "E73 nRF52840", h=2.5, just="C")
    pv.text((17, -17.0), "ANT", h=2.5, just="C")
    x0 = G.B_SP[0] + 4 * math.cos(math.radians(30))
    pv.region(rect(x0, 89, -4, 4), "OUTLINE", None)
    for xx in (-43.5, 52.5):
        p = pv.m((xx, 0))
        L.pline("OUTLINE", [(p[0] - 3, p[1]), (p[0] + 3, p[1])])
        L.pline("THIN", [(p[0], p[1]), (p[0], p[1] + 4.2)])
        L.hatch("THIN", [[(p[0], p[1] + 7.2), (p[0] - 1, p[1] + 4.2), (p[0] + 1, p[1] + 4.2)]], "SOLID")
        L.text("TEXT", (p[0] + 1.8, p[1] + 2.5), 5, "B")
    pv.lines("CENTER", [(-45.5, 0), (55.5, 0)])
    pv.title((5, 37), "PLAN, LID REMOVED  (2:1)")
    pv.dim((-8, -19), (28, -19), (0, -23.5), "H", "<> PCB")
    pv.dim((28, -19), (28, -1), (31, 0), "V")
    pv.dim((-45, 25), (45, 25), (0, 28.5), "H", "<> plate")
    pv.dim((-30, 15.25), (-5, 15.25), (0, 18.5), "H", "<> cell")
    pv.dim((-5, 8), (-5, 0), (-1.5, 0), "V")
    bl = [(1, pv.m((-34, 10)), pv.m((-44, 14))), (3, pv.m((-17, 12)), pv.m((-20, 22))),
          (4, pv.m((-6, -12)), pv.m((-38, -12))), (5, pv.m((14, -6)), pv.m((14, 21))),
          (6, pv.m((2, -13)), pv.m((-20, -30))), (7, pv.m((2, -6)), pv.m((-6, 21))),
          (8, pv.m((-2, -17)), pv.m((-30, -30))), (9, pv.m((-5, -20)), pv.m((-44, -21))),
          (11, pv.m((40, -2)), pv.m((50, -15))), (12, pv.m((40, -24)), pv.m((51, -24))),
          (2, bv.m((10, 26.8)), bv.m((10, 35))), (10, bv.m((-20, 27.9)), bv.m((-26, 36)))]
    for n, t, a in bl:
        balloon(L, t, a, n)
    cols = [("Item", 10), ("Qty", 9), ("Description", 80), ("Material / spec", 53), ("Ref", 28)]
    rows = [[1, 1, "Base housing with cradle + standoffs, P-04", "ASA, FDM", "TF-WS-006"],
            [2, 1, "Lid, P-05", "ASA, FDM", "TF-WS-006"],
            [3, 1, "LiFePO4 cell 14250 (%%c14.5 x 25)", "3.2 V", "purchased"],
            [4, 1, "Main PCB-03 36 x 18 x 1", "FR4, assembled", "TF-WS-011"],
            [5, 1, "Radio module E73-2G4M08S1C", "nRF52840, 13 x 18", "purchased"],
            [6, 1, "Energy harvester BQ25570", "VQFN-20 3.5 x 3.5", "purchased"],
            [7, 1, "IMU LSM6DSO", "LGA-14 2.5 x 3", "purchased"],
            [8, 1, "Env. sensor BME280", "LGA-8 2.5 x 2.5", "purchased"],
            [9, 1, "ePTFE adhesive vent", "%%c10, IP67", "purchased"],
            [10, 1, "Flexible solar cells 64 x 38 x 0.6", "bonded to lid", "purchased"],
            [11, 1, "Mast rod 8 x 6 (same as head item 13)", "carbon tube", "purchased"],
            [12, 1, "Masthead mounting plate 90 x 50 x 3", "AlMg3 (proposal)", "-"],
            [13, 4, "PCB screw M2 x 4, PT (plastic thread)", "A2 stainless", "purchased"]]
    L.text("TEXT", (230, 279), 3.5, "PARTS LIST - BASE", 0, "L")
    table(L, 230, 275, cols, rows, h=2.0, rowh=5.0, header_h=5.0)
    notes_at(L, 232, 196, [
        "NOTES",
        "1  E73 antenna end at the -Y PCB edge, away from the cell (+Y) and",
        "   the carbon rod (+X); no copper under the antenna (PCB-03).",
        "2  Rev B: BME280 moved to (-2, -17.5), clear of standoff (-6, -17).",
        "3  Cell held in printed cradle; add a foam pad under the lid.",
        "4  Rod enters at (32, 0, 11), 30 deg; cable passage %%c6 into the box.",
        "5  PCB fixed with 4 x M2 x 4 PT screws into the standoffs."])


# =====================================================================
# Sheet 8: wiring (paper only)
# =====================================================================
def box_(L, x, y, w, h, lines, lay="OUTLINE"):
    L.pline(lay, [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], closed=True)
    for i, s in enumerate(lines):
        L.text("TEXT", (x + w / 2, y + h / 2 + (len(lines) - 1) * 2.2 - i * 4.4), 2.5 if i else 3.0, s, 0, "M")


def arrow(L, pts, label=None, lay="THIN", lp=None):
    L.pline(lay, pts)
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    ln = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
    tri = [(x1, y1), (x1 - ux * 3 - uy * 1, y1 - uy * 3 + ux * 1), (x1 - ux * 3 + uy * 1, y1 - uy * 3 - ux * 1)]
    L.pline(lay, tri, closed=True)
    L.hatch("THIN", [tri], "SOLID")
    if label:
        L.text("TEXT", lp or ((x0 + x1) / 2, (y0 + y1) / 2 + 1.5), 2.2, label, 0, "C")


def sheet8(L):
    sh = Sheet(L, 8, "Wiring and block diagram", "TF-WS-008", "none", NSHEETS)
    sh.frame(DATE)
    Pp = sh.P
    L.text("TEXT", Pp(30, 272), 5, "BLOCK DIAGRAM")
    box_(L, *Pp(30, 225), 50, 22, ["SOLAR CELLS", "64 x 38 flex, on lid"])
    box_(L, *Pp(110, 225), 50, 22, ["BQ25570", "harvester + buck"])
    box_(L, *Pp(190, 225), 50, 22, ["LiFePO4 14250", "3.2 V"])
    box_(L, *Pp(110, 175), 50, 26, ["nRF52840", "E73 module", "BLE"])
    box_(L, *Pp(30, 175), 50, 22, ["LSM6DSO", "IMU, PCB-03"])
    box_(L, *Pp(30, 140), 50, 22, ["BME280", "p / T / rH, at vent"])
    box_(L, *Pp(190, 175), 60, 26, ["HEAD (via 5-core)", "TMAG5273 - I2C", "DRV5032 - SPEED"])
    arrow(L, [Pp(80, 236), Pp(110, 236)], "Vin (MPPT)")
    arrow(L, [Pp(160, 240), Pp(190, 240)], "VBAT chg")
    arrow(L, [Pp(190, 230), Pp(160, 230)], "VBAT")
    arrow(L, [Pp(135, 225), Pp(135, 201)], "3V3 (buck)", lp=Pp(147, 213))
    arrow(L, [Pp(110, 192), Pp(80, 192)], "I2C SDA/SCL")
    arrow(L, [Pp(120, 175), Pp(120, 151), Pp(80, 151)], "I2C", lp=Pp(100, 153))
    arrow(L, [Pp(160, 192), Pp(190, 192)], "I2C + 3V3", lp=Pp(175, 194))
    arrow(L, [Pp(190, 182), Pp(160, 182)], "SPEED -> GPIO IRQ", lp=Pp(175, 177))
    L.text("TEXT", Pp(30, 128), 2.2, "I2C bus shared: TMAG5273 (head), LSM6DSO, BME280; pull-ups 4.7k on PCB-03. DRV5032 output -> GPIO with pull-up, edge IRQ.")
    L.text("TEXT", Pp(260, 272), 5, "5-CORE CABLE HEAD -> BASE")
    cols = [("Core", 12), ("Signal", 20), ("Head end (PCB-01)", 58), ("Base end (PCB-03)", 52)]
    rows = [[1, "3V3", "P1: U1-4 VCC, W1 (DRV VCC)", "J1-1: BQ25570 VOUT"],
            [2, "GND", "P2: U1-2, U1-3, W2", "J1-2: GND"],
            [3, "SDA", "P3: U1-6 SDA", "J1-3: nRF52840 SDA"],
            [4, "SCL", "P4: U1-1 SCL", "J1-4: nRF52840 SCL"],
            [5, "SPEED", "P5: W3 = DRV5032 OUT", "J1-5: nRF52840 GPIO, IRQ"]]
    table(L, 260, 266, cols, rows, h=2.0, rowh=6.0, header_h=6.0)
    L.text("TEXT", Pp(260, 222), 2.2, "Cable %%c2.8 runs inside the 8 x 6 carbon rod; colours per supplier.")
    L.text("TEXT", Pp(260, 217), 2.2, "In the head the 3 wires of the DRV5032 strip run down the tube bore,")
    L.text("TEXT", Pp(260, 212), 2.2, "exit through the slot at z -2.6 and the %%c1.2 channel (x 3.5) into")
    L.text("TEXT", Pp(260, 207), 2.2, "the cavity and land on PCB-01 pads W1-W3 (VCC, GND, OUT).")
    L.text("TEXT", Pp(260, 190), 3.5, "ROUTE")
    route = ["DRV5032 strip PCB-02 (z 22.5)", "tube bore %%c2.5", "slot z -2.6 + %%c1.2 channel x 3.5",
             "PCB-01 + TMAG5273 (z -5.65)", "cavity %%c9.6 -> rod socket z -26",
             "carbon rod 8 x 6", "base socket (32, 0, 11) -> PCB-03 J1"]
    for i, s in enumerate(route):
        y = 182 - i * 11.0
        box_(L, *Pp(262, y - 3), 85, 6.5, [s])
        if i:
            arrow(L, [Pp(304, y + 11.0 - 3), Pp(304, y + 3.5)])
    notes_at(L, 30, 110, [
        "NOTES",
        "1  PCB-01 carries all 5 signals to the cable; PCB-02 joins it with 3 wires (VCC, GND, OUT).",
        "2  TMAG5273 INT (U1-5) is not connected (5-core cable); use polling or the I2C wake-up.",
        "3  Strain relief / potting at the rod socket: see variant B (sheet 9).",
        "4  PCB details: sheets 10 (PCB-01, PCB-02) and 11 (PCB-03)."], dy=5.0)


# =====================================================================
# Sheet 9: variant B proposals
# =====================================================================
def sheet9(L):
    SBv = G.head_sections("B")
    sh = Sheet(L, 9, "Variant B proposals", "TF-WS-009", "2:1, 5:1", NSHEETS)
    sh.frame(DATE)
    w = box(-26, -44, 14, 36)
    View(L, sh, 80, 118, 2, mo=(0.0, 0.0), vpwin=w)                 # rev B model at the origin
    L.text("TEXT", (80 - 12, 118 + 80), 5, f"REV {REV}  (2:1)", 0, "C")
    L.text("TEXT", (80 - 12, 118 + 74), 3.5, "current design, for comparison", 0, "C")
    VBL = "VARIANT_B"
    vb = View(L, sh, 175, 118, 2, win=w, mo=MO(9, 0))
    for k in ("body", "vane", "cup"):
        vb.region(SBv[k], VBL, None)
    vb.region(SBv["body"], None, ("ANSI31", 0, 2.0, VBL), brk=False)
    vb.region(SBv["vane_hub"], None, ("ANSI31", 90, 2.0, VBL), brk=False)
    vb.region(SBv["cup_hub"], None, ("ANSI31", 0, 1.2, VBL), brk=False)
    insert_head_parts(vb, tags=False)
    jz = VB["joint_z"]
    vb.lines(VBL, [along_pt((0, jz), G.HEAD_ROD_ANG, 4, -4), along_pt((0, jz), G.HEAD_ROD_ANG, 34, -4)])
    vb.lines(VBL, [along_pt((0, jz), G.HEAD_ROD_ANG, 4, 4), along_pt((0, jz), G.HEAD_ROD_ANG, 34, 4)])
    vb.cl((0, -44), (0, 36), ext=2)
    vb.title((-6, 40), "VARIANT B  (2:1)", "layer VARIANT_B")
    vb.dim((6, 0), (6, VB["body_bot"]), (10, 0), "V")
    vb.dim((6, 0), (6, jz), (12.5, 0), "V")
    vb.dim((6, D["pcb_bot"]), (6, VB["body_bot"]), (15, 0), "V", "<> below disc")
    leader_note(L, vb.m(along_pt((0, jz), G.HEAD_ROD_ANG, 1.5, 2.4)), vb.m((-24, -41)),
                ["potting cavity %%c7.2: PU potting", "+ cable knot = strain relief"], h=2.2)
    vd = View(L, sh, 300 - 5 * 4.0, 135 - 5 * 7.4, 5, mo=MO(9, 0), circ=((4.0, 7.4), 9.6))
    vd.title((4.0, 7.4 + 12.0), "DETAIL E - DRIP SKIRTS  (5:1)")
    vd.dim((6.0, -1.0), (6.4, -1.0), (0, -3.6), "H", "<>")
    vd.dim((7.2, VB["vskirt_z0"]), (7.2, P["washer_t"] + 1.0), (14.6, 0), "V")
    vd.dim((7.2, VB["cskirt_z0"]), (7.2, P["cup_hub_bot"] + 1.0), (14.6, 0), "V")
    vd.dim((6.4, 15.6), (7.2, 15.6), (0, 18.0), "H", "<>")
    vbt = [["Vane hub OD", "%%c12", "magnet pocket %%c10.15 (print) + 2 x 0.9 wall = %%c11.95"],
           ["", "", "-> %%c11 leaves 0.42 wall: below 2 perimeters -> NOT feasible"],
           ["Cup hub OD", "%%c12", "rev B: bore %%c5.65 (print) + 0.8 web + magnet 2 + 0.45 cap"],
           ["", "", "-> needs r 6.07 incl. print: %%c12 is the minimum, %%c11 NOT feasible"],
           ["Conclusion", "", "both hubs stay %%c12; %%c11 would need an 8 x 4 x 3 ring magnet"]]
    L.text("TEXT", (232, 272), 3.5, "HUB DIAMETER STUDY", 0, "L")
    table(L, 232, 268, [("", 26), ("", 16), ("", 136)], vbt, h=2.0, rowh=5.0, header_h=0.01)
    notes_at(L, 232, 232, [
        "VARIANT B - PROPOSALS (not released)",
        "1  Body bottom z -34 -> -26.5 (20 below disc), rod joint z -26 -> -18.5.",
        "2  Drip skirts %%c14.4 / %%c12.8 (0.4 radial labyrinth) on vane hub",
        "   (over body top, 1.6 overlap) and cup hub (over vane hub, 1.4).",
        "3  Potting cavity %%c7.2 at the socket, PU potting + cable knot.",
        "4  OPEN: upward retention of both hubs (gravity only today).",
        "   Proposal: snap bead on the cup hub skirt + e-clip on the tube."])


# =====================================================================
# Sheet 10: PCB-01 sensor disc + PCB-02 Hall strip (10:1)
# =====================================================================
def pad(v, c, w, h, lay="PCB_COPPER"):
    v.region(rect(c[0] - w / 2, c[0] + w / 2, c[1] - h / 2, c[1] + h / 2), lay, ("SOLID", 0, 1, lay), win=None)


U1_PADS = [((-0.95, -1.3), 1, "SCL"), ((0.0, -1.3), 2, "GND"), ((0.95, -1.3), 3, "GND/TEST"),
           ((0.95, 1.3), 4, "VCC"), ((0.0, 1.3), 5, "INT"), ((-0.95, 1.3), 6, "SDA")]
W_PADS = [((3.25, 1.0), "W1", "VCC"), ((3.25, 0.0), "W2", "GND"), ((3.25, -1.0), "W3", "OUT")]
P_PADS = [(90, "P1", "3V3"), (162, "P2", "GND"), (234, "P3", "SDA"), (306, "P4", "SCL"), (18, "P5", "SPEED")]


def sheet10(L):
    sh = Sheet(L, 10, "PCB-01 sensor disc, PCB-02 Hall strip", "TF-WS-010", "10:1", NSHEETS)
    sh.frame(DATE, extra="FR4, ENIG")
    R = P["pcb_d"] / 2
    # --- PCB-01 top ---
    t = View(L, sh, 90, 205, 10, mo=MO(10, 0))
    t.circle("OUTLINE", (0, 0), R)
    t.circle("PCB_KEEPOUT", (0, 0), 4.1)
    t.lines("ELECTRONICS", [(-1.45, -0.8), (1.45, -0.8), (1.45, 0.8), (-1.45, 0.8)], closed=True)
    for c, n, s in U1_PADS:
        pad(t, c, 0.6, 1.1)
    t.circle("ELECTRONICS", (-1.15, -0.5), 0.12)
    for c, (w, h) in (((0.95, 2.75), (1.0, 0.5)), ((2.1, -2.75), (1.0, 0.5))):
        t.lines("ELECTRONICS", [(c[0] - w / 2, c[1] - h / 2), (c[0] + w / 2, c[1] - h / 2), (c[0] + w / 2, c[1] + h / 2),
                                (c[0] - w / 2, c[1] + h / 2)], closed=True)
        pad(t, (c[0] - 0.48, c[1]), 0.5, 0.55); pad(t, (c[0] + 0.48, c[1]), 0.5, 0.55)
    for c, n, s in W_PADS:
        pad(t, c, 0.8, 0.6)
    t.cl((-5.4, 0), (5.4, 0)); t.cl((0, -5.4), (0, 5.4))
    t.title((0, 6.0), "PCB-01 TOP  (10:1)", "components; +X = forward = wire pads")
    t.dim_circ((0, 0), R, 135, (-5.6, 5.2))
    t.dim((0, 1.0), (3.25, 1.0), (0, 4.4), "H")
    t.dim((3.25, -1.0), (3.25, 1.0), (5.4, 0), "V")
    t.dim((-0.95, -1.3), (0.95, -1.3), (0, -5.2), "H", "2 x 0.95")
    for c, n, s in U1_PADS:
        t.text((c[0], c[1] + (0.75 if c[1] > 0 else -1.05)), str(n), h=2.0, just="C")
    t.text((-2.4, 0.0), "U1", h=2.5, just="MR")
    t.text((0.95, 3.25), "C1", h=2.2, just="C"); t.text((2.1, -3.55), "C2", h=2.2, just="C")
    for c, n, s in W_PADS:
        t.text((c[0] + 0.6, c[1]), n, h=2.0, just="ML")
    # --- PCB-01 bottom ---
    b = View(L, sh, 210, 205, 10, mo=MO(10, 1))
    b.circle("OUTLINE", (0, 0), R)
    for ang, n, s in P_PADS:
        c = (2.6 * math.cos(math.radians(ang)), 2.6 * math.sin(math.radians(ang)))
        b.circle("PCB_COPPER", c, 0.55)
        b.text((c[0] * 1.55, c[1] * 1.55), f"{n} {s}", h=2.0, just="M")
    b.cl((-5.4, 0), (5.4, 0)); b.cl((0, -5.4), (0, 5.4))
    b.circle("THIN", (0, 0), 2.6, lt="ISO04W100")
    b.title((0, 6.0), "PCB-01 BOTTOM  (10:1)", "seen through from above (X right, Y up)")
    b.dim_circ((0, 0), 2.6, 225, (-4.8, -4.8), text="%%c<> pad circle")
    # --- PCB-01 edge ---
    e = View(L, sh, 90, 97, 10, mo=MO(10, 2))
    e.region(rect(-R, R, 0, P["pcb_t"]), "OUTLINE", ("ANSI31", 0, 1.0))
    e.region(rect(-1.45, 1.45, P["pcb_t"] + 0.1, P["pcb_t"] + 1.45), "ELECTRONICS")
    e.region(rect(0.45, 1.45, P["pcb_t"], P["pcb_t"] + 0.5), "ELECTRONICS")
    e.title((0, 4.4), "PCB-01 EDGE  (10:1)")
    e.dim((R, 0), (R, P["pcb_t"]), (5.6, 0), "V")
    e.dim((-1.45, P["pcb_t"]), (-1.45, P["pcb_t"] + 1.45), (-5.6, 0), "V", "<> max")
    # --- PCB-02 front (faces +X) ---
    s = View(L, sh, 320, 190, 10, mo=MO(10, 3))
    s.lines("OUTLINE", [(-1, 0), (1, 0), (1, 3.2), (-1, 3.2)], closed=True)
    s.lines("ELECTRONICS", [(-0.55, 0.9), (0.55, 0.9), (0.55, 2.3), (-0.55, 2.3)], closed=True)
    s.circle("ELECTRONICS", (-0.35, 2.1), 0.08)
    for k, y in enumerate((-0.65, 0.0, 0.65)):
        pad(s, (y, 0.45), 0.45, 0.6)
    s.cl((-1.4, 1.6), (1.4, 1.6))
    s.title((0, 5.2), "PCB-02 FRONT (+X)", "10:1, DRV5032 at z 22.5")
    s.dim((-1, 0), (1, 0), (0, -0.9), "H")
    s.dim((1, 0), (1, 3.2), (1.9, 0), "V")
    s.dim((-1, 0), (-1, 1.6), (-1.9, 0), "V", "<> (Hall centre)")
    for k, (y, n) in enumerate(((-0.65, "S1"), (0.0, "S2"), (0.65, "S3"))):
        s.text((y, -0.25), n, h=1.8, just="TC")
    s.text((0, 1.6), "U2", h=2.2, just="M")
    s2 = View(L, sh, 370, 190, 10, mo=MO(10, 4))
    s2.region(rect(-0.2, 0.2, 0, 3.2), "OUTLINE", ("ANSI31", 0, 1.0), win=None)
    s2.region(rect(0.2, 0.6, 0.9, 2.3), "ELECTRONICS", win=None)
    s2.title((0.2, 5.2), "EDGE")
    s2.dim((-0.2, 3.2), (0.2, 3.2), (0, 3.9), "H")
    rows = [["U1-1", "SCL", "P4 (via)", "TMAG5273, SOT-23-6"],
            ["U1-2, U1-3", "GND", "P2, W2, C1, C2", "pin 3 = TEST, tie to GND"],
            ["U1-4", "VCC 3V3", "P1, C1 100 nF", "C1 at the pin"],
            ["U1-5", "INT", "n.c.", "5-core cable"],
            ["U1-6", "SDA", "P3 (via)", ""],
            ["W1 / W2 / W3", "VCC/GND/OUT", "to PCB-02 S1/S2/S3", "C2 100 nF at W1"],
            ["P1..P5", "cable", "3V3 GND SDA SCL SPEED", "%%c1.1 pads, bottom"],
            ["PCB-02 U2-1", "VCC", "S1", "DRV5032 X2SON"],
            ["PCB-02 U2-2", "GND", "S2", ""],
            ["PCB-02 U2-4", "OUT", "S3", "FA/FB/AJ: pin 3 n.c."]]
    table(L, 232, 150, [("Pin / pad", 28), ("Net", 24), ("Connects to", 46), ("Remark", 46)], rows,
          h=1.9, rowh=4.5, header_h=5.0)
    notes_at(L, 25, 76, [
        "NOTES",
        "1  PCB-01: FR4 0.8, 2 layers, 1 oz, ENIG, %%c9.2 +0/-0.1. U1 centred on the axis (Hall element at the",
        "   package centre assumed - check the TMAG5273 sensor location). Press against the %%c8.4 stop ring:",
        "   no copper on top outside r 4.1 (dashed circle).",
        "2  PCB-02: FR4 0.4, 2 x 3.2, delivered in a panel with break-off tabs. 3 wires AWG36 PTFE to W1-W3.",
        "3  Footprints per TI land patterns (SOT-23-6 DBV, X2SON DMR); copper routing to be done in ECAD."], dy=4.8)


# =====================================================================
# Sheet 11: PCB-03 main board (5:1)
# =====================================================================
MAIN = [  # ref, part, package, cx, cy, w, h, side, note
    ("U1", "E73-2G4M08S1C (nRF52840)", "module 13 x 18", 7.0, 0.0, 13.0, 18.0, "top", "antenna -Y, keep-out"),
    ("U2", "BQ25570", "VQFN-20 3.5x3.5", -8.0, -4.0, 3.5, 3.5, "top", "harvester + buck"),
    ("U3", "LSM6DSO", "LGA-14 2.5x3", -8.0, 4.0, 2.5, 3.0, "top", "IMU"),
    ("U4", "BME280", "LGA-8 2.5x2.5", -12.0, -7.5, 2.5, 2.5, "top", "near vent, rev B"),
    ("L1", "22 uH boost inductor", "3.0 x 3.0", -13.0, -1.5, 3.0, 3.0, "top", "BQ25570 L1"),
    ("L2", "10 uH buck inductor", "2.5 x 2.0", -4.0, -6.5, 2.5, 2.0, "top", "BQ25570 L2"),
]
J1 = [(16.0, -4.0 + 2.0 * i, f"J1-{i + 1}", s) for i, s in enumerate(("3V3", "GND", "SDA", "SCL", "SPEED"))]
J2 = [(-13.0, 7.6, "J2-1", "BAT+"), (-10.5, 7.6, "J2-2", "BAT-")]
J3 = [(-16.5, 2.5, "J3-1", "SOL+"), (-16.5, 0.0, "J3-2", "SOL-")]
TP = [(2.0 + 2.54 * i, 0.0, f"TP{i + 1}", s) for i, s in enumerate(("VDD", "SWDIO", "SWCLK", "GND", "RESET"))]
HOLES = ((-16, -7), (16, -7), (-16, 7), (16, 7))


def sheet11(L):
    sh = Sheet(L, 11, "PCB-03 main board", "TF-WS-011", "5:1, 2:1", NSHEETS)
    sh.frame(DATE, extra="FR4 1.0, ENIG")
    t = View(L, sh, 125, 200, 5, mo=MO(11, 0))
    t.lines("OUTLINE", [(-18, -9), (18, -9), (18, 9), (-18, 9)], closed=True)
    for q in HOLES:
        t.circle("OUTLINE", q, 1.1)
        t.circle("PCB_KEEPOUT", q, 2.0)
    for ref, part, pk, cx, cy, w, h, side, note in MAIN:
        t.lines("ELECTRONICS", [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2),
                                (cx - w / 2, cy + h / 2)], closed=True)
        if ref.startswith("U"):
            t.circle("ELECTRONICS", (cx - w / 2 + 0.45, cy + h / 2 - 0.45), 0.2)
    t.region(rect(0.5, 13.5, -9, -5), "PCB_KEEPOUT", ("ANSI31", 0, 1.5, "PCB_KEEPOUT"), win=None)
    t.lines("THIN", [(-6.0, -4.5), (-0.2, -4.5), (-0.2, 8.5), (-6.0, 8.5)], closed=True, lt="ISO05W100")
    for x, y, n, s in J1:
        pad(t, (x, y), 1.2, 1.2)
    for x, y, n, s in J2 + J3:
        pad(t, (x, y), 1.5, 1.5)
    t.cl((-19.5, 0), (19.5, 0)); t.cl((0, -10.5), (0, 10.5))
    t.title((0, 13.0), "PCB-03 TOP  (5:1)", "origin = board centre = base (10, -10); +X forward")
    for ref, part, pk, cx, cy, w, h, side, note in MAIN:
        t.text((cx, cy + (2.0 if ref == "U1" else 0)), ref, h=2.5, just="M")
    t.text((7.0, -7.0), "ANTENNA KEEP-OUT", h=2.2, just="M")
    t.text((-3.1, 2.0), "Z1", h=2.5, just="M")
    for x, y, n, s in J1:
        t.text((x + 1.0, y), s, h=1.8, just="ML")
    for x, y, n, s in J2:
        t.text((x, y - 1.2), s, h=1.8, just="TC")
    for x, y, n, s in J3:
        t.text((x + 1.0, y), s, h=1.8, just="ML")
    t.dim((-18, -9), (18, -9), (0, -12.6), "H")
    t.dim((-18, -9), (-18, 9), (-20.4, 0), "V")
    t.dim((-16, 7), (16, 7), (0, 11.0), "H")
    t.dim((16, -7), (16, 7), (21.6, 0), "V")
    t.dim((16, -4), (16, 4), (19.6, 0), "V", "4 x 2 = <>")
    t.dim((0, -9), (0.5, -9), (0, -10.8), "H")
    t.dim_circ((-16, -7), 1.1, 225, (-20, -11.5), text="4x %%c<>")
    # --- bottom 2:1 ---
    bt = View(L, sh, 85, 100, 2, mo=MO(11, 1))
    bt.lines("OUTLINE", [(-18, -9), (18, -9), (18, 9), (-18, 9)], closed=True)
    for q in HOLES:
        bt.circle("OUTLINE", q, 1.1)
    for x, y, n, s in TP:
        bt.circle("PCB_COPPER", (x, y), 0.5)
    bt.cl((-19.5, 0), (19.5, 0))
    bt.title((0, 14.5), "PCB-03 BOTTOM  (2:1)", "seen through from above; SWD test pads")
    for x, y, n, s in TP:
        bt.text((x, y + 1.6), n, h=1.8, just="C")
        bt.text((x, y - 1.4), s, h=1.6, just="MR", rot=90)
    bt.dim((2.0, 0), (12.16, 0), (0, -7.5), "H", "4 x 2.54")
    rows = [[r[0], r[1], r[2], fmtv(r[3]), fmtv(r[4]), r[7]] for r in MAIN]
    rows += [["Z1", "passives BQ25570 + 2x 4.7k I2C", "0402 zone", "-3.1", "2.0", "top"],
             ["J1", "head cable 3V3/GND/SDA/SCL/SPEED", "5 pads 1.2", "16", "-4..4", "top"],
             ["J2", "cell BAT+ / BAT-", "2 pads 1.5", "-13/-10.5", "7.6", "top"],
             ["J3", "solar SOL+ / SOL-", "2 pads 1.5", "-16.5", "2.5/0", "top"],
             ["TP1-5", "SWD VDD/SWDIO/SWCLK/GND/RST", "%%c1.0, 2.54", "2..12.2", "0", "bottom"],
             ["H1-4", "M2 PT screws to standoffs", "%%c2.2", "+-16", "+-7", "-"]]
    table(L, 246, 278, [("Ref", 13), ("Part", 60), ("Package", 33), ("X", 18), ("Y", 18), ("Side", 16)], rows,
          h=1.9, rowh=4.5, header_h=5.0)
    notes_at(L, 246, 196, [
        "NOTES",
        "1  FR4 1.0, 2 layers, 1 oz, ENIG. Coordinates from board centre;",
        "   board centre = base (10, -10), z 6..7 on 4 standoffs.",
        "2  Antenna keep-out: no copper on any layer in the hatched area.",
        "3  Z1: BQ25570 passives (CIN, CSTOR, CBAT, CREF, CHVR, COUT,",
        "   ROC1/2, ROV1/2, ROK1-3, ROUT1/2) per the TI design procedure;",
        "   values for LiFePO4 (VBAT_OV 3.6 V) to be calculated.",
        "4  Footprints per manufacturer land patterns; routing in ECAD.",
        "5  BME280 at the -Y edge next to the vent; keep it away from L1/U2."])


# =====================================================================
def reference_layer(L):
    """STEP slices (y = 0) from model.py on the locked, non-plotting REFERENCE layer (rev A geometry)."""
    H = json.load(open(os.path.join(HERE, "head_slice.json")))
    v = View(L, None, 0, 0, 1, vp=False, mo=(0.0, 0.0))
    for nm, d in H.items():
        for pl in d["y0"]:
            ls = LineString([(q[0], q[2]) for q in pl]).intersection(AA_WIN)
            for g in getattr(ls, "geoms", [ls]):
                if not g.is_empty and g.geom_type == "LineString":
                    v.lines("REFERENCE", list(g.coords))
    B = json.load(open(os.path.join(HERE, "base_slice.json")))
    v = View(L, None, 0, 0, 1, vp=False, mo=MO(7, 0))
    for nm, d in B.items():
        for pl in d["y0"]:
            ls = LineString([(q[0], q[2]) for q in pl]).intersection(BB_WIN)
            for g in getattr(ls, "geoms", [ls]):
                if not g.is_empty and g.geom_type == "LineString":
                    v.lines("REFERENCE", list(g.coords))
    with L.at("FOOT"):
        L.raw('(vl-cmdf "_.-LAYER" "_LO" "REFERENCE" "")')


def build():
    os.makedirs(OUT, exist_ok=True)
    L = Lisp()
    L.header(os.path.join(OUT, "build.log").replace("\\", "/"))
    S = G.head_sections()
    make_blocks(L, S)
    for fn in (sheet1, sheet2, sheet3, sheet4, sheet5, sheet6, sheet7, sheet8, sheet9, sheet10, sheet11):
        fn(L)
    for sh in L.sheets:
        sh.finish()
    reference_layer(L)
    L.footer(os.path.join(OUT, "tags.csv").replace("\\", "/"))
    path = os.path.join(OUT, f"windsensor_rev_{REV}.lsp")
    txt = L.text_all()
    open(path, "w", encoding="utf-8").write(txt)
    print(path, txt.count("\n") + 1, "lines;", "layouts:", [s.name for s in L.sheets])
    print("balance", balance())
    return path


if __name__ == "__main__":
    build()
