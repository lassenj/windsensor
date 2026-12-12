"""LISP emitter + drafting helpers for ZWCAD.

Structure of the generated drawing:
  * MODEL space  : all part geometry at true size (1:1 mm), hatches, centre lines, block inserts.
  * LAYOUTS      : one paper-space layout per sheet (ISO A3 / A2, 1 unit = 1 mm paper) holding the
                   frame, title block, viewports onto the model, dimensions, balloons, notes, tables.
A View maps part coordinates q to model space (mo + q) and to paper (o + s*q); its viewport is
created on the sheet's layout with scale s.
"""
import math
from contextlib import contextmanager
from shapely.geometry import Polygon, MultiPolygon, GeometryCollection, box, LineString
from shapely.ops import unary_union

SIZES = {"A3": (420.0, 297.0), "A2": (594.0, 420.0)}
MEDIA = {"A3": "ISO_full_bleed_A3_(420.00_x_297.00_MM)", "A2": "ISO_full_bleed_A2_(594.00_x_420.00_MM)"}
LAYERS = [  # name, colour, linetype, lineweight (1/100 mm), plot
    ("OUTLINE", 7, "Continuous", 50, 1), ("HIDDEN", 4, "ZWCAD_ISO02W100", 25, 1),
    ("CENTER", 1, "ZWCAD_ISO04W100", 25, 1), ("SECTION_HATCH", 8, "Continuous", 18, 1),
    ("DIM", 3, "Continuous", 25, 1), ("TEXT", 7, "Continuous", 25, 1),
    ("ELECTRONICS", 94, "Continuous", 35, 1), ("MAGNETS", 10, "Continuous", 35, 1),
    ("BEARINGS", 40, "Continuous", 35, 1), ("REFERENCE", 9, "Continuous", 13, 0),
    ("TITLE", 7, "Continuous", 50, 1), ("THIN", 7, "Continuous", 25, 1),
    ("VARIANT_B", 5, "Continuous", 50, 1), ("VPORTS", 8, "Continuous", 13, 0),
    ("PCB_COPPER", 30, "Continuous", 18, 1), ("PCB_KEEPOUT", 1, "ZWCAD_ISO05W100", 18, 1),
]
SCALES = {1: "S1", 2: "S2", 5: "S5", 10: "S10", 0.5: "S0_5"}
NONPAPER = ("HEAD", "BLOCKS", "MODEL", "FOOT")


def fnum(v):
    s = f"{v:.5f}".rstrip("0")
    return s + "0" if s.endswith(".") else s


def fmtv(v):
    return f"{round(v + 1e-9, 2):.2f}".rstrip("0").rstrip(".")


