"""Build the TAKE FIVE wind sensor drawing set as one LISP file for ZWCAD.

python ws_sheets.py  ->  ../cad_src/out/windsensor_rev_A.lsp   (load it in ZWCAD)
"""
import math, os, datetime, json
from shapely.geometry import box, Polygon, LineString, Point
from shapely.ops import unary_union
from shapely import affinity
import ws_geom as G
from ws_geom import P, D, rect, along, along_pt, sym, VB
from ws_draft import Lisp, View, Sheet, balloon, leader_note, table, wavy, polys_of, SCALES

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
DATE = "2026-12-12"
NSHEETS = 9
SR = os.path.join(HERE, "..").replace("\\", "/")

# hatch styles (pattern, angle offset, spacing in paper mm)
H_BODY = ("ANSI31", 0, 2.0)
H_VANE = ("ANSI31", 90, 2.0)       # 45 + 90 = 135 deg
H_CUP = ("ANSI31", 0, 1.2)
H_HOUSING = ("ANSI31", 0, 2.0)
H_LID = ("ANSI31", 90, 1.5)


class Ident:          # dummy sheet for block definitions (origin 0,0)
    x0 = y0 = 0.0


def bview(L):
    return View(L, Ident(), 0, 0, 1)


# =====================================================================
# Blocks: one per purchased part (section / plan outline in model mm)
# =====================================================================
def make_blocks(L, S):
    def blk(name, items):
        L.begin_block(name)
        v = bview(L)
        for poly, hatch in items:
            v.region(poly, lay="0", hatch=hatch, win=None)
        L.end_block()

    sh = lambda g, dx, dz: affinity.translate(g, -dx, -dz)
    hs = lambda sp, ang=0, pat="ANSI31": (pat, ang, sp, "SECTION_HATCH")
    # spacing chosen for 5:1 inserts (head) -> 0.2 mm model = 1.0 mm paper
    blk("TUBE_316_4x2.5x32.5", [(sh(S["tube"], 0, P["tube_bot"]), hs(0.24, 0))])
    blk("PIVOT_PIN_2.5", [(sh(S["pin"], 0, D["pin_bot"]), None)])
    blk("JEWEL_SAPPHIRE_3x1.5", [(sh(S["jewel"], 0, D["jewel_z"][0]), hs(0.12, 90))])
    blk("SLEEVE_IGLIDUR_4x5.5x4", [(sym(P["sleeve_id"] / 2, P["sleeve_od"] / 2, 0, P["sleeve_len"]), hs(0.16, 90))])
    blk("WASHER_IGLIDUR_4.2x8x0.8", [(sym(P["washer_id"] / 2, P["washer_od"] / 2, 0, P["washer_t"]), hs(0.16, 90))])
    blk("MAGNET_RING_10x5x3_DIAM", [(sym(P["ring_id"] / 2, P["ring_od"] / 2, 0, P["ring_h"]), hs(0.25, 0, "ANSI37"))])
    blk("MAGNET_2x2_SPEED", [(rect(0, 2, -1, 1), hs(0.25, 0, "ANSI37"))])
    blk("PCB_DISC_9.2x0.8", [(rect(-P["pcb_d"] / 2, P["pcb_d"] / 2, 0, P["pcb_t"]), ("SOLID", 0, 1, "0"))])
    blk("PCB_SLIVER_0.4x2x3.2", [(rect(-0.2, 0.2, -1.6, 1.6), ("SOLID", 0, 1, "0"))])
    # ICs: outline + leads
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
    # --- base parts, plan (XY) or section, base = centre; spacing for 2:1 inserts ---
    L.begin_block("CELL_LIFEPO4_14250")
    v = bview(L)
    v.region(rect(-12.5, 12.5, -7.25, 7.25), lay="0", win=None)
    v.lines("0", [(11.5, -7.25), (11.5, 7.25)])
    v.region(rect(12.5, 13.0, -2.5, 2.5), lay="0", win=None)
    v.text((-6, -1), "LiFePO4 14250", h=2.0 / 2)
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
    v.text((0, -7.6), "ANT", h=1.2, just="M")
    v.text((0, 1.5), "E73 nRF52840", h=1.0, just="M")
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
    v = bview(L)                                          # plan: adhesive membrane on inner wall face (y = 0 local)
    v.region(rect(-5, 5, 0, 0.3), lay="0", hatch=("SOLID", 0, 1, "0"), win=None)
    L.end_block()


def insert_head_parts(v, S, tags=True):
    """Purchased parts of the head as block inserts in a section view."""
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


def head_parts_raw(v, S, cats=True):
    """Same purchased parts as raw clipped geometry (for detail views)."""
    hp = lambda sp, ang=90, pat="ANSI31": (pat, ang, sp)
    s = v.s
    v.region(S["tube"], "OUTLINE", ("ANSI31", 0, 1.2))
    v.region(S["pin"], "BEARINGS")
    v.region(S["jewel"], "BEARINGS", hp(0.9))
    for n in ("vsl1", "vsl2", "csl1", "csl2"):
        v.region(S[n], "BEARINGS", hp(0.9))
    v.region(S["washer"], "BEARINGS", hp(0.9))
    v.region(S["ring"], "MAGNETS", ("ANSI37", 0, 1.5))
    v.region(S["smag"], "MAGNETS", ("ANSI37", 0, 1.2))
    v.region(S["disc"], "ELECTRONICS", ("SOLID", 0, 1, "ELECTRONICS"))
    v.region(S["sliver"], "ELECTRONICS", ("SOLID", 0, 1, "ELECTRONICS"))
    v.region(S["tmag"], "ELECTRONICS")
    v.region(S["drv"], "ELECTRONICS")


