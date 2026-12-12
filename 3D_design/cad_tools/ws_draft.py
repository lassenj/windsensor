"""LISP emitter + drafting helpers for ZWCAD (sheets drawn 1:1 in paper mm in model space).

Every view maps model mm -> sheet mm with its scale; dimensions use a dimstyle whose
DIMLFAC = 1/scale, so dimension values show true size.
"""
import math
from shapely.geometry import Polygon, MultiPolygon, GeometryCollection, box, LineString
from shapely.ops import unary_union

A3 = (420.0, 297.0)
SHEET_PITCH = 500.0
LAYERS = [  # name, colour, linetype, lineweight (1/100 mm), plot
    ("OUTLINE", 7, "Continuous", 50, 1), ("HIDDEN", 4, "ZWCAD_ISO02W100", 25, 1),
    ("CENTER", 1, "ZWCAD_ISO04W100", 25, 1), ("SECTION_HATCH", 8, "Continuous", 18, 1),
    ("DIM", 3, "Continuous", 25, 1), ("TEXT", 7, "Continuous", 25, 1),
    ("ELECTRONICS", 94, "Continuous", 35, 1), ("MAGNETS", 10, "Continuous", 35, 1),
    ("BEARINGS", 40, "Continuous", 35, 1), ("REFERENCE", 9, "Continuous", 13, 0),
    ("TITLE", 7, "Continuous", 50, 1), ("THIN", 7, "Continuous", 25, 1),
    ("VARIANT_B", 5, "Continuous", 50, 1),
]
SCALES = {1: "S1", 2: "S2", 5: "S5", 10: "S10", 0.5: "S0_5"}


def fnum(v):
    s = f"{v:.5f}".rstrip("0")
    return s + "0" if s.endswith(".") else s


def fmtv(v):
    s = f"{round(v + 1e-9, 2):.2f}".rstrip("0").rstrip(".")
    return s