def lstr(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def pt(p):
    return f"({fnum(p[0])} {fnum(p[1])} 0.0)"


class Lisp:
    def __init__(self):
        self.bufs = {k: [] for k in NONPAPER}
        self.cur = "HEAD"
        self.block = None
        self.sheets = []
        self.nvar = 0

    def raw(self, s):
        self.bufs.setdefault(self.cur, []).append(s)

    @contextmanager
    def at(self, name):
        prev, self.cur = self.cur, name
        self.bufs.setdefault(name, [])
        try:
            yield
        finally:
            self.cur = prev

    def newvar(self):
        self.nvar += 1
        return f"v{self.nvar}"

    # ---------------- header ----------------
    def header(self, log_path):
        with self.at("HEAD"):
            self.raw(f'(vl-load-com)(setq *log* (open {lstr(log_path)} "w"))(setq *doc* (vla-get-ActiveDocument (vlax-get-acad-object)))')
            self.raw('(defun lg (s) (write-line (vl-princ-to-string s) *log*))')
            self.raw('(setq *tags* nil)(defun tag (n) (setq *tags* (cons (cons n (cdr (assoc 5 (entget (entlast))))) *tags*)))')
            self.raw('(defun mk (l / r) (setq r (entmake l)) (if (null r) (lg (list "ENTMAKE FAIL" (cdr (assoc 0 l)) (cdr (assoc 8 l))))) r)')
            self.raw('(defun dimst (n) (if (/= (getvar "DIMSTYLE") n) (vl-cmdf "_.-DIMSTYLE" "_R" n)))')
            self.raw('(defun dimtxt (s / d) (setq d (entget (entlast))) (entmod (subst (cons 1 s) (assoc 1 d) d)))')
            self.raw('(setvar "CMDECHO" 0)(setvar "OSMODE" 0)(setvar "FILEDIA" 0)(setvar "INSUNITS" 4)'
                     '(setvar "MEASUREMENT" 1)(setvar "LUNITS" 2)(setvar "LWDISPLAY" 1)(setvar "LTSCALE" 0.3)'
                     '(setvar "PSLTSCALE" 1)(setvar "DIMASSOC" 1)(setvar "HPASSOC" 0)')
            # layouts and viewports
            self.raw(r'''
(defun mklayout (nm media / lays lay ss i e)
  (setq lays (vla-get-Layouts *doc*))
  (if (vl-catch-all-error-p (vl-catch-all-apply 'vla-Item (list lays nm))) (vla-Add lays nm))
  (setvar "CTAB" nm)
  (setq lay (vla-get-ActiveLayout *doc*))
  (vl-catch-all-apply 'vla-put-ConfigName (list lay "DWG to PDF.pc5"))
  (vl-catch-all-apply 'vla-RefreshPlotDeviceInfo (list lay))
  (vl-catch-all-apply 'vla-put-CanonicalMediaName (list lay media))
  (vla-put-PaperUnits lay acMillimeters)
  (vla-put-PlotType lay acLayout)
  (vla-put-UseStandardScale lay :vlax-true)
  (vla-put-StandardScale lay ac1_1)
  (vla-put-PlotRotation lay ac0degrees)
  (vl-catch-all-apply 'vla-put-StyleSheet (list lay "Monochrome.ctb"))
  (vla-put-PlotWithPlotStyles lay :vlax-true)
  (vla-put-PlotWithLineweights lay :vlax-true)
  (vl-cmdf "_.PSPACE")
  (if (setq ss (ssget "_X" (list '(0 . "VIEWPORT") (cons 410 nm))))
    (repeat (setq i (sslength ss))
      (setq e (ssname ss (setq i (1- i))))
      (if (/= 1 (cdr (assoc 69 (entget e)))) (entdel e))))
  (lg (list "layout" nm (vla-get-CanonicalMediaName lay))))
(defun vpset (e mx my vh / d)
  (setq d (entget e))
  (setq d (subst (list 12 mx my 0.0) (assoc 12 d) d))
  (setq d (subst (cons 45 vh) (assoc 45 d) d))
  (entmod d) (entupd e))
(defun mkvp (cx cy w h mx my s / o)
  (setq o (vla-AddPViewport (vla-get-PaperSpace *doc*) (vlax-3d-point cx cy 0.0) w h))
  (vla-put-ViewportOn o :vlax-true)
  (vpset (vlax-vla-object->ename o) mx my (/ h s))
  (vla-put-Layer o "VPORTS")
  (vla-put-DisplayLocked o :vlax-true)
  o)
(defun mkvpc (cx cy r mx my s / e o)
  (mk (list '(0 . "CIRCLE") '(100 . "AcDbEntity") '(67 . 1) (cons 410 (getvar "CTAB")) '(8 . "THIN")
            (list 10 cx cy 0.0) (cons 40 r)))
  (vl-cmdf "_.MVIEW" "_O" (entlast))
  (setq e (entlast) o (vlax-ename->vla-object e))
  (vla-put-ViewportOn o :vlax-true)
  (vpset e mx my (/ (* 2.0 r) s))
  (vla-put-Layer o "VPORTS")
  (vla-put-DisplayLocked o :vlax-true)
  o)
''')
            for lt in ("ZWCAD_ISO02W100", "ZWCAD_ISO04W100", "ZWCAD_ISO05W100"):
                self.raw(f'(if (not (tblsearch "LTYPE" "{lt}")) (vl-cmdf "_.-LINETYPE" "_L" "{lt}" "zwcadiso.lin" ""))')
            for n, c, lt, lw, plot in LAYERS:
                self.raw(f'(if (not (tblsearch "LAYER" "{n}")) (mk (list \'(0 . "LAYER") \'(100 . "AcDbSymbolTableRecord") '
                         f'\'(100 . "AcDbLayerTableRecord") \'(2 . "{n}") \'(70 . 0) \'(62 . {c}) '
                         f'(cons 6 (if (tblsearch "LTYPE" "{lt}") "{lt}" "Continuous")) \'(370 . {lw}) \'(290 . {plot}))))')
            self.raw('(setq *font* (cond ((findfile "IC-isocp.shx") "IC-isocp.shx") ((findfile "isocp.shx") "isocp.shx") ((findfile "iso.shx") "iso.shx") (T "txt.shx")))(lg (list "font" *font*))')
            self.raw('(if (not (tblsearch "STYLE" "ISO")) (mk (list \'(0 . "STYLE") \'(100 . "AcDbSymbolTableRecord") '
                     '\'(100 . "AcDbTextStyleTableRecord") \'(2 . "ISO") \'(70 . 0) \'(40 . 0.0) \'(41 . 1.0) \'(50 . 0.0) '
                     '\'(71 . 0) \'(42 . 2.5) (cons 3 *font*) \'(4 . ""))))')
            # dimension styles: all dimensions are in paper space with explicit values -> DIMLFAC 1
            base = {"DIMTXSTY": '"ISO"', "DIMTXT": 2.5, "DIMASZ": 2.5, "DIMEXE": 1.25, "DIMEXO": 0.625, "DIMGAP": 0.625,
                    "DIMDLI": 3.75, "DIMDEC": 2, "DIMZIN": 8, "DIMDSEP": '"."', "DIMTAD": 1, "DIMTIH": 0, "DIMTOH": 0,
                    "DIMSCALE": 1.0, "DIMATFIT": 3, "DIMTMOVE": 0, "DIMCLRD": 256, "DIMCLRE": 256, "DIMCLRT": 256,
                    "DIMLWD": -1, "DIMLWE": -1, "DIMADEC": 0, "DIMAUNIT": 0, "DIMCEN": 0, "DIMLFAC": 1.0}
            for k, v in base.items():
                self.raw(f'(setvar "{k}" {v})')
            for s, n in SCALES.items():
                self.raw(f'(if (tblsearch "DIMSTYLE" "{n}") (vl-cmdf "_.-DIMSTYLE" "_S" "{n}" "_Y") (vl-cmdf "_.-DIMSTYLE" "_S" "{n}"))')
            self.raw('(setvar "CLAYER" "DIM")')

    # ---------------- entities ----------------
    def _ent(self, items, tag=None, var=None):
        self.raw("(mk '(" + " ".join(items) + "))" + (f'(tag {lstr(tag)})' if tag else "") +
                 (f"(setq {var} (entlast))" if var else ""))

    def _common(self, typ, lay, lt=None, color=None):
        it = [f'(0 . "{typ}")', '(100 . "AcDbEntity")']
        if self.cur not in NONPAPER and not self.block:
            it += ['(67 . 1)', f'(410 . {lstr(self.cur)})']
        it.append(f'(8 . "{lay}")')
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

    # ---------------- dimensions (commands, paper space) ----------------
    def dim(self, style, a, b, loc, kind="H", text=None, tag=None):
        cmd = {"H": f'"_.DIMLINEAR" \'{pt(a)} \'{pt(b)} "_H" \'{pt(loc)}',
               "V": f'"_.DIMLINEAR" \'{pt(a)} \'{pt(b)} "_V" \'{pt(loc)}',
               "A": f'"_.DIMALIGNED" \'{pt(a)} \'{pt(b)} \'{pt(loc)}'}[kind]
        self.raw(f'(dimst "{style}")(vl-cmdf {cmd})' + (f"(dimtxt {lstr(text)})" if text else "") +
                 (f'(tag {lstr(tag)})' if tag else ""))

    def dim_ang(self, style, vtx, a, b, loc, text=None):
        self.raw(f'(dimst "{style}")(vl-cmdf "_.DIMANGULAR" "" \'{pt(vtx)} \'{pt(a)} \'{pt(b)} \'{pt(loc)})' +
                 (f"(dimtxt {lstr(text)})" if text else ""))

    def dim_circ(self, style, c, r, pick, loc, dia=True, text=None):
        """Radius / diameter dimension in paper space: drawn on a temporary paper circle that is
        deleted afterwards (the dimension stays, value written explicitly)."""
        var = self.newvar()
        self.circle("DIM", c, r, var=var)
        cmd = "_.DIMDIAMETER" if dia else "_.DIMRADIUS"
        self.raw(f'(dimst "{style}")(vl-cmdf "{cmd}" (list {var} \'{pt(pick)}) \'{pt(loc)})' +
                 (f"(dimtxt {lstr(text)})" if text else "") + f"(entdel {var})")

    # ---------------- assembly ----------------
    def text_all(self):
        o = list(self.bufs["HEAD"]) + ['(lg "blocks")'] + self.bufs["BLOCKS"] + ['(lg "model")'] + self.bufs["MODEL"]
        for sh in self.sheets:
            o.append(f'(lg "sheet {sh.idx}")(mklayout {lstr(sh.name)} {lstr(MEDIA[sh.size])})')
            o += self.bufs.get(sh.name, [])
            o += sh.vp_code
            o.append('(vl-cmdf "_.PSPACE")')
        o.append('(foreach n (list "Layout1" "Layout2" "布局1" "布局2") (vl-catch-all-apply \'vla-Delete (list (vl-catch-all-apply \'vla-Item (list (vla-get-Layouts *doc*) n)))))')
        o += self.bufs["FOOT"]
        return "\n".join(o)

    def footer(self, tags_path):
        with self.at("FOOT"):
            self.raw(f'(setq f (open {lstr(tags_path)} "w"))(foreach tg (reverse *tags*) (write-line (strcat (car tg) "," (cdr tg)) f))(close f)')
            self.raw('(setvar "CTAB" "Model")(vl-cmdf "_.ZOOM" "_E")(lg "done")(close *log*)(princ)')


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
    if ln < 1e-9:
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
    """Part coordinates q -> model space mo + q (geometry) and paper o + s*q (annotations)."""

    def __init__(self, L, sheet, ox, oy, s, win=None, mo=(0.0, 0.0), circ=None, vpwin=None, vp=True,
                 margin=2.0, target="MODEL"):
        self.L, self.sh, self.s = L, sheet, s
        self.ox, self.oy = ox, oy
        self.win, self.mo, self.circ, self.vpwin, self.margin = win, mo, circ, vpwin, margin
        self.target = target
        self.style = SCALES.get(s, "S1")
        self.bb = None
        if vp and sheet is not None:
            sheet.views.append(self)

    # -- mapping
    def m(self, q):
        return (self.ox + self.s * q[0], self.oy + self.s * q[1])

    def g(self, q):
        if self.bb is None:
            self.bb = [q[0], q[1], q[0], q[1]]
        else:
            b = self.bb
            b[0], b[1], b[2], b[3] = min(b[0], q[0]), min(b[1], q[1]), max(b[2], q[0]), max(b[3], q[1])
        return (self.mo[0] + q[0], self.mo[1] + q[1])

    def ring(self, coords):
        return [self.g(q) for q in coords]

    def geo(self):
        return self.L.at(self.target)

    # -- model geometry
    def region(self, poly, lay="OUTLINE", hatch=None, brk=True, tag=None, win="view", lt=None):
        w = self.win if win == "view" else win
        g = poly.intersection(w) if w is not None else poly
        with self.geo():
            for pg in polys_of(g):
                rings = [list(pg.exterior.coords)] + [list(r.coords) for r in pg.interiors]
                for rc in (rings if lay else []):
                    self._outline(rc, w, lay, brk, tag, lt)
                if hatch:
                    pat, ang, sp = hatch[:3]
                    hl = hatch[3] if len(hatch) > 3 else "SECTION_HATCH"
                    sp_model = sp if self.target == "BLOCKS" else sp / self.s
                    self.L.hatch(hl, [self.ring(rc[:-1]) for rc in rings], pat, ang, sp_model)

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
                    wavy(self.L, self.g(a), self.g(b), amp=0.7 / self.s, wl=5.0 / self.s)
            else:
                if not run:
                    run = [a]
                run.append(b)
        if run:
            self.L.pline(lay, self.ring(run), tag=tag, lt=lt)

    def lines(self, lay, pts, closed=False, lt=None, tag=None, paper=False):
        if paper:
            self.L.pline(lay, [self.m(q) for q in pts], closed=closed, lt=lt, tag=tag)
            return
        with self.geo():
            self.L.pline(lay, self.ring(pts), closed=closed, lt=lt, tag=tag)

    def cl(self, a, b, ext=0.0):
        """centre line between part points, extended ext paper-mm beyond both ends"""
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy)
        ux, uy = dx / ln, dy / ln
        e = ext / self.s
        with self.geo():
            self.L.pline("CENTER", [self.g((a[0] - ux * e, a[1] - uy * e)), self.g((b[0] + ux * e, b[1] + uy * e))])

    def circle(self, lay, c, r, **kw):
        with self.geo():
            self.g((c[0] - r, c[1] - r)); self.g((c[0] + r, c[1] + r))
            self.L.circle(lay, self.g(c), r, **kw)

    def arc(self, lay, c, r, a0, a1, **kw):
        with self.geo():
            self.L.arc(lay, self.g(c), r, a0, a1, **kw)

    def insert(self, lay, name, base, rot=0.0, tag=None, mirror=False):
        with self.geo():
            self.L.insert(lay, name, self.g(base), 1.0, rot, tag, sx=-1.0 if mirror else None)

    # -- paper annotations
    def mark_circle(self, c, r, lay="THIN"):
        self.L.circle(lay, self.m(c), r * self.s)

    def text(self, q, s, h=2.5, just="L", rot=0, lay="TEXT"):
        self.L.text(lay, self.m(q), h, s, rot, just)

    def dim(self, a, b, loc, kind="H", text=None, tag=None):
        """Dimension at true size, written explicitly (2 decimals max)."""
        d = {"H": abs(b[0] - a[0]), "V": abs(b[1] - a[1]), "A": math.hypot(b[0] - a[0], b[1] - a[1])}[kind]
        val = fmtv(d)
        text = val if text is None else text.replace("<>", val)
        self.L.dim(self.style, self.m(a), self.m(b), self.m(loc), kind, text, tag)

    def dim_ang(self, vtx, a, b, loc, text=None):
        self.L.dim_ang(self.style, self.m(vtx), self.m(a), self.m(b), self.m(loc), text)

    def dim_circ(self, c, r, ang, loc, dia=True, text=None):
        val = fmtv(2 * r if dia else r)
        t = (("%%c" if dia else "R") + val) if text is None else text.replace("<>", val)
        pick = (c[0] + r * math.cos(math.radians(ang)), c[1] + r * math.sin(math.radians(ang)))
        self.L.dim_circ(self.style, self.m(c), r * self.s, self.m(pick), self.m(loc), dia, t)

    def title(self, q, s, sub=None):
        self.title_p(self.m(q), s, sub)

    def title_p(self, p, s, sub=None):
        self.L.text("TEXT", p, 5.0, s, 0, "C")
        if sub:
            self.L.text("TEXT", (p[0], p[1] - 6), 3.5, sub, 0, "C")

    # -- viewport
    def vp_lisp(self):
        s = self.s
        if self.circ is not None:
            (cx, cy), r = self.circ
            pc = self.m((cx, cy))
            return f"(mkvpc {fnum(pc[0])} {fnum(pc[1])} {fnum(r * s)} {fnum(self.mo[0] + cx)} {fnum(self.mo[1] + cy)} {fnum(s)})"
        if self.vpwin is not None:
            x0, y0, x1, y1 = self.vpwin.bounds
            mg = 0.0
        elif self.win is not None:
            x0, y0, x1, y1 = self.win.bounds
            mg = 1.0 / s
        elif self.bb is not None:
            x0, y0, x1, y1 = self.bb
            mg = self.margin / s
        else:
            return None
        x0, y0, x1, y1 = x0 - mg, y0 - mg, x1 + mg, y1 + mg
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        pc = self.m((cx, cy))
        return (f"(mkvp {fnum(pc[0])} {fnum(pc[1])} {fnum((x1 - x0) * s)} {fnum((y1 - y0) * s)} "
                f"{fnum(self.mo[0] + cx)} {fnum(self.mo[1] + cy)} {fnum(s)})")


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
        L.text("TEXT", (at[0] + (1 if right else -1) * 0.5, at[1] + 0.8 - i * (h * 1.6)),
               h, s, 0, "L" if right else "R")