# =====================================================================
# Sheet 1: head assembly
# =====================================================================
def sheet1(L):
    S = G.head_sections()
    sh = Sheet(L, 1, "Head assembly", "TF-WS-001", "5:1 (A-A), 1:1", NSHEETS)
    sh.frame(DATE)
    # ---------- Section A-A 5:1 ----------
    win = box(-12.5, -8.0, 12.5, 34.4)
    v = View(L, sh, 105, 60, 5, win=win)
    v.region(S["body"], "OUTLINE", H_BODY, tag="body")
    v.region(S["vane"], "OUTLINE", None, tag="vane_outline")
    v.region(S["vane_hub"], None, H_VANE, brk=False, tag="vane_hub")
    v.region(S["cup"], "OUTLINE", None, tag="cup_outline")
    v.region(S["cup_hub"], None, H_CUP, brk=False, tag="cup_hub")
    insert_head_parts(v, S)
    v.cl((0, -8.0), (0, 34.4), ext=6)
    v.cl((-12.5, D["boom_z"]), (12.5, D["boom_z"]), ext=0)
    v.cl((5.5, P["arm_z"]), (12.5, P["arm_z"]), ext=0)
    v.title((0, 41.5), "SECTION A-A  (5:1)", "plane y = 0 (XZ), viewed from -Y")
    v.text((-12.5, -9.6), "body continues below (break), see 1:1 view and sheet 3", h=2.5)
    # detail indicators
    for c, r, lab in (((0, 30.6), 2.6, "X"), ((0, -1.8), 6.6, "Y"), ((1.5, 23.5), 2.9, "Z")):
        v.circle("THIN", c, r)
        q = v.m((c[0] - r * 0.75, c[1] + r * 0.75))
        L.text("TEXT", (q[0] - 2, q[1] + 2), 5, lab.upper(), 0, "R")
    # dims (right side)
    x1, x2, x3 = 8.0, 10.6, 13.0
    v.dim((6, 0), (6, P["washer_t"]), (x1, 0), "V")
    v.dim((6, P["washer_t"]), (6, P["vane_hub_top"]), (x1, 0), "V")
    v.dim((6, P["vane_hub_top"]), (6, P["cup_hub_bot"]), (x1, 0), "V", tag="dim_hubgap")
    v.dim((6, P["cup_hub_bot"]), (6, P["cup_hub_top"]), (x1, 0), "V")
    v.dim((2, 0), (2, P["tube_top"]), (x2, 0), "V")
    v.dim((2, P["tube_bot"]), (2, 0), (x2, 0), "V")
    v.dim((0, 0), (0, D["pin_tip"]), (x3, 0), "V")
    v.dim((6, 0), (6, P["cavity_top"]), (x1, 0), "V")
    v.dim((4.6, P["cavity_top"]), (4.6, D["pcb_top"]), (x2, 0), "V")
    v.dim((-6, P["cup_hub_top"]), (6, P["cup_hub_top"]), (0, 36.2), "H", "%%c<>")
    v.dim((-2, P["tube_bot"]), (2, P["tube_bot"]), (0, -7.2), "H", "%%c<>")
    # balloons (item numbers = BOM)
    bl = [(1, (-5.4, -5.0), (-16.5, -4)), (2, (-5.0, 11.0), (-16.5, 10)), (3, (-5.0, 22.5), (-16.5, 21)),
          (4, (-1.62, 6.0), (-16.5, 6)), (5, (-0.6, 28.0), (-16.5, 28)), (6, (-1.0, 31.6), (-16.5, 32.5)),
          (7, (-2.4, 13.0), (-16.5, 15)), (8, (3.6, 0.4), (16.0, 2.4)), (9, (4.3, 2.8), (16.0, 6.5)),
          (10, (3.4, 23.8), (16.0, 19.5)), (11, (0.05, 23.2), (16.0, 16.8)), (12, (1.0, -5.0), (16.0, -5.5))]
    for n, tgt, at in bl:
        balloon(L, v.m(tgt), v.m(at), n)
    # ---------- side view 1:1 ----------
    sv = View(L, sh, 340, 202, 1)
    E = G.head_exterior()
    for k in ("body", "washer", "vane", "cup_hub"):
        sv.region(E[k], "OUTLINE", None, win=None, tag="sv_" + k)
    # rod: s 22..62, break at end
    a0, a1 = D["sock_len"], 62.0
    for w in (-P["rod_od"] / 2, P["rod_od"] / 2):
        sv.lines("OUTLINE", [along_pt(G.J0, G.HEAD_ROD_ANG, a0, w), along_pt(G.J0, G.HEAD_ROD_ANG, a1, w)])
    wavy(L, sv.m(along_pt(G.J0, G.HEAD_ROD_ANG, a1, -4)), sv.m(along_pt(G.J0, G.HEAD_ROD_ANG, a1, 4)))
    sv.cl(G.J0, along_pt(G.J0, G.HEAD_ROD_ANG, a1), ext=3)
    # arms and cups (projection from -Y)
    az, ar = P["arm_z"], P["arm_d"] / 2
    sv.lines("OUTLINE", [(6, az - ar), (P["cup_r"] - 8.2, az - ar)])
    sv.lines("OUTLINE", [(6, az + ar), (P["cup_r"] - 8.2, az + ar)])
    sv.lines("OUTLINE", [(-3.0, az - ar), (-17 + 9 * 0.5, az - ar)])     # 240 deg arm, in front
    sv.lines("OUTLINE", [(-3.0, az + ar), (-17 + 9 * 0.5, az + ar)])
    sv.circle("OUTLINE", (P["cup_r"], az), P["cup_d"] / 2, tag="sv_cup0")
    sv.circle("OUTLINE", (P["cup_r"], az), P["cup_d"] / 2 - P["cup_wall"])
    sv.circle("OUTLINE", (-17.0, az), P["cup_d"] / 2)
    sv.lines("OUTLINE", [(-17 + 4.5 * math.cos(math.radians(t)), az + 9 * math.sin(math.radians(t))) for t in range(90, 271, 6)])
    # cup sweep envelope (phantom) + clearances
    for sx in (-1, 1):
        sv.circle("THIN", (sx * P["cup_r"], az), P["cup_d"] / 2, lt="ISO05W100", tag="sweep" if sx > 0 else None)
    sv.text((-P["cup_r"], az - 12.5), "cup sweep (phantom)", h=2.0, just="C")
    sv.cl((0, -40), (0, 38), ext=0)
    sv.cl((-110, D["boom_z"]), (40, D["boom_z"]), ext=0)
    sv.cl((-3, az), (44, az), ext=0)
    sv.title((-35, 55), "VIEW FROM -Y  (1:1)", "vane and cups shown at 0 deg; rod fixed")
    sv.lines("THIN", [G.J0, (-40, G.J0[1])])
    sv.dim_ang(G.J0, (-30, G.J0[1]), along_pt(G.J0, G.HEAD_ROD_ANG, 30), (-28, -34))
    sv.dim((6, 0), (6, G.J0[1]), (14, 0), "V")
    sv.dim((0, az), (P["cup_r"], az), (0, 39.5), "H")
    sv.dim((D["cw_x"][0], D["boom_z"] + D["cw_r"]), (P["cup_r"], az - 9), (46, 0), "V", "<> (min 6)", tag="dim_cw_sweep")
    sv.dim((D["fin"][0], D["fin"][2]), (D["fin"][1], D["fin"][2]), (0, -9), "H")
    sv.dim((D["fin"][0], D["fin"][2]), (D["fin"][0], D["fin"][3]), (-114, 0), "V")
    sv.dim((D["fin"][0], D["fin"][2]), (0, -5), (0, -13), "H")
    sv.dim((0, 1.5), (D["cw_x"][1], 1.5), (0, -2.5), "H")
    balloon(L, sv.m(along_pt(G.J0, G.HEAD_ROD_ANG, 45, 4)), sv.m((-28, -60)), 13)
    balloon(L, sv.m(along_pt(G.J0, G.HEAD_ROD_ANG, 40, 0)), sv.m((-10, -55)), 14)
    balloon(L, sv.m((-88, 15)), sv.m((-88, 30)), 2)
    balloon(L, sv.m((P["cup_r"], az + 8.6)), sv.m((44, 40)), 3)
    # ---------- BOM ----------
    cols = [("Item", 10), ("Qty", 9), ("Description", 78), ("Material / spec", 55), ("Ref", 28)]
    rows = [
        [1, 1, "Body with rod socket, P-01", "ASA (or PETG), FDM", "TF-WS-003"],
        [2, 1, "Vane hub with booms, fin, counterweight, P-02", "ASA, FDM", "TF-WS-004"],
        [3, 1, "Cup hub with 3 arms and cups, P-03", "ASA, FDM", "TF-WS-005"],
        [4, 1, "Spindle tube %%c4 x %%c2.5 x 32.5", "1.4401 (316), pressed", "purchased"],
        [5, 1, "Pivot pin %%c2.5 x 5.0, cone tip", "hardened steel / ZrO2", "purchased"],
        [6, 1, "Cup jewel %%c3 x 1.5, cone recess", "sapphire", "purchased"],
        [7, 4, "Plain bearing sleeve 4 x 5.5 x 4", "iglidur (igus)", "purchased"],
        [8, 1, "Thrust washer 4.2 / 8 x 0.8", "iglidur (igus)", "purchased"],
        [9, 1, "Ring magnet 10 x 5 x 3, diametric", "NdFeB, Ni coated", "purchased"],
        [10, 1, "Speed magnet %%c2 x 2, radial", "NdFeB", "purchased"],
        [11, 1, "Hall switch DRV5032 on strip 0.4x2x3.2", "X2SON 1.1 x 1.4", "TF-WS-008"],
        [12, 1, "Sensor PCB %%c9.2 x 0.8 + TMAG5273", "FR4, SOT-23", "TF-WS-008"],
        [13, 1, "Mast rod 8 x 6", "carbon tube", "purchased"],
        [14, 1, "Cable 5-core %%c2.8", "3V3/GND/SDA/SCL/SPEED", "TF-WS-008"],
    ]
    L.text("TEXT", sh.P(230, 141), 3.5, "PARTS LIST - HEAD", 0, "L")
    table(L, sh.x0 + 230, sh.y0 + 137, cols, rows, h=2.0, rowh=5.0, header_h=5.0)