def lstr(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def pt(p):
    return f"({fnum(p[0])} {fnum(p[1])} 0.0)"


class Lisp:
    def __init__(self):
        self.o = []
        self.block = None          # inside a block definition?

    def raw(self, s):
        self.o.append(s)

    # ---------------- header ----------------
    def header(self, log_path):
        self.raw(f'(vl-load-com)(setq *log* (open {lstr(log_path)} "w"))')
        self.raw('(defun lg (s) (write-line (vl-princ-to-string s) *log*))')
        self.raw('(setq *tags* nil)(defun tag (n) (setq *tags* (cons (cons n (cdr (assoc 5 (entget (entlast))))) *tags*)))')
        self.raw('(defun mk (l / r) (setq r (entmake l)) (if (null r) (lg (list "ENTMAKE FAIL" (cdr (assoc 0 l)) (cdr (assoc 8 l))))) r)')
        self.raw('(defun dimst (n) (if (/= (getvar "DIMSTYLE") n) (vl-cmdf "_.-DIMSTYLE" "_R" n)))')
        self.raw('(defun dimtxt (s / d) (setq d (entget (entlast))) (entmod (subst (cons 1 s) (assoc 1 d) d)))')
        self.raw('(setvar "CMDECHO" 0)(setvar "OSMODE" 0)(setvar "FILEDIA" 0)(setvar "INSUNITS" 4)'
                 '(setvar "MEASUREMENT" 1)(setvar "LUNITS" 2)(setvar "LWDISPLAY" 1)(setvar "LTSCALE" 0.3)'
                 '(setvar "PSLTSCALE" 0)(setvar "DIMASSOC" 1)(setvar "HPASSOC" 0)')
        for lt in ("ZWCAD_ISO02W100", "ZWCAD_ISO04W100", "ZWCAD_ISO05W100"):
            self.raw(f'(if (not (tblsearch "LTYPE" "{lt}")) (vl-cmdf "_.-LINETYPE" "_L" "{lt}" "zwcadiso.lin" ""))')
        self.raw('(lg (list "ltypes" (tblsearch "LTYPE" "ZWCAD_ISO02W100") (tblsearch "LTYPE" "ZWCAD_ISO04W100")))')
        for n, c, lt, lw, plot in LAYERS:
            flags = 0
            self.raw(f'(if (not (tblsearch "LAYER" "{n}")) (mk (list \'(0 . "LAYER") \'(100 . "AcDbSymbolTableRecord") '
                     f'\'(100 . "AcDbLayerTableRecord") \'(2 . "{n}") \'(70 . {flags}) \'(62 . {c}) '
                     f'(cons 6 (if (tblsearch "LTYPE" "{lt}") "{lt}" "Continuous")) \'(370 . {lw}) \'(290 . {plot}))))')
        # text style ISO (isocp.shx if present)
        self.raw('(setq *font* (cond ((findfile "IC-isocp.shx") "IC-isocp.shx") ((findfile "isocp.shx") "isocp.shx") ((findfile "iso.shx") "iso.shx") (T "txt.shx")))(lg (list "font" *font*))')
        self.raw('(if (not (tblsearch "STYLE" "ISO")) (mk (list \'(0 . "STYLE") \'(100 . "AcDbSymbolTableRecord") '
                 '\'(100 . "AcDbTextStyleTableRecord") \'(2 . "ISO") \'(70 . 0) \'(40 . 0.0) \'(41 . 1.0) \'(50 . 0.0) '
                 '\'(71 . 0) \'(42 . 2.5) (cons 3 *font*) \'(4 . ""))))')
        # dimstyles, one per view scale (ISO 129: text above line, aligned, closed filled arrows)
        base = {"DIMTXSTY": '"ISO"', "DIMTXT": 2.5, "DIMASZ": 2.5, "DIMEXE": 1.25, "DIMEXO": 0.625, "DIMGAP": 0.625,
                "DIMDLI": 3.75, "DIMDEC": 2, "DIMZIN": 8, "DIMDSEP": '"."', "DIMTAD": 1, "DIMTIH": 0, "DIMTOH": 0,
                "DIMSCALE": 1.0, "DIMATFIT": 3, "DIMTMOVE": 0, "DIMCLRD": 256, "DIMCLRE": 256, "DIMCLRT": 256,
                "DIMLWD": -1, "DIMLWE": -1, "DIMADEC": 0, "DIMAUNIT": 0, "DIMCEN": 0}
        for k, v in base.items():
            self.raw(f'(setvar "{k}" {v})')
        for s, n in SCALES.items():
            self.raw(f'(setvar "DIMLFAC" {fnum(1.0 / s)})(if (tblsearch "DIMSTYLE" "{n}") (vl-cmdf "_.-DIMSTYLE" "_S" "{n}" "_Y") (vl-cmdf "_.-DIMSTYLE" "_S" "{n}"))')
        self.raw('(lg (list "dimstyles" (tblsearch "DIMSTYLE" "S5") (getvar "DIMLFAC")))')
        self.raw('(setvar "CLAYER" "DIM")')

    def footer(self, tags_path):
        self.raw(f'(setq f (open {lstr(tags_path)} "w"))(foreach tg (reverse *tags*) (write-line (strcat (car tg) "," (cdr tg)) f))(close f)')
        self.raw('(vl-cmdf "_.ZOOM" "_E")(lg "done")(close *log*)(princ)')

    # ---------------- entities ----------------
    def _ent(self, items, tag=None, var=None):
        self.raw("(mk '(" + " ".join(items) + "))" + (f'(tag {lstr(tag)})' if tag else "") +
                 (f"(setq {var} (entlast))" if var else ""))

    def _common(self, typ, lay, lt=None, color=None):
        it = [f'(0 . "{typ}")', '(100 . "AcDbEntity")', f'(8 . "{lay}")']
        if lt:
            it.append(f'(6 . "{"ZWCAD_" + lt if lt.startswith("ISO") else lt}")')
        if color is not None:
            it.append(f'(62 . {color})')
        return it

    def line(self, lay, a, b, lt=None, tag=None):
        self._ent(self._common("LINE", lay, lt) + [f"(10 {fnum(a[0])} {fnum(a[1])} 0.0)",
                                                   f"(11 {fnum(b[0])} {fnum(b[1])} 0.0)"], tag)

    def pline(self, lay, pts, closed=False, lt=None, width=None, tag=None, bulges=None, color=None):
        if len(pts) < 2:
            return
        it = self._common("LWPOLYLINE", lay, lt, color) + ['(100 . "AcDbPolyline")', f"(90 . {len(pts)})",
                                                           f"(70 . {1 if closed else 0})"]
        if width:
            it.append(f"(43 . {fnum(width)})")
        for i, q in enumerate(pts):
            it.append(f"(10 {fnum(q[0])} {fnum(q[1])})")
            if bulges and bulges[i]:
                it.append(f"(42 . {fnum(bulges[i])})")
        self._ent(it, tag)

    def circle(self, lay, c, r, lt=None, tag=None, var=None):
        self._ent(self._common("CIRCLE", lay, lt) + [f"(10 {fnum(c[0])} {fnum(c[1])} 0.0)", f"(40 . {fnum(r)})"], tag, var)

    def arc(self, lay, c, r, a0, a1, lt=None, tag=None, var=None):
        # AutoLISP entity lists carry angles (groups 50/51) in radians
        self._ent(self._common("ARC", lay, lt) + [f"(10 {fnum(c[0])} {fnum(c[1])} 0.0)", f"(40 . {fnum(r)})",
                                                  f"(50 . {fnum(math.radians(a0))})", f"(51 . {fnum(math.radians(a1))})"], tag, var)

    def text(self, lay, p, h, s, rot=0.0, just="L", tag=None):
        hj, vj = {"L": (0, 0), "C": (1, 0), "R": (2, 0), "M": (1, 2), "ML": (0, 2), "MR": (2, 2),
                  "TL": (0, 3), "TC": (1, 3), "BL": (0, 1), "BC": (1, 1)}[just]
        it = self._common("TEXT", lay) + [f"(10 {fnum(p[0])} {fnum(p[1])} 0.0)", f"(40 . {fnum(h)})",
                                          f"(1 . {lstr(s)})", f"(50 . {fnum(math.radians(rot))})", '(7 . "ISO")']
        if hj or vj:
            it += [f"(72 . {hj})", f"(11 {fnum(p[0])} {fnum(p[1])} 0.0)", f"(73 . {vj})"]
        self._ent(it, tag)

    def hatch(self, lay, loops, pattern="ANSI31", angle=0.0, spacing=2.0, tag=None, color=None):
        loops = [l for l in loops if len(l) >= 3]
        if not loops:
            return
        solid = pattern == "SOLID"
        it = self._common("HATCH", lay, None, color) + ['(100 . "AcDbHatch")', "(10 0.0 0.0 0.0)", "(210 0.0 0.0 1.0)",
                                                       f'(2 . "{pattern}")', f"(70 . {1 if solid else 0})", "(71 . 0)",
                                                       f"(91 . {len(loops)})"]
        for l in loops:
            it += ["(92 . 2)", "(72 . 0)", "(73 . 1)", f"(93 . {len(l)})"]
            it += [f"(10 {fnum(q[0])} {fnum(q[1])} 0.0)" for q in l]
            it.append("(97 . 0)")
        it += ["(75 . 0)", "(76 . 1)"]
        if solid:
            it += ["(98 . 0)"]
        else:
            fams = [45.0] if pattern == "ANSI31" else [45.0, 135.0]
            it += [f"(52 . {fnum(angle)})", f"(41 . {fnum(spacing / 3.175)})", "(77 . 0)", f"(78 . {len(fams)})"]
            for fa in fams:
                th = math.radians(fa + angle)
                it += [f"(53 . {fnum(fa + angle)})", "(43 . 0.0)", "(44 . 0.0)",
                       f"(45 . {fnum(-spacing * math.sin(th))})", f"(46 . {fnum(spacing * math.cos(th))})", "(79 . 0)"]
            it += ["(98 . 0)"]
        self._ent(it, tag)

    def begin_block(self, name):
        self.raw(f'(if (not (tblsearch "BLOCK" {lstr(name)})) (progn (mk \'((0 . "BLOCK") (2 . {lstr(name)}) (70 . 0) (10 0.0 0.0 0.0)))')
        self.block = name

    def end_block(self):
        self.raw("(mk '((0 . \"ENDBLK\")))))")
        self.block = None

    def insert(self, lay, name, p, s=1.0, rot=0.0, tag=None, sx=None):
        sx = s if sx is None else sx
        self._ent(self._common("INSERT", lay) + [f"(2 . {lstr(name)})", f"(10 {fnum(p[0])} {fnum(p[1])} 0.0)",
                                                 f"(41 . {fnum(sx)})", f"(42 . {fnum(s)})", f"(43 . {fnum(s)})",
                                                 f"(50 . {fnum(math.radians(rot))})"], tag)

    # ---------------- dimensions (commands) ----------------
    def dim(self, style, a, b, loc, kind="H", text=None, tag=None):
        cmd = {"H": f'"_.DIMLINEAR" \'{pt(a)} \'{pt(b)} "_H" \'{pt(loc)}',
               "V": f'"_.DIMLINEAR" \'{pt(a)} \'{pt(b)} "_V" \'{pt(loc)}',
               "A": f'"_.DIMALIGNED" \'{pt(a)} \'{pt(b)} \'{pt(loc)}'}[kind]
        self.raw(f'(dimst "{style}")(vl-cmdf {cmd})' + (f"(dimtxt {lstr(text)})" if text else "") +
                 (f'(tag {lstr(tag)})' if tag else ""))

    def dim_ang(self, style, vtx, a, b, loc, text=None):
        self.raw(f'(dimst "{style}")(vl-cmdf "_.DIMANGULAR" "" \'{pt(vtx)} \'{pt(a)} \'{pt(b)} \'{pt(loc)})' +
                 (f"(dimtxt {lstr(text)})" if text else ""))

    def dim_rad(self, style, var, pick, loc, dia=False, text=None):
        c = "_.DIMDIAMETER" if dia else "_.DIMRADIUS"
        self.raw(f'(dimst "{style}")(vl-cmdf "{c}" (list {var} \'{pt(pick)}) \'{pt(loc)})' + (f"(dimtxt {lstr(text)})" if text else ""))


# ---------------------------------------------------------------------------
def polys_of(g):
    if g is None or g.is_empty:
        return []
    if isinstance(g, Polygon):
        return [g]
    if isinstance(g, (MultiPolygon, GeometryCollection)):
        out = []
        for x in g.geoms:
            out += polys_of(x)
        return out
    return []


def wavy(L, a, b, lay="THIN", amp=0.7, wl=5.0):
    """ISO 128 continuous narrow freehand break line (approximated by a sine)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy)
    if ln < 1e-6:
        return
    n = max(6, int(ln / wl * 8))
    ux, uy = dx / ln, dy / ln
    pts = []
    for i in range(n + 1):
        t = ln * i / n
        w = amp * math.sin(2 * math.pi * t / wl)
        pts.append((a[0] + ux * t - uy * w, a[1] + uy * t + ux * w))
    L.pline(lay, pts)


class View:
    def __init__(self, L, sheet, ox, oy, s, win=None, plan=False):
        """ox, oy: sheet position (relative to sheet origin) of the model origin. win: model clip box."""
        self.L, self.sh, self.s = L, sheet, s
        self.ox, self.oy = sheet.x0 + ox, sheet.y0 + oy
        self.win = win
        self.style = SCALES[s]

    def m(self, q):
        return (self.ox + self.s * q[0], self.oy + self.s * q[1])

    def ring(self, coords):
        return [self.m(q) for q in coords]

    def region(self, poly, lay="OUTLINE", hatch=None, brk=True, tag=None, win="view", lt=None):
        """Draw a section region: outline (minus clip-border edges) + hatch + break lines."""
        w = self.win if win == "view" else win
        g = poly.intersection(w) if w is not None else poly
        for pg in polys_of(g):
            rings = [list(pg.exterior.coords)] + [list(r.coords) for r in pg.interiors]
            for rc in (rings if lay else []):
                self._outline(rc, w, lay, brk, tag, lt)
            if hatch:
                pat, ang, sp = hatch[:3]
                hl = hatch[3] if len(hatch) > 3 else "SECTION_HATCH"
                self.L.hatch(hl, [self.ring(rc[:-1]) for rc in rings], pat, ang, sp)

    def _outline(self, rc, w, lay, brk, tag, lt):
        segs = list(zip(rc[:-1], rc[1:]))
        if w is None:
            self.L.pline(lay, self.ring(rc[:-1]), closed=True, tag=tag, lt=lt)
            return
        x0, y0, x1, y1 = w.bounds
        e = 1e-7

        def onb(a, b):
            return ((abs(a[0] - x0) < e and abs(b[0] - x0) < e) or (abs(a[0] - x1) < e and abs(b[0] - x1) < e) or
                    (abs(a[1] - y0) < e and abs(b[1] - y0) < e) or (abs(a[1] - y1) < e and abs(b[1] - y1) < e))
        flags = [onb(a, b) for a, b in segs]
        if not any(flags):
            self.L.pline(lay, self.ring(rc[:-1]), closed=True, tag=tag, lt=lt)
            return
        k = flags.index(True)
        segs = segs[k:] + segs[:k]; flags = flags[k:] + flags[:k]
        run = []
        for (a, b), f in zip(segs, flags):
            if f:
                if run:
                    self.L.pline(lay, self.ring(run), tag=tag, lt=lt); run = []
                if brk:
                    wavy(self.L, self.m(a), self.m(b))
            else:
                if not run:
                    run = [a]
                run.append(b)
        if run:
            self.L.pline(lay, self.ring(run), tag=tag, lt=lt)

    def lines(self, lay, pts, closed=False, lt=None, tag=None):
        self.L.pline(lay, self.ring(pts), closed=closed, lt=lt, tag=tag)

    def cl(self, a, b, ext=0.0):
        """centre line between model points, extended ext paper-mm beyond both ends"""
        pa, pb = self.m(a), self.m(b)
        dx, dy = pb[0] - pa[0], pb[1] - pa[1]
        ln = math.hypot(dx, dy)
        ux, uy = dx / ln, dy / ln
        self.L.pline("CENTER", [(pa[0] - ux * ext, pa[1] - uy * ext), (pb[0] + ux * ext, pb[1] + uy * ext)])

    def circle(self, lay, c, r, **kw):
        self.L.circle(lay, self.m(c), r * self.s, **kw)

    def arc(self, lay, c, r, a0, a1, **kw):
        self.L.arc(lay, self.m(c), r * self.s, a0, a1, **kw)

    def text(self, q, s, h=2.5, just="L", rot=0, lay="TEXT"):
        self.L.text(lay, self.m(q), h, s, rot, just)

    def dim(self, a, b, loc, kind="H", text=None, tag=None):
        """Dimension in model coordinates. The value is written explicitly (true model size,
        2 decimals max) - ZWCAD rounds DIMLFAC-scaled values inconsistently (8.05 -> 8.1)."""
        d = {"H": abs(b[0] - a[0]), "V": abs(b[1] - a[1]), "A": math.hypot(b[0] - a[0], b[1] - a[1])}[kind]
        val = fmtv(d)
        text = val if text is None else text.replace("<>", val)
        self.L.dim(self.style, self.m(a), self.m(b), self.m(loc), kind, text, tag)

    def dim_ang(self, vtx, a, b, loc, text=None):
        self.L.dim_ang(self.style, self.m(vtx), self.m(a), self.m(b), self.m(loc), text)

    def insert(self, lay, name, base, rot=0.0, tag=None, mirror=False):
        self.L.insert(lay, name, self.m(base), self.s, rot, tag, sx=-self.s if mirror else None)

    def title(self, q, s, sub=None):
        self.L.text("TEXT", self.m(q), 5.0, s, 0, "C")
        if sub:
            self.L.text("TEXT", (self.m(q)[0], self.m(q)[1] - 6), 3.5, sub, 0, "C")


def balloon(L, target, at, num, r=4.0):
    """ISO 6433 item reference: dot on the part, thin leader, circle with item number."""
    dx, dy = at[0] - target[0], at[1] - target[1]
    ln = math.hypot(dx, dy)
    ux, uy = dx / ln, dy / ln
    L.pline("THIN", [target, (at[0] - ux * r, at[1] - uy * r)])
    L.pline("THIN", [(target[0] - 0.35, target[1]), (target[0] + 0.35, target[1])], width=0.7, bulges=[1, 1])
    L.circle("TEXT", at, r)
    L.text("TEXT", at, 3.5, str(num), 0, "M")


def leader_note(L, target, at, lines, h=2.5, right=True):
    L.pline("THIN", [target, at, (at[0] + (12 if right else -12), at[1])])
    L.pline("THIN", [(target[0] - 0.3, target[1]), (target[0] + 0.3, target[1])], width=0.6, bulges=[1, 1])
    for i, s in enumerate(lines):
        L.text("TEXT", (at[0] + (1 if right else -1) * 0.5 + (0 if right else 0), at[1] + 0.8 - i * (h * 1.6)),
               h, s, 0, "L" if right else "R")


class Sheet:
    def __init__(self, L, idx, title, drawing_no, scale_txt, total):
        self.L, self.idx = L, idx
        self.x0, self.y0 = (idx - 1) * SHEET_PITCH, 0.0
        self.title, self.no, self.scale_txt, self.total = title, drawing_no, scale_txt, total

    def P(self, x, y):
        return (self.x0 + x, self.y0 + y)

    def frame(self, date, extra=None):
        L, P = self.L, self.P
        L.pline("THIN", [P(0, 0), P(420, 0), P(420, 297), P(0, 297)], closed=True)          # trimmed sheet edge
        L.pline("TITLE", [P(20, 10), P(410, 10), P(410, 287), P(20, 287)], closed=True)     # ISO 5457 frame
        for x in (215,):                                                                       # centring marks
            L.pline("TITLE", [P(x, 287), P(x, 292)]); L.pline("TITLE", [P(x, 5), P(x, 10)])
        for y in (148.5,):
            L.pline("TITLE", [P(410, y), P(415, y)]); L.pline("TITLE", [P(15, y), P(20, y)])
        # title block 180 x 45 (ISO 7200 fields)
        x0, y0 = 230, 10
        L.pline("TITLE", [P(x0, y0), P(410, y0), P(410, y0 + 45), P(x0, y0 + 45)], closed=True)
        for y in (y0 + 9, y0 + 18, y0 + 27, y0 + 36):
            L.pline("THIN", [P(x0, y), P(410, y)])
        for x, ys in ((x0 + 45, (y0 + 9, y0 + 27)), (x0 + 90, (y0 + 9, y0 + 27)), (x0 + 135, (y0 + 9, y0 + 27)),
                      (x0 + 112, (y0 + 36, y0 + 45)), (x0 + 135, (y0, y0 + 9))):
            L.pline("THIN", [P(x, ys[0]), P(x, ys[1])])
        T = lambda x, y, s, h=2.5: L.text("TEXT", P(x, y), h, s)
        lab = lambda x, y, s: L.text("TEXT", P(x, y), 1.8, s)
        lab(x0 + 1, y0 + 43, "Project"); T(x0 + 2, y0 + 37.8, "TAKE FIVE wind sensor", 3.5)
        lab(x0 + 113, y0 + 43, "Drawing no."); T(x0 + 114, y0 + 37.8, self.no, 3.5)
        lab(x0 + 1, y0 + 34, "Title"); T(x0 + 2, y0 + 28.6, self.title, 3.5)
        lab(x0 + 1, y0 + 25, "Scale"); T(x0 + 2, y0 + 19.8, self.scale_txt)
        lab(x0 + 46, y0 + 25, "Rev"); T(x0 + 47, y0 + 19.8, "A")
        lab(x0 + 91, y0 + 25, "Date"); T(x0 + 92, y0 + 19.8, date)
        lab(x0 + 136, y0 + 25, "Sheet"); T(x0 + 137, y0 + 19.8, f"{self.idx} / {self.total}")
        lab(x0 + 1, y0 + 16, "Units"); T(x0 + 2, y0 + 10.8, "mm, A3")
        lab(x0 + 46, y0 + 16, "General tol."); T(x0 + 47, y0 + 10.8, "ISO 2768-m")
        lab(x0 + 91, y0 + 16, "Drawn / checked"); T(x0 + 92, y0 + 10.8, "JL / -")
        lab(x0 + 1, y0 + 7, "Standards"); T(x0 + 2, y0 + 2, "ISO 128, ISO 129-1, ISO 5457, ISO 7200", 2.2)
        lab(x0 + 136, y0 + 16, "Material"); T(x0 + 137, y0 + 10.8, extra or "see parts list")
        # first-angle projection symbol (ISO 5456-2), views off the projection grid carry titles
        cx, cy = x0 + 160, y0 + 4.5
        L.pline("THIN", [P(cx - 8, cy - 2.4), P(cx - 1.6, cy - 1.2), P(cx - 1.6, cy + 1.2), P(cx - 8, cy + 2.4)], closed=True)
        L.circle("THIN", P(cx + 4.8, cy), 2.4); L.circle("THIN", P(cx + 4.8, cy), 1.2)


def table(L, x, y, cols, rows, h=2.2, rowh=5.0, header_h=6.0, lay="TITLE"):
    """Top-left at (x, y). cols = [(title, width)], rows = list of lists of strings."""
    W = sum(c[1] for c in cols)
    n = len(rows)
    H = header_h + n * rowh
    L.pline(lay, [(x, y), (x + W, y), (x + W, y - H), (x, y - H)], closed=True)
    L.pline(lay, [(x, y - header_h), (x + W, y - header_h)])
    for i in range(1, n):
        L.pline("THIN", [(x, y - header_h - i * rowh), (x + W, y - header_h - i * rowh)])
    cx = x
    for i, (t, w) in enumerate(cols):
        if i:
            L.pline("THIN", [(cx, y), (cx, y - H)])
        L.text("TEXT", (cx + 1.0, y - header_h / 2), h, t, 0, "ML")
        for j, r in enumerate(rows):
            L.text("TEXT", (cx + 1.0, y - header_h - j * rowh - rowh / 2), h, str(r[i]), 0, "ML")
        cx += w
    return H