REVISIONS = [("A", "2026-12-12", "First issue"),
             ("B", "2026-12-12", "Model/layout structure; open points of rev A closed (see notes)")]


class Sheet:
    def __init__(self, L, idx, title, drawing_no, scale_txt, total, size="A3", name=None):
        self.L, self.idx, self.size = L, idx, size
        self.W, self.H = SIZES[size]
        self.x0, self.y0 = 0.0, 0.0
        self.title, self.no, self.scale_txt, self.total = title, drawing_no, scale_txt, total
        self.name = name or f"{idx:02d} {title.split(',')[0]}"[:28]
        self.views = []
        self.vp_code = []
        L.sheets.append(self)
        L.cur = self.name
        L.bufs.setdefault(self.name, [])

    def P(self, x, y):
        return (x, y)

    def finish(self):
        for v in self.views:
            c = v.vp_lisp()
            if c:
                self.vp_code.append(c)

    def frame(self, date, extra=None):
        L, W, H = self.L, self.W, self.H
        L.pline("THIN", [(0, 0), (W, 0), (W, H), (0, H)], closed=True)                 # trimmed sheet edge
        L.pline("TITLE", [(20, 10), (W - 10, 10), (W - 10, H - 10), (20, H - 10)], closed=True)   # ISO 5457
        L.pline("TITLE", [(W / 2, H - 10), (W / 2, H - 5)]); L.pline("TITLE", [(W / 2, 5), (W / 2, 10)])
        L.pline("TITLE", [(W - 10, H / 2), (W - 5, H / 2)]); L.pline("TITLE", [(15, H / 2), (20, H / 2)])
        x0, y0 = W - 190, 10
        L.pline("TITLE", [(x0, y0), (W - 10, y0), (W - 10, y0 + 45), (x0, y0 + 45)], closed=True)
        for y in (y0 + 9, y0 + 18, y0 + 27, y0 + 36):
            L.pline("THIN", [(x0, y), (W - 10, y)])
        for x, ys in ((x0 + 45, (y0 + 9, y0 + 27)), (x0 + 90, (y0 + 9, y0 + 27)), (x0 + 135, (y0 + 9, y0 + 27)),
                      (x0 + 112, (y0 + 36, y0 + 45)), (x0 + 135, (y0, y0 + 9))):
            L.pline("THIN", [(x, ys[0]), (x, ys[1])])
        T = lambda x, y, s, h=2.5: L.text("TEXT", (x, y), h, s)
        lab = lambda x, y, s: L.text("TEXT", (x, y), 1.8, s)
        lab(x0 + 1, y0 + 43, "Project"); T(x0 + 2, y0 + 37.8, "TAKE FIVE wind sensor", 3.5)
        lab(x0 + 113, y0 + 43, "Drawing no."); T(x0 + 114, y0 + 37.8, self.no, 3.5)
        lab(x0 + 1, y0 + 34, "Title"); T(x0 + 2, y0 + 28.6, self.title, 3.5)
        lab(x0 + 1, y0 + 25, "Scale"); T(x0 + 2, y0 + 19.8, self.scale_txt)
        lab(x0 + 46, y0 + 25, "Rev"); T(x0 + 47, y0 + 19.8, REVISIONS[-1][0])
        lab(x0 + 91, y0 + 25, "Date"); T(x0 + 92, y0 + 19.8, date)
        lab(x0 + 136, y0 + 25, "Sheet"); T(x0 + 137, y0 + 19.8, f"{self.idx} / {self.total}")
        lab(x0 + 1, y0 + 16, "Units / size"); T(x0 + 2, y0 + 10.8, f"mm, {self.size}")
        lab(x0 + 46, y0 + 16, "General tol."); T(x0 + 47, y0 + 10.8, "ISO 2768-m")
        lab(x0 + 91, y0 + 16, "Drawn / checked"); T(x0 + 92, y0 + 10.8, "JL / -")
        lab(x0 + 1, y0 + 7, "Standards"); T(x0 + 2, y0 + 2, "ISO 128, ISO 129-1, ISO 5457, ISO 7200", 2.2)
        lab(x0 + 136, y0 + 16, "Material"); T(x0 + 137, y0 + 10.8, extra or "see parts list")
        cx, cy = x0 + 160, y0 + 4.5                     # first-angle projection symbol (ISO 5456-2)
        L.pline("THIN", [(cx - 8, cy - 2.4), (cx - 1.6, cy - 1.2), (cx - 1.6, cy + 1.2), (cx - 8, cy + 2.4)], closed=True)
        L.circle("THIN", (cx + 4.8, cy), 2.4); L.circle("THIN", (cx + 4.8, cy), 1.2)
        # revision block above the title block
        table(L, x0, y0 + 45 + 5 + 5 * len(REVISIONS), [("Rev", 10), ("Date", 24), ("Change", 146)],
              [list(r) for r in REVISIONS], h=2.0, rowh=5.0, header_h=5.0)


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
        if t:
            L.text("TEXT", (cx + 1.0, y - header_h / 2), h, t, 0, "ML")
        for j, r in enumerate(rows):
            L.text("TEXT", (cx + 1.0, y - header_h - j * rowh - rowh / 2), h, str(r[i]), 0, "ML")
        cx += w
    return H