# =====================================================================
# Sheet 2: details 10:1
# =====================================================================
def sheet2(L):
    S = G.head_sections()
    sh = Sheet(L, 2, "Head details", "TF-WS-002", "10:1", NSHEETS)
    sh.frame(DATE)
    # (a) pivot and jewel
    w = box(-3.4, 27.4, 3.4, 33.7)
    v = View(L, sh, 70, -76, 10, win=w)
    v.region(S["cup_hub"], "OUTLINE", ("ANSI31", 0, 2.5))
    head_parts_raw(v, S)
    v.cl((0, 27.4), (0, 33.7), ext=4)
    v.title((0, 35.6), "DETAIL X  (10:1)", "(a) pivot pin and cup jewel")
    v.dim((-1.25, 29.9), (1.25, 29.9), (0, 27.0), "H", "%%c<>")
    v.dim((-1.5, 31.9), (1.5, 31.9), (0, 34.2), "H", "%%c<>")
    v.dim((1.5, 30.4), (1.5, 31.9), (3.1, 30), "V")
    v.dim((1.25, P["tube_top"]), (1.25, 29.9), (2.65, 0), "V", tag="dim_pin_proj")
    v.dim((-1.25, 29.9), (-1.25, 30.4), (-1.9, 0), "V", "<> axial", tag="dim_pin_jewel")
    v.dim((0.1, D["pin_tip"]), (0.9, 30.4), (2.0, 0), "V")
    v.dim_ang((0, 31.0), (-1.25, 29.9), (1.25, 29.9), (0, 28.4), "97%%d")
    leader_note(L, v.m((0.45, 30.7)), v.m((3.8, 29.0)), ["cone recess 0.6 deep,", "%%c1.8 = 113%%d incl."], h=2.2)
    leader_note(L, v.m((0.0, 31.0)), v.m((3.8, 32.6)), ["tip z 31.0 = recess apex"], h=2.2)
    # (c) DRV5032 vs speed magnet
    w = box(-3.0, 20.8, 5.6, 26.2)
    v = View(L, sh, 182, -12, 10, win=w)
    v.region(S["cup_hub"], "OUTLINE", ("ANSI31", 0, 2.5))
    head_parts_raw(v, S)
    v.cl((0, 20.8), (0, 26.2), ext=4)
    v.cl((-3.0, D["smag_z"]), (5.6, D["smag_z"]), ext=3)
    v.title((1.3, 28.2), "DETAIL Z  (10:1)", "(c) DRV5032 aligned with speed magnet, z 23.5")
    v.dim((0.25, 22.6), (D["smag_x"][0], 22.6), (0, 21.3), "H", "<> gap", tag="dim_drv_gap")
    v.dim((P["tube_od"] / 2, 25.6), (D["smag_x"][0], 25.6), (0, 25.9), "H", "<>")
    v.dim((D["smag_x"][0], 24.5), (D["smag_x"][1], 24.5), (0, 25.2), "H")
    v.dim((4.4, 22.5), (4.4, 24.5), (5.2, 0), "V", "%%c<>")
    # section C-C (z = 23.5), plan
    w = box(-3.2, -3.6, 6.6, 3.6)
    v = View(L, sh, 318, 200, 10, win=w)
    ring = lambda ro, ri: Point(0, 0).buffer(ro, 128).difference(Point(0, 0).buffer(ri, 128))
    hub = ring(6.0, D["bore_r"]).difference(box(D["smag_hole_x"][0], -1, D["smag_hole_x"][1], 1))
    v.region(hub, "OUTLINE", ("ANSI31", 0, 2.5))
    v.region(ring(2.0, 1.25), "OUTLINE", ("ANSI31", 90, 1.2))
    v.region(box(-0.55, -1.0, -0.15, 1.0), "ELECTRONICS", ("SOLID", 0, 1, "ELECTRONICS"))
    v.region(box(-0.15, -0.55, 0.25, 0.55), "ELECTRONICS")
    v.region(box(2.4, -1, 4.4, 1), "MAGNETS", ("ANSI37", 0, 1.2))
    v.cl((-3.2, 0), (6.6, 0), ext=2)
    v.cl((0, -3.6), (0, 3.6), ext=2)
    v.title((1.7, 5.4), "SECTION C-C  (10:1)", "plane z 23.5, viewed from +Z, +X to the right = forward")
    # cutting plane C-C on detail Z (horizontal through z 23.5)
    vz = View(L, sh, 182, -12, 10)
    for xx in (-3.6, 6.2):
        q = vz.m((xx, D["smag_z"]))
        L.pline("OUTLINE", [(q[0] - 3, q[1]), (q[0] + 3, q[1])])
        L.pline("THIN", [(q[0], q[1] + 3.8), (q[0], q[1] + 8)])           # arrow points -Z (view from +Z)
        L.hatch("THIN", [[(q[0], q[1] + 0.8), (q[0] - 1, q[1] + 3.8), (q[0] + 1, q[1] + 3.8)]], "SOLID")
        L.text("TEXT", (q[0] + 1.5, q[1] + 5.0), 5, "C")
    leader_note(L, v.m((0.05, 0.4)), v.m((-1.0, 3.0)), ["DRV5032 faces +X"], right=False)
    leader_note(L, v.m((3.6, 0.6)), v.m((4.8, 2.8)), ["magnet N-S along X"])
    # (b) ring magnet -> TMAG5273 stack
    w = box(-6.6, -7.2, 6.6, 5.4)
    v = View(L, sh, 98, 120, 10, win=w)
    v.region(S["body"], "OUTLINE", ("ANSI31", 0, 2.5))
    v.region(S["vane"], "OUTLINE", None)
    v.region(S["vane_hub"], None, ("ANSI31", 90, 2.5), brk=False)
    head_parts_raw(v, S)
    v.cl((0, -7.2), (0, 5.4), ext=4)
    hz = D["ring_z0"] - 6.2
    v.lines("THIN", [(-2.2, hz), (2.2, hz)], lt="ISO05W100")
    leader_note(L, v.m((-1.0, hz)), v.m((-3.5, -9.0)), ["Hall element plane z -4.9 (approx. mid-package)"])
    v.title((4.5, 6.6), "DETAIL Y  (10:1)", "(b) ring magnet to TMAG5273 air gap")
    v.dim((0.6, hz), (0.6, D["ring_z0"]), (5.6, 0), "V", "<> air gap", tag="dim_airgap")
    v.dim((5, P["washer_t"]), (5, D["ring_z0"]), (7.4, 0), "V")
    v.dim((4.6, D["pcb_top"] + D["tmag_h"]), (4.6, P["cavity_top"]), (7.4, 0), "V", "<>", tag="dim_tmag_cap")
    v.dim((-4.6, D["pcb_bot"]), (4.6, D["pcb_bot"]), (0, -6.9), "H", "%%c<>")
    v.dim((-4.8, -6.8), (-4.6, -6.8), (-5.6, -7.6), "H", "<>")
    v.dim((-5, 4.3), (5, 4.3), (0, 5.0), "H", "%%c<>")
    v.dim((-1.45, D["pcb_top"]), (-1.45, D["pcb_top"] + D["tmag_h"]), (-3.0, 0), "V")
    v.dim((-6, 0), (-6, P["cavity_top"]), (-6.4, 0), "V")
    # notes
    notes = ["NOTES",
             "1  Air gap 6.2 = ring magnet underside (z 1.3) to Hall element (z -4.9).",
             "   Element height assumed at mid-package of SOT-23 (1.45/2 above PCB).",
             "2  TMAG5273 top to cap underside 0.2: static stack, below 0.25 limit -",
             "   locate disc PCB on a printed step, see open points.",
             "3  Pin cone 97 deg incl. is sharper than the 113 deg jewel recess:",
             "   contact at the apex only. Pin shoulder to jewel 0.5 axial.",
             "4  Speed magnet pocket opens into the %%c4.6 bore (r 2.2 < 2.3):",
             "   fix the magnet with epoxy, radial gap to tube 0.4.",
             "5  Section C-C: DRV5032 sensing face +X; one pulse per revolution.",
             "6  Details X, Y, Z are marked on section A-A, sheet 1."]
    for i, s in enumerate(notes):
        L.text("TEXT", sh.P(232, 152 - i * 5.0), 2.5 if i == 0 else 2.2, s)


# =====================================================================
# Sheet 3: P-01 body (5:1)
# =====================================================================
def ps(d, big=False):
    """print size for FDM holes: +0.2 up to 6 mm, +0.15 above"""
    return d + (0.15 if d > 6 else 0.2)


def sheet3(L):
    S = G.head_sections()
    sh = Sheet(L, 3, "P-01 Body", "TF-WS-003", "5:1", NSHEETS)
    sh.frame(DATE, extra="ASA / PETG")
    v = View(L, sh, 150, 245, 5)
    v.region(S["body"], "OUTLINE", H_BODY, win=None, tag="p01")
    v.cl((0, -36), (0, 1.5), ext=4)
    v.cl(G.J0, along_pt(G.J0, G.HEAD_ROD_ANG, 24), ext=4)
    v.title((-8, 6.5), "SECTION A-A  (5:1)")
    R = 6.0
    # verticals right
    v.dim((R, 0), (R, P["body_bot"]), (10.5, 0), "V")
    v.dim((R, 0), (R, P["cavity_top"]), (8.0, 0), "V")
    v.dim((4.8, D["cav_bot"]), (4.8, P["body_bot"]), (8.0, 0), "V")
    v.dim((-2, 0), (-2, P["tube_bot"]), (-8.5, 0), "V", "<> tube seat")
    v.dim((R, 0), (R, G.J0[1]), (13.0, 0), "V")
    v.dim((-R, P["body_bot"] + 4), (R, P["body_bot"] + 4), (0, -37.8), "H", "%%c<>")
    v.dim((-4.8, -14), (4.8, -14), (0, -14), "H", "%%c<>\\P(print %%c9.80)")
    v.dim((-2, -1.0), (2, -1.0), (0, 2.8), "H", "%%c<> press fit\\P(print %%c3.95, check)")
    v.dim((2.3, -4.5), (3.5, -4.5), (0, -6.6), "H", "%%c<>\\P(print %%c1.40)")
    v.dim((0, -2.6), (2.9, -2.6), (0, -9.6), "H")
    v.dim((0, -2.6), (0.3, -2.6), (0, -2.6), "H")
    # socket
    a = G.HEAD_ROD_ANG
    pA, pB = along_pt(G.J0, a, 22, -5.5), along_pt(G.J0, a, 22, 5.5)
    v.dim(pA, pB, along_pt(G.J0, a, 25.5, 0), "A", "%%c<>")
    v.dim(along_pt(G.J0, a, 14, -4.05), along_pt(G.J0, a, 14, 4.05), along_pt(G.J0, a, 14, 0), "A", "%%c<>\\P(print %%c8.25)")
    v.dim(along_pt(G.J0, a, 2, -3), along_pt(G.J0, a, 2, 3), along_pt(G.J0, a, 2, 0), "A", "%%c<>\\P(print %%c6.20)")
    v.dim(along_pt(G.J0, a, 0, 5.5), along_pt(G.J0, a, 22, 5.5), along_pt(G.J0, a, 11, 9.0), "A")
    v.dim(along_pt(G.J0, a, 0, -5.5), along_pt(G.J0, a, 4, -5.5), along_pt(G.J0, a, 2, -8.0), "A", "<> (bore start)")
    v.lines("THIN", [G.J0, (-14, G.J0[1])])
    v.dim_ang(G.J0, (-12, G.J0[1]), along_pt(G.J0, a, 12), (-11.5, -29.5))
    # top view 5:1
    t = View(L, sh, 352, 232, 5)
    t.circle("OUTLINE", (0, 0), 6.0, var="c_top")
    t.circle("OUTLINE", (0, 0), 2.0)
    t.circle("HIDDEN", (2.9, 0), 0.6)
    t.lines("HIDDEN", [(0.3, -0.6), (3.3, -0.6), (3.3, 0.6), (0.3, 0.6)], closed=True)
    xs = -math.sqrt(36 - 5.5 ** 2); xe = -22 * math.cos(math.radians(30))
    t.lines("OUTLINE", [(xs, -5.5), (xe, -5.5)]); t.lines("OUTLINE", [(xs, 5.5), (xe, 5.5)])
    t.lines("OUTLINE", [(xe - 2.75 * math.cos(math.radians(q)), 5.5 * math.sin(math.radians(q))) for q in range(-90, 91, 6)])
    t.lines("HIDDEN", [(xe + 2.75 * math.cos(math.radians(q)), 5.5 * math.sin(math.radians(q))) for q in range(-90, 91, 6)])
    t.cl((-8, 0), (8, 0), ext=3); t.cl((0, -8), (0, 8), ext=3)
    t.title((-6, 9.5), "VIEW FROM +Z  (5:1)")
    t.text((-6, -9.8), "+X forward (right), socket aft", h=2.5, just="C")
    L.dim_rad("S5", "c_top", t.m((4.24, 4.24)), t.m((8.5, 8.5)), dia=True)
    # notes
    notes = ["NOTES",
             "1  Material ASA (UV) or PETG, 100 % infill in the cap (z -4 to 0).",
             "2  Print cap face down; support under socket only.",
             "3  Hole sizes: nominal = functional size; 'print' = CAD size for FDM",
             "   (+0.2 up to %%c6, +0.15 above). Check with pin gauges.",
             "4  Tube seat %%c4: press fit - print %%c3.95, ream / press tube with",
             "   Loctite 638 if loose. Depth 3.5, 0.5 floor above the TMAG5273.",
             "5  Wire channel %%c1.2 at x 2.9 + slot 1.2 x 1.2 at z -2.6 (to tube slot).",
             "   Web to tube seat only 0.3 - see open points.",
             "6  Rod bore %%c8.10 x 18 from s = 4 (model.py; spec text 8.05), epoxy.",
             "7  Cavity %%c9.6: disc PCB %%c9.2 top at z -5.65 (no locating step in rev A).",
             "8  Unspecified edges: break 0.2. Tolerances ISO 2768-m."]
    for i, s in enumerate(notes):
        L.text("TEXT", sh.P(232, 180 - i * 5.0), 2.5 if i == 0 else 2.2, s)


# =====================================================================
# Sheet 4: P-02 vane hub, boom and fin
# =====================================================================
def balance():
    rho = 1.07e-3  # ASA g/mm^3 (PETG 1.27e-3)
    out = {}
    for name, rho in (("ASA", 1.07e-3), ("PETG", 1.27e-3)):
        boom_v = math.pi * 1.5 ** 2 * (108 - 6)
        fin_v = 42 * 30 * 1.2
        tail = boom_v * rho * (-(108 + 6) / 2) + fin_v * rho * (-88)
        cwb_v = math.pi * 1.5 ** 2 * (26 - 6)
        cw_v = math.pi * 4.5 ** 2 * 12
        fwd_printed = cwb_v * rho * 16 + cw_v * rho * 32
        need = (-tail - cwb_v * rho * 16) / 32          # cw mass for balance (g)
        out[name] = dict(tail=tail, fwd=fwd_printed, cw_printed=cw_v * rho, need=need)
    out["brass_cw"] = math.pi * 4.5 ** 2 * 12 * 8.5e-3
    return out


def sheet4(L):
    S = G.head_sections()
    sh = Sheet(L, 4, "P-02 Vane hub, boom and fin", "TF-WS-004", "5:1, 1:1", NSHEETS)
    sh.frame(DATE, extra="ASA / PETG")
    w = box(-11, 0.2, 11, 15.6)
    v = View(L, sh, 92, 163, 5, win=w)
    v.region(S["vane"], "OUTLINE", None, tag="p02")
    v.region(S["vane_hub"], None, H_VANE, brk=False)
    v.cl((0, 0.2), (0, 15.6), ext=5)
    v.cl((-11, 6), (11, 6), ext=0)
    v.title((0, 21.6), "SECTION A-A  (5:1)", "hub, booms broken")
    z0 = P["washer_t"]
    v.dim((-6, z0), (6, z0), (0, -1.5), "H", "%%c<>")
    v.dim((-5, D["ring_z1"]), (5, D["ring_z1"]), (0, 17.0), "H", "%%c<>\\P(print %%c10.15)")
    v.dim((-2.3, 9.9), (2.3, 9.9), (0, 9.9), "H", "%%c<>\\P(print %%c4.80)")
    v.dim((-2.75, 15), (2.75, 15), (0, 15.2), "H", "%%c<> H7\\P(print %%c5.65)")
    v.dim((6, z0), (6, P["vane_hub_top"]), (12.5, 0), "V")
    v.dim((5, z0), (5, D["ring_z0"]), (8.4, 0), "V", "<> floor")
    v.dim((5, D["ring_z0"]), (5, D["ring_z1"]), (10.4, 0), "V")
    v.dim((-2.75, D["vs1"]), (-2.75, D["vs1"] + 4), (-8.4, 0), "V")
    v.dim((-2.75, D["vs2"]), (-2.75, D["vs2"] + 4), (-8.4, 0), "V")
    v.dim((-2.75, z0), (-2.75, D["vs1"]), (-10.4, 0), "V")
    v.dim((-6, z0), (-6, D["boom_z"]), (-12.4, 0), "V", "<> boom axis")
    # side view 1:1 (exterior)
    s1 = View(L, sh, 155, 106, 1)
    s1.region(G.head_exterior()["vane"], "OUTLINE", None, win=None)
    s1.lines("HIDDEN", [(-2.3, z0), (-2.3, 15)]); s1.lines("HIDDEN", [(2.3, z0), (2.3, 15)])
    s1.cl((0, -2), (0, 18), ext=0); s1.cl((-112, 6), (40, 6), ext=0)
    s1.title((-35, 42), "VIEW FROM -Y  (1:1)")
    s1.dim((D["fin"][0], 25), (D["fin"][1], 25), (0, 28), "H")
    s1.dim((D["fin"][0], -5), (0, -5), (0, -9), "H")
    s1.dim((D["fin"][0], -5), (D["fin"][0], 25), (-114, 0), "V")
    s1.dim((-108, 4.5), (-108, 7.5), (-104, 0), "V", "%%c<>")
    s1.dim((26, 10.5), (38, 10.5), (0, 13.5), "H")
    s1.dim((0, 10.5), (38, 10.5), (0, 17.5), "H")
    s1.dim((38, 1.5), (38, 10.5), (42, 0), "V", "%%c<>")
    s1.dim((-88, 25), (0, 25), (0, 31.5), "H", "<> (fin centre)")
    # top view 1:1 (first angle: below the front view)
    t1 = View(L, sh, 155, 66, 1)
    t1.circle("OUTLINE", (0, 0), 6.0); t1.circle("HIDDEN", (0, 0), 2.3)
    t1.lines("OUTLINE", [(-108, -1.5), (-5.8, -1.5)]); t1.lines("OUTLINE", [(-108, 1.5), (-5.8, 1.5)])
    t1.lines("OUTLINE", [(-108, -1.5), (-108, 1.5)])
    t1.lines("OUTLINE", [(-109, -0.6), (-67, -0.6), (-67, 0.6), (-109, 0.6)], closed=True)
    t1.lines("OUTLINE", [(5.8, -1.5), (26, -1.5)]); t1.lines("OUTLINE", [(5.8, 1.5), (26, 1.5)])
    t1.lines("OUTLINE", [(26, -4.5), (38, -4.5), (38, 4.5), (26, 4.5)], closed=True)
    t1.cl((-112, 0), (40, 0), ext=0); t1.cl((0, -8), (0, 8), ext=0)
    t1.title((-35, 12), "VIEW FROM +Z  (1:1)")
    t1.dim((-90, -0.6), (-90, 0.6), (-96, 0), "V", "<> fin")
    b = balance()
    notes = ["NOTES",
             "1  One printed part: hub, %%c3 tail boom, fin 42 x 30 x 1.2, %%c3 counter-",
             "   weight boom and %%c9 x 12 counterweight (as model.py).",
             "2  Magnet pocket %%c10 x 3 closed (0.5 floor/roof): PAUSE print at",
             "   z 4.3 (3.5 above hub face), insert ring magnet 10x5x3 diametric,",
             "   magnetisation along +X at assembly 0 deg, then resume.",
             "3  Sleeve pockets %%c5.5 H7 (+0.012/0) per igus press-fit guidance.",
             "   After pressing the sleeve ID closes to approx. E10 on %%c4 -",
             "   check running fit on the tube with a %%c4.00 pin.",
             "   Lower pocket (z 4.8-8.8) is enclosed: no press-in path! see open pts.",
             "4  Print hub axis vertical; fin needs support below z 0.8 (5.8 mm).",
             f"5  Balance about Z (solid ASA): tail moment {-b['ASA']['tail']:.0f} g.mm vs. printed",
             f"   counterweight {b['ASA']['fwd']:.0f} g.mm -> UNBALANCED. Need {b['ASA']['need']:.1f} g at x 32:",
             f"   brass %%c9 x 12 = {b['brass_cw']:.1f} g (proposed, see open points).",
             "6  Clearance bore %%c4.6 to tube %%c4: 0.30 radial."]
    for i, s in enumerate(notes):
        L.text("TEXT", sh.P(232, 272 - i * 5.0), 2.5 if i == 0 else 2.2, s)


# =====================================================================
# Sheet 5: P-03 cup hub
# =====================================================================
def sheet5(L):
    S = G.head_sections()
    sh = Sheet(L, 5, "P-03 Cup hub, arms and cups", "TF-WS-005", "5:1, 2:1, 1:1", NSHEETS)
    sh.frame(DATE, extra="ASA / PETG")
    w = box(-9.5, 15.4, 12.5, 34.0)
    v = View(L, sh, 100, 78, 5, win=w)
    v.region(S["cup"], "OUTLINE", None, tag="p03")
    v.region(S["cup_hub"], None, H_CUP, brk=False)
    v.cl((0, 15.4), (0, 34), ext=5); v.cl((5, 26), (12.5, 26), ext=0); v.cl((2, 23.5), (6.5, 23.5), ext=0)
    v.title((1.5, 39.4), "SECTION A-A  (5:1)", "arm at 0 deg broken")
    cb, ct = P["cup_hub_bot"], P["cup_hub_top"]
    v.dim((-6, ct), (6, ct), (0, 36.8), "H", "%%c<>")
    v.dim((-2.3, 22), (2.3, 22), (0, 22), "H", "%%c<>\\P(print %%c4.80)")
    v.dim((-1.5, 31.9), (1.5, 31.9), (0, 34.6), "H", "%%c<> H7\\P(print %%c3.10, press)")
    v.dim((-2.75, cb + 1), (2.75, cb + 1), (0, 14.4), "H", "%%c<> H7\\P(print %%c5.65)")
    v.dim((-6, cb), (-6, ct), (-10.6, 0), "V")
    v.dim((-6, cb), (-2.75, D["cs1"]), (-8.0, 0), "V")
    v.dim((-2.75, D["cs1"]), (-2.75, D["cs1"] + 4), (-8.0, 0), "V")
    v.dim((-2.75, D["cs2"]), (-2.75, D["cs2"] + 4), (-8.0, 0), "V")
    v.dim((-1.5, 30.4), (-1.5, 31.9), (-8.0, 0), "V")
    v.dim((-6, cb), (-1.5, 30.4), (-13.0, 0), "V")
    v.dim((6, cb), (6, 26), (9.0, 0), "V")
    v.dim((6, cb), (6, D["smag_z"]), (11.4, 0), "V")
    v.dim((2.2, 21.8), (4.4, 21.8), (0, 21.0), "H", "<>")
    v.dim((5, 27.25), (5, 24.75), (8.0, 0), "V", "%%c<>")
    # plan view 1:1
    pv = View(L, sh, 320, 200, 1)
    pv.circle("OUTLINE", (0, 0), 6.0); pv.circle("HIDDEN", (0, 0), 2.3)
    for k in range(3):
        a = math.radians(120 * k)
        cx, cy, o = G.cup_projection(k)
        u = (math.cos(a), math.sin(a)); n = (-u[1], u[0])
        for sgn in (-1, 1):
            p0 = (u[0] * 5.9 + n[0] * 1.25 * sgn, u[1] * 5.9 + n[1] * 1.25 * sgn)
            p1 = (u[0] * (34 - 8.95) + n[0] * 1.25 * sgn, u[1] * (34 - 8.95) + n[1] * 1.25 * sgn)
            pv.lines("OUTLINE", [p0, p1])
        # cup: closed half (opposite to o) + rim line; wall shown hidden
        ang_o = math.degrees(math.atan2(o[1], o[0]))
        pv.arc("OUTLINE", (cx, cy), 9.0, ang_o + 90, ang_o + 270)
        pv.arc("HIDDEN", (cx, cy), 8.2, ang_o + 90, ang_o + 270)
        r0 = (cx - o[1] * 9, cy + o[0] * 9); r1 = (cx + o[1] * 9, cy - o[0] * 9)
        pv.lines("OUTLINE", [r0, r1])
        pv.cl((0, 0), (cx * 1.32, cy * 1.32), ext=0)
    pv.circle("THIN", (0, 0), 34.0, lt="ISO04W100")
    pv.title((0, 50), "VIEW FROM +Z  (1:1)", "rotation CCW from above (cups open clockwise side)")
    pv.dim((0, 0), (34 * math.cos(math.radians(120)), 34 * math.sin(math.radians(120))), (-30, 30), "A", "R<>")
    pv.dim((25, -9), (43, -9), (0, -14), "H")
    pv.dim_ang((0, 0), (30, 0), (30 * math.cos(math.radians(120)), 30 * math.sin(math.radians(120))), (12, 14))
    # cup section 2:1 (plane through cup centre, normal = arm direction)
    cv = View(L, sh, 105, 62, 2)
    shell = Point(0, 0).buffer(9, 128).difference(Point(0, 0).buffer(8.2, 128)).intersection(box(-10, -10, 0, 10))
    cv.region(shell, "OUTLINE", ("ANSI31", 0, 1.2), win=None)
    cv.lines("OUTLINE", [(-8.2, -1.25), (0, -1.25)]); cv.lines("OUTLINE", [(-8.2, 1.25), (0, 1.25)])
    cv.cl((-11, 0), (2, 0), ext=0); cv.cl((0, -10), (0, 10), ext=0)
    cv.title((-4, 13.5), "CUP SECTION D-D  (2:1)", "opening tangential")
    cv.dim((0, 9), (0, -9), (4, 0), "V", "S%%c<>")
    cv.dim((-9, -10.5), (-8.2, -10.5), (-12, -10.5), "H")
    notes = ["NOTES",
             "1  One printed part: hub %%c12, 3 arms %%c2.5 r 5..34 at 0/120/240 deg,",
             "   hemispherical cups S%%c18 wall 0.8, opening tangential (-Y at 0 deg).",
             "2  Jewel pocket %%c3 H7 x 1.5: press jewel in from below through the",
             "   %%c4.6 bore, cone recess down. Cover 1.5 above jewel.",
             "3  Sleeve pockets %%c5.5 H7 (igus press fit); sleeve ID closes after",
             "   pressing - check on %%c4 tube. BOTH pockets enclosed by %%c4.6 bore:",
             "   no press-in path, see open points.",
             "4  Speed magnet %%c2 x 2 in radial hole %%c2, r 2.2..4.4, z 23.5 on +X;",
             "   epoxy. Hole meets upper sleeve pocket at z 24.5 (0 web).",
             "5  Print hub axis vertical; cups need support; check cup hub balance.",
             "6  Cup hub rests on pivot tip (z 31.0); no axial retention upward."]
    for i, s in enumerate(notes):
        L.text("TEXT", sh.P(232, 140 - i * 5.0), 2.5 if i == 0 else 2.2, s)


# =====================================================================
# Sheet 6: P-04 base housing, P-05 lid (1:1)
# =====================================================================
def rrect(v, lay, x0, y0, x1, y1, r, var=None):
    v.lines(lay, [(x0 + r, y0), (x1 - r, y0)]); v.lines(lay, [(x1, y0 + r), (x1, y1 - r)])
    v.lines(lay, [(x1 - r, y1), (x0 + r, y1)]); v.lines(lay, [(x0, y1 - r), (x0, y0 + r)])
    v.arc(lay, (x1 - r, y0 + r), r, 270, 360, var=var); v.arc(lay, (x1 - r, y1 - r), r, 0, 90)
    v.arc(lay, (x0 + r, y1 - r), r, 90, 180); v.arc(lay, (x0 + r, y0 + r), r, 180, 270)


def base_plan(v, housing_only=False):
    BL, BW, w = G.BL, G.BW, G.BWALL
    rrect(v, "OUTLINE", -BL / 2, -BW / 2, BL / 2, BW / 2, G.BR, var="c_r4")
    v.lines("OUTLINE", [(-BL / 2 + w, -BW / 2 + w), (BL / 2 - w, -BW / 2 + w), (BL / 2 - w, BW / 2 - w),
                        (-BL / 2 + w, BW / 2 - w)], closed=True)
    # socket boss (cylinder 30 deg up) in plan
    x0 = BL / 2; xe = G.B_SP[0] + 26 * math.cos(math.radians(30))
    v.lines("OUTLINE", [(x0, -5.5), (xe, -5.5)]); v.lines("OUTLINE", [(x0, 5.5), (xe, 5.5)])
    v.lines("OUTLINE", [(xe - 2.75 * math.cos(math.radians(t)) * 0 + 2.75 * math.cos(math.radians(t)), 5.5 * math.sin(math.radians(t)))
                        for t in range(-90, 91, 6)])
    v.lines("OUTLINE", [(xe + 2.75 * math.cos(math.radians(t)) * -1, 5.5 * math.sin(math.radians(t))) for t in range(-90, 91, 6)])
    v.lines("HIDDEN", [(G.B_SP[0], -3), (x0 + 6, -3)]); v.lines("HIDDEN", [(G.B_SP[0], 3), (x0 + 6, 3)])
    # vent through -Y wall
    vx = G.VENT["x"]
    v.lines("HIDDEN", [(vx - 3, -BW / 2), (vx - 3, -BW / 2 + w)]); v.lines("HIDDEN", [(vx + 3, -BW / 2), (vx + 3, -BW / 2 + w)])
    # standoffs + cradle (printed with the housing)
    for q in G.STANDOFFS:
        v.circle("OUTLINE", q, 1.8)
    v.lines("OUTLINE", [(-31, 0), (-4, 0), (-4, 16), (-31, 16)], closed=True)
    v.lines("HIDDEN", [(-31, 8 - 6.56), (-4, 8 - 6.56)]); v.lines("HIDDEN", [(-31, 8 + 6.56), (-4, 8 + 6.56)])


def base_front_exterior(v):
    BL, BH = G.BL, G.BH
    v.region(unary_union([rect(-BL / 2, BL / 2, 0, BH), along(G.B_SP, 30, 0, 26, 5.5)]), "OUTLINE", None, win=None)
    v.circle("OUTLINE", (G.VENT["x"], G.VENT["z"]), G.VENT["r"], var="c_vent")
    v.cl((G.VENT["x"] - 5, G.VENT["z"]), (G.VENT["x"] + 5, G.VENT["z"])); v.cl((G.VENT["x"], G.VENT["z"] - 5), (G.VENT["x"], G.VENT["z"] + 5))
    v.cl(G.B_SP, along_pt(G.B_SP, 30, 30), ext=2)


def sheet6(L):
    SB = G.base_section_y0()
    sh = Sheet(L, 6, "P-04 Base housing, P-05 lid", "TF-WS-006", "1:1", NSHEETS)
    sh.frame(DATE, extra="ASA / PETG")
    fv = View(L, sh, 75, 212, 1)
    base_front_exterior(fv)
    fv.title((0, 50), "P-04 VIEW FROM -Y")
    fv.dim((-35, 0), (35, 0), (0, -6), "H")
    fv.dim((-35, 0), (-35, 26), (-40, 0), "V")
    fv.dim((-35, 8), (-5, 8), (0, -11.5), "H", "<> (vent)")
    fv.dim((-5, 0), (-5, 8), (-14, 0), "V")
    L.dim_rad("S1", "c_vent", fv.m((-5 + 2.12, 8 + 2.12)), fv.m((5, 19)), dia=True, text="<> (print %%c6.15)")
    bv = View(L, sh, 210, 212, 1)
    bv.region(SB["housing"], "OUTLINE", H_HOUSING, win=None, tag="p04_bb")
    bv.cl(G.B_SP, along_pt(G.B_SP, 30, 30), ext=2)
    bv.title((0, 50), "P-04 SECTION B-B")
    bv.dim((32, 0), (32, 11), (40, -3), "V")
    bv.dim((-35, 11), (32, 11), (0, 33), "H", "<> (socket start)")
    bv.lines("THIN", [G.B_SP, (55, 11)])
    bv.dim_ang(G.B_SP, (50, 11), along_pt(G.B_SP, 30, 18), (52, 17))
    a0 = along_pt(G.B_SP, 30, 4)
    bv.dim(along_pt(a0, 30, 12, -4.05), along_pt(a0, 30, 12, 4.05), along_pt(a0, 30, 12, 0), "A", "%%c<>\\P(print %%c8.25)")
    bv.dim(along_pt(G.B_SP, 30, 22, -5.5), along_pt(G.B_SP, 30, 22, 5.5), along_pt(G.B_SP, 30, 26, 0), "A", "%%c<>")
    bv.dim((-33, 2), (-33, 0), (-40, 0), "V")
    bv.dim((-35, 20), (-33, 20), (-30, 20), "H")
    pv = View(L, sh, 75, 140, 1)
    base_plan(pv)
    pv.cl((-38, 0), (60, 0), ext=0)
    pv.title((10, 37), "P-04 VIEW FROM +Z", "lid removed")
    pv.dim((-35, 22), (35, 22), (0, 26), "H")
    pv.dim((35, -22), (35, 22), (62, 0), "V")
    L.dim_rad("S1", "c_r4", pv.m((35 - 4 + 2.83, -22 + 4 - 2.83)), pv.m((44, -30)))
    pv.dim((-6, -17), (26, -17), (0, -27), "H")
    pv.dim((26, -17), (26, -3), (30, 0), "V")
    pv.dim((-35, -17), (-6, -17), (0, -31.5), "H")
    pv.dim((-31, 16), (-4, 16), (0, 20), "H", "<> cradle")
    leader_note(L, pv.m((-6, -18.8)), pv.m((-24, -37)), ["4x standoff %%c3.6 x 4 (z 2..6)"])
    # lid
    lv = View(L, sh, 210, 140, 1)
    rrect(lv, "OUTLINE", -35, -22, 35, 22, 4)
    lv.lines("THIN", [(-32, -19), (32, -19), (32, 19), (-32, 19)], closed=True, lt="ISO05W100")
    lv.title((0, 37), "P-05 LID  (1:1)", "solar cells 64 x 38 x 0.6 on top (phantom)")
    lv.dim((-35, -22), (35, -22), (0, -27), "H")
    lv.dim((-32, 19), (32, 19), (0, 24.5), "H", "<> cells")
    ls = View(L, sh, 210, 92, 2)
    ls.region(rect(-12, 0, 0, 1.6), "OUTLINE", H_LID, win=box(-12, -1, 0, 3))
    ls.region(rect(-12, -3, 1.6, 2.2), "ELECTRONICS", ("SOLID", 0, 1, "ELECTRONICS"), win=box(-12, -1, 0, 3))
    ls.title((-6, 6.5), "LID EDGE  (2:1)")
    ls.dim((0, 0), (0, 1.6), (3, 0), "V")
    notes = ["NOTES",
             "1  Housing 70 x 44 x 26, wall 2, R4 vertical edges; floor 2.",
             "   Cradle 27 x 16 x 3 (groove R7.35, axis z 9.6) and 4 standoffs",
             "   %%c3.6 x 4 printed with the housing.",
             "2  Rod socket %%c11 from (32, 0, 11), 30 deg up/forward; rod bore",
             "   %%c8.10 from s = 4 (model.py; spec text 8.05), passage %%c6 from s = -8.",
             "3  Vent %%c6 in -Y wall at x -5, z 8: ePTFE adhesive vent inside.",
             "4  Lid 1.6 on top (z 26..27.6), sealing method open (see open points).",
             "5  FDM hole print sizes in brackets.",
             "6  Solar cells overhang nothing: 3 mm margin all round."]
    for i, s in enumerate(notes):
        L.text("TEXT", sh.P(282, 272 - i * 5.0), 2.5 if i == 0 else 2.2, s)


# =====================================================================
# Sheet 7: base assembly 2:1
# =====================================================================
def sheet7(L):
    SB = G.base_section_y0()
    sh = Sheet(L, 7, "Base assembly", "TF-WS-007", "2:1", NSHEETS)
    sh.frame(DATE)
    w = box(-45.5, -3.4, 55.5, 38)
    bv = View(L, sh, 113, 192, 2, win=w)
    bv.region(SB["housing"], "OUTLINE", H_HOUSING, tag="bb_housing")
    bv.region(SB["lid"], "OUTLINE", H_LID)
    bv.insert("ELECTRONICS", "SOLAR_FLEX_64x38x0.6_SEC", (0, G.BH + G.LID_T))
    bv.region(SB["rod"], "OUTLINE", ("ANSI31", 0, 1.0))
    bv.region(SB["plate"], "OUTLINE", ("ANSI31", 90, 2.5))
    bv.region(G.base_cradle_xz(), "OUTLINE", None)
    bv.insert("ELECTRONICS", "CELL_LIFEPO4_14250", ((G.CELL["x0"] + G.CELL["x1"]) / 2, G.CELL["z"]), tag="bb_cell")
    bv.cl(G.B_SP, along_pt(G.B_SP, 30, 40), ext=2)
    bv.title((6, 44.5), "SECTION B-B  (2:1)", "viewed toward +Y: cell and cradle behind the plane; PCB (y < 0) removed, see plan")
    bv.dim((-35, 0), (-35, 26), (-40, 0), "V")
    bv.dim((-35, 26), (-35, 28.2), (-40, 0), "V")
    bv.dim((45, -3), (45, 0), (49, 0), "V")
    bv.dim((32, 0), (32, 11), (41, -3), "V")
    bv.lines("THIN", [G.B_SP, (53, 11)])
    bv.dim_ang(G.B_SP, (50, 11), along_pt(G.B_SP, 30, 20), (51.5, 16))
    bv.dim((-5, 9.6), (0, 0), (1.5, 0), "V", "<> cell axis")
    # plan, lid removed
    pv = View(L, sh, 113, 72, 2, win=box(-45.5, -26, 55.5, 26))
    base_plan(pv)
    pl = Polygon([(-45, -25), (45, -25), (45, 25), (-45, 25)])
    pv.region(pl.difference(box(-35, -22, 35, 22)), "OUTLINE", None, brk=False)
    pv.insert("ELECTRONICS", "CELL_LIFEPO4_14250", ((G.CELL["x0"] + G.CELL["x1"]) / 2, G.CELL["y"]), tag="pl_cell")
    pv.insert("ELECTRONICS", "PCB_MAIN_36x18x1", (G.PCB["cx"], G.PCB["cy"]), tag="pl_pcb")
    pv.insert("ELECTRONICS", "MOD_E73_NRF52840", (17, -10), tag="pl_e73")
    for nm in ("BQ25570", "LSM6DSO", "BME280"):
        cx, cy = G.COMP[nm][:2]
        pv.insert("ELECTRONICS", "IC_" + nm, (cx, cy), tag="pl_" + nm)
    pv.insert("ELECTRONICS", "VENT_EPTFE_10", (G.VENT["x"], -G.BW / 2 + G.BWALL))
    # rod stub in plan (y +-4), broken at window
    x0 = G.B_SP[0] + 4 * math.cos(math.radians(30))
    pv.region(rect(x0, 89, -4, 4), "OUTLINE", None)
    # cutting plane B-B
    for xx in (-43.5, 52.5):                       # viewing direction +Y = up the page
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
    # balloons
    bl = [(1, pv.m((-34, 10)), pv.m((-44, 14))), (3, pv.m((-17, 12)), pv.m((-20, 22))),
          (4, pv.m((-10, -14)), pv.m((-38, -14))), (5, pv.m((14, -3)), pv.m((14, 21))),
          (6, pv.m((2, -13)), pv.m((-20, -30))), (7, pv.m((2, -6)), pv.m((-6, 21))),
          (8, pv.m((-5, -16.5)), pv.m((-30, -30))), (9, pv.m((-5, -20)), pv.m((-44, -21))),
          (11, pv.m((40, -2)), pv.m((50, -15))), (12, pv.m((40, -24)), pv.m((51, -24))),
          (2, bv.m((10, 26.8)), bv.m((10, 35))), (10, bv.m((-20, 27.9)), bv.m((-26, 36)))]
    for n, t, a in bl:
        balloon(L, t, a, n)
    cols = [("Item", 10), ("Qty", 9), ("Description", 80), ("Material / spec", 53), ("Ref", 28)]
    rows = [[1, 1, "Base housing with cradle + standoffs, P-04", "ASA, FDM", "TF-WS-006"],
            [2, 1, "Lid, P-05", "ASA, FDM", "TF-WS-006"],
            [3, 1, "LiFePO4 cell 14250 (%%c14.5 x 25)", "3.2 V", "purchased"],
            [4, 1, "Main PCB 36 x 18 x 1", "FR4", "TF-WS-008"],
            [5, 1, "Radio module E73 (nRF52840)", "18 x 13 x 2.2", "purchased"],
            [6, 1, "Energy harvester BQ25570", "QFN 3.5 x 3.5", "purchased"],
            [7, 1, "IMU LSM6DSO", "LGA 2.5 x 3", "purchased"],
            [8, 1, "Env. sensor BME280", "LGA 2.5 x 2.5", "purchased"],
            [9, 1, "ePTFE adhesive vent", "%%c10, IP67", "purchased"],
            [10, 1, "Flexible solar cells 64 x 38 x 0.6", "bonded to lid", "purchased"],
            [11, 1, "Mast rod 8 x 6 (same as head item 13)", "carbon tube", "purchased"],
            [12, 1, "Masthead mounting plate 90 x 50 x 3", "AlMg3 (proposal)", "-"]]
    L.text("TEXT", sh.P(230, 279), 3.5, "PARTS LIST - BASE", 0, "L")
    table(L, sh.x0 + 230, sh.y0 + 275, cols, rows, h=2.0, rowh=5.0, header_h=5.0)
    notes = ["NOTES",
             "1  E73 drawn with antenna end at the -Y PCB edge (away from cell at +Y",
             "   and from the carbon rod at +X). model.py box is 18 x 13 along X.",
             "2  Cell held in printed cradle; add a foam pad under the lid.",
             "3  BME280 next to the vent (x -5); keep the vent cavity open.",
             "4  Rod enters at (32, 0, 11), 30 deg; cable passage %%c6 into the box."]
    for i, s in enumerate(notes):
        L.text("TEXT", sh.P(232, 200 - i * 5.0), 2.5 if i == 0 else 2.2, s)


# =====================================================================
# Sheet 8: wiring
# =====================================================================
def box_(L, x, y, w, h, lines, lay="OUTLINE"):
    L.pline(lay, [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], closed=True)
    for i, s in enumerate(lines):
        L.text("TEXT", (x + w / 2, y + h / 2 + (len(lines) - 1) * 2.2 - i * 4.4), 2.5 if i else 3.0, s, 0, "M")


def arrow(L, pts, label=None, lay="THIN", lp=None):
    L.pline(lay, pts)
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    ln = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
    L.pline(lay, [(x1, y1), (x1 - ux * 3 - uy * 1, y1 - uy * 3 + ux * 1), (x1 - ux * 3 + uy * 1, y1 - uy * 3 - ux * 1)],
            closed=True, width=0)
    L.hatch("THIN", [[(x1, y1), (x1 - ux * 3 - uy * 1, y1 - uy * 3 + ux * 1), (x1 - ux * 3 + uy * 1, y1 - uy * 3 - ux * 1)]], "SOLID")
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
    box_(L, *Pp(30, 175), 50, 22, ["LSM6DSO", "IMU, base PCB"])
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
    L.text("TEXT", Pp(30, 128), 2.2, "I2C bus shared: TMAG5273 (head), LSM6DSO, BME280; pull-ups 4.7k on base PCB. DRV5032 open-drain -> GPIO with pull-up, edge IRQ.")
    L.text("TEXT", Pp(260, 272), 5, "5-CORE CABLE HEAD -> BASE")
    cols = [("Core", 12), ("Signal", 20), ("Head end", 55), ("Base end", 50)]
    rows = [[1, "3V3", "disc PCB VCC, DRV5032 VDD", "BQ25570 VOUT (3V3)"],
            [2, "GND", "disc PCB GND, DRV5032 GND", "GND"],
            [3, "SDA", "TMAG5273 SDA", "nRF52840 P0.xx SDA"],
            [4, "SCL", "TMAG5273 SCL", "nRF52840 P0.xx SCL"],
            [5, "SPEED", "DRV5032 OUT (open drain)", "nRF52840 GPIO, IRQ"]]
    table(L, sh.x0 + 260, sh.y0 + 266, cols, rows, h=2.0, rowh=6.0, header_h=6.0)
    L.text("TEXT", Pp(260, 222), 2.2, "Cable %%c2.8 runs inside the 8 x 6 carbon rod; colours per supplier.")
    L.text("TEXT", Pp(260, 217), 2.2, "In the head the DRV5032 strip's 3 wires run down the tube bore,")
    L.text("TEXT", Pp(260, 212), 2.2, "exit through the slot at z -2.6 and the %%c1.2 channel into the cavity,")
    L.text("TEXT", Pp(260, 207), 2.2, "and join the disc PCB (3V3, GND, SPEED).")
    # cable route schematic
    L.text("TEXT", Pp(260, 190), 3.5, "ROUTE")
    route = ["DRV5032 strip (z 23.5)", "tube bore %%c2.5", "slot z -2.6 + %%c1.2 channel",
             "disc PCB + TMAG5273 (z -5.65)", "cavity %%c9.6 -> rod socket z -26",
             "carbon rod 8 x 6", "base socket (32, 0, 11) -> main PCB"]
    for i, s in enumerate(route):
        y = 182 - i * 11.0
        box_(L, *Pp(262, y - 3), 85, 6.5, [s])
        if i:
            arrow(L, [Pp(304, y + 11.0 - 3), Pp(304, y + 3.5)])
    notes = ["NOTES", "1  3 wires (3V3, GND, SPEED) from the DRV5032 strip are soldered to the disc PCB;",
             "   the disc PCB carries all 5 signals to the cable.",
             "2  Strain relief / potting at the rod socket: see variant B (sheet 9)."]
    for i, s in enumerate(notes):
        L.text("TEXT", Pp(30, 110 - i * 5), 2.5 if i == 0 else 2.2, s)


# =====================================================================
# Sheet 9: variant B proposals (all on layer VARIANT_B)
# =====================================================================
def sheet9(L):
    SA = G.head_sections("A")
    SBv = G.head_sections("B")
    sh = Sheet(L, 9, "Variant B proposals", "TF-WS-009", "2:1, 5:1", NSHEETS)
    sh.frame(DATE)
    w = box(-26, -44, 14, 36)
    va = View(L, sh, 80, 118, 2, win=w)
    for k in ("body", "vane", "cup"):
        va.region(SA[k], "OUTLINE", None)
    insert_head_parts(va, SA, tags=False)
    va.cl((0, -44), (0, 36), ext=2)
    va.title((-6, 40), "REV A  (2:1)", "for comparison")
    VBL = "VARIANT_B"
    vb = View(L, sh, 175, 118, 2, win=w)
    for k in ("body", "vane", "cup"):
        vb.region(SBv[k], VBL, None)
    vb.region(SBv["body"], None, ("ANSI31", 0, 2.0, VBL), brk=False)
    insert_head_parts(vb, SBv, tags=False)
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
    # drip skirt detail 5:1
    wd = box(-1.0, -2.4, 8.4, 17.2)
    vd = View(L, sh, 268, 100, 5, win=wd)
    for k in ("body", "vane", "cup"):
        vd.region(SBv[k], VBL, None)
    vd.region(SBv["vane_hub"], None, ("ANSI31", 90, 2.0, VBL), brk=False)
    vd.region(SBv["cup_hub"], None, ("ANSI31", 0, 1.2, VBL), brk=False)
    vd.title((3.7, 19.3), "DETAIL E - DRIP SKIRTS  (5:1)")
    vd.dim((6.0, -1.0), (6.4, -1.0), (0, -2.0), "H", "<>")
    vd.dim((7.2, VB["vskirt_z0"]), (7.2, P["washer_t"] + 1.0), (8.6, 0), "V")
    vd.dim((7.2, VB["cskirt_z0"]), (7.2, P["cup_hub_bot"] + 1.0), (8.6, 0), "V")
    vd.dim((6.4, 15.6), (7.2, 15.6), (0, 18.2), "H", "<>")
    # hub diameter study
    vbt = [["Item", "rev A", "limit / comment"],
           ["Vane hub OD", "%%c12", "magnet pocket %%c10.15 (print) + 2 x 0.9 wall = %%c11.95"],
           ["", "", "-> %%c11 leaves 0.42 wall: below 2 perimeters -> NOT feasible"],
           ["Cup hub OD", "%%c12", "speed magnet r 4.4 + 0.8 wall -> %%c10.4 min;"],
           ["", "", "arm %%c2.5 at r 5 also needs ~0.8 -> %%c11 feasible for cup hub"],
           ["Conclusion", "", "the 10 mm ring magnet sets the limit; %%c11 needs an 8 x 4 x 3 ring"]]
    L.text("TEXT", sh.P(232, 272), 3.5, "HUB DIAMETER STUDY", 0, "L")
    table(L, sh.x0 + 232, sh.y0 + 268, [("", 26), ("", 16), ("", 136)], vbt[1:], h=2.0, rowh=5.0, header_h=0.01)
    notes = ["VARIANT B - PROPOSALS (not released, no fit dimension of rev A changed)",
             "1  Body bottom z -34 -> -26.5 (20 below disc), rod joint z -26 -> -18.5.",
             "2  Drip skirts %%c14.4 / %%c12.8 (0.4 radial labyrinth) on vane hub",
             "   (over body top, 1.6 overlap) and cup hub (over vane hub, 1.4).",
             "3  Potting cavity %%c7.2 at the socket, PU potting + cable knot.",
             "4  Hub diameter: see study, keep %%c12 for the vane hub."]
    for i, s in enumerate(notes):
        L.text("TEXT", sh.P(232, 232 - i * 5.0), 2.4 if i == 0 else 2.2, s)


# =====================================================================
def reference_layer(L):
    """STEP slices (y = 0) on the locked, non-plotting REFERENCE layer over the 1:1 views."""
    H = json.load(open(os.path.join(HERE, "head_slice.json")))
    sh1 = Sheet(L, 1, "", "", "", NSHEETS)
    v = View(L, sh1, 105, 60, 5)
    win = box(-12.5, -8.0, 12.5, 34.4)
    for nm, d in H.items():
        for pl in d["y0"]:
            ls = LineString([(q[0], q[2]) for q in pl]).intersection(win)
            for g in getattr(ls, "geoms", [ls]):
                if not g.is_empty and g.geom_type == "LineString":
                    v.lines("REFERENCE", list(g.coords))
    B = json.load(open(os.path.join(HERE, "base_slice.json")))
    sh7 = Sheet(L, 7, "", "", "", NSHEETS)
    v = View(L, sh7, 113, 192, 2)
    win = box(-45.5, -3.4, 55.5, 38)
    for nm, d in B.items():
        for pl in d["y0"]:
            ls = LineString([(q[0], q[2]) for q in pl]).intersection(win)
            for g in getattr(ls, "geoms", [ls]):
                if not g.is_empty and g.geom_type == "LineString":
                    v.lines("REFERENCE", list(g.coords))
    L.raw('(vl-cmdf "_.-LAYER" "_LO" "REFERENCE" "")')


def build(sheets=range(1, 10)):
    os.makedirs(OUT, exist_ok=True)
    L = Lisp()
    L.header(os.path.join(OUT, "build.log").replace("\\", "/"))
    S = G.head_sections()
    make_blocks(L, S)
    fns = {1: sheet1, 2: sheet2, 3: sheet3, 4: sheet4, 5: sheet5, 6: sheet6, 7: sheet7, 8: sheet8, 9: sheet9}
    for k in sheets:
        L.raw(f'(lg "sheet {k}")')
        fns[k](L)
    reference_layer(L)
    L.raw('(setvar "CLAYER" "0")')
    L.footer(os.path.join(OUT, "tags.csv").replace("\\", "/"))
    path = os.path.join(OUT, "windsensor_rev_A.lsp")
    open(path, "w", encoding="utf-8").write("\n".join(L.o))
    print(path, len(L.o), "lines")
    return path


if __name__ == "__main__":
    import sys
    ks = [int(a) for a in sys.argv[1:]] or list(range(1, 10))
    build(ks)
