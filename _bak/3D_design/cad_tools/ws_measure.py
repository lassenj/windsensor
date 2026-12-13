"""Generate measure.lsp: clearance measurement inside ZWCAD on the drawn geometry.

For each pair of tagged part outlines (section A-A 5:1 and the 1:1 view on sheet 1),
ZWCAD computes the minimum distance with vlax-curve-getClosestPointTo (vertices of A to
curves of B and vice versa; circles/arcs sampled every 0.5 deg). Block references are
exploded to temporary copies, measured and deleted. Result / view scale = model mm.
"""
import os
from ws_draft import lstr, fnum

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
# rev B: geometry is at true size in model space, A-A at the origin -> scale 1

# name, A tag, B tag, view scale, spec value (text), note
PAIRS = [
    ("Vane hub bore to tube (radial)", "vane_outline", "tube", 1, "0.30", "spec sec. 2"),
    ("Cup hub bore to tube (radial)", "cup_outline", "tube", 1, "0.30", "spec sec. 2"),
    ("Vane hub to cup hub (axial)", "vane_outline", "cup_outline", 1, "1.0", "spec sec. 2"),
    ("Thrust washer to ring magnet (axial)", "washer", "ring", 1, "0.5", "spec sec. 2"),
    ("Counterweight to cup sweep", "sv_vane", "sweep", 1, ">= 6", "spec sec. 2 (1:1 view)"),
    ("TMAG5273 top to cap underside", "tmag", "body", 1, "-", "static"),
    ("Disc PCB to body (stop ring)", "disc", "body", 1, "0 (contact)", "located on stop ring"),
    ("Washer bore to tube (radial)", "washer", "tube", 1, "-", "washer fixed"),
    ("Ring magnet bore to tube (radial)", "ring", "tube", 1, "-", "rotating"),
    ("Speed magnet to tube (radial)", "smag", "tube", 1, "-", "rotating"),
    ("Speed magnet to upper cup sleeve", "smag", "csl2", 1, "-", "same part"),
    ("DRV5032 face to speed magnet", "drv", "smag", 1, "-", "sensing gap"),
    ("Tube top to jewel (axial)", "tube", "jewel", 1, "-", "rotating"),
    ("Pivot tip to jewel recess", "pin", "jewel", 1, "0 (contact)", "pivot"),
    ("Sleeve bore to tube (radial)", "vsl1", "tube", 1, "0 (running fit)", "bearing"),
    ("Vane hub to body top (axial)", "vane_outline", "body", 1, "0.8 (washer)", "rotating"),
    ("Speed magnet to lower cup sleeve", "smag", "csl1", 1, "-", "same part"),
    ("Ring magnet to lower vane sleeve", "ring", "vsl1", 1, "-", "same part, roof"),
]
# point-to-curve: name, model point (x, z), B tag, spec
POINTS = [("Pin shoulder to jewel face (axial)", (1.25, 29.9), "jewel", "0.5")]


def build():
    o = []
    o.append('(vl-load-com)')
    o.append(f'(setq *mf* (open {lstr(os.path.join(OUT, "measure.csv").replace(chr(92), "/"))} "w"))')
    o.append('(write-line "clearance,measured_mm,spec,note,raw_sheet_mm,scale" *mf*)')
    o.append(r'''
(setq *tmp* nil)
(defun ents-of (nm / r) (foreach tg *tags* (if (= (car tg) nm) (setq r (cons (handent (cdr tg)) r)))) r)
(defun curves-of (nm / r o lst)
  (foreach e (ents-of nm)
    (setq o (vlax-ename->vla-object e))
    (if (= (vla-get-ObjectName o) "AcDbBlockReference")
      (progn
        (setq lst (vlax-safearray->list (vlax-variant-value (vla-Explode o))))
        (foreach x lst
          (setq *tmp* (cons x *tmp*))
          (if (member (vla-get-ObjectName x) '("AcDbPolyline" "AcDbLine" "AcDbArc" "AcDbCircle"))
            (setq r (cons x r)))))
      (if (member (vla-get-ObjectName o) '("AcDbPolyline" "AcDbLine" "AcDbArc" "AcDbCircle"))
        (setq r (cons o r)))))
  r)
(defun verts (o / n i r L d)
  (cond
    ((= (vla-get-ObjectName o) "AcDbPolyline")
      (setq n (fix (+ 0.5 (vlax-curve-getEndParam o))) i 0)
      (while (<= i n) (setq r (cons (vlax-curve-getPointAtParam o (float i)) r) i (1+ i))))
    ((= (vla-get-ObjectName o) "AcDbLine")
      (setq r (list (vlax-curve-getStartPoint o) (vlax-curve-getEndPoint o))))
    (T (setq L (vlax-curve-getDistAtParam o (vlax-curve-getEndParam o)) d 0.0)
       (while (<= d L) (setq r (cons (vlax-curve-getPointAtDist o d) r) d (+ d (/ L 720.0))))))
  (vl-remove nil r))
(defun mind1 (A B / m p q dd)
  (setq m 1e99)
  (foreach a A (foreach p (verts a) (foreach b B
     (setq q (vlax-curve-getClosestPointTo b p))
     (if q (progn (setq dd (distance p q)) (if (< dd m) (setq m dd))))))) m)
(defun mind (A B) (min (mind1 A B) (mind1 B A)))
(defun ptd (p B / m q dd) (setq m 1e99)
  (foreach b B (setq q (vlax-curve-getClosestPointTo b p)) (if q (progn (setq dd (distance p q)) (if (< dd m) (setq m dd))))) m)
(defun rep (nm d sc spec note)
  (write-line (strcat "\"" nm "\"," (rtos (/ d sc) 2 3) ",\"" spec "\",\"" note "\"," (rtos d 2 4) "," (rtos sc 2 0)) *mf*))
''')
    for nm, a, b, sc, spec, note in PAIRS:
        o.append(f'(setq A (curves-of {lstr(a)}) B (curves-of {lstr(b)}))'
                 f'(if (and A B) (rep {lstr(nm)} (mind A B) {sc}.0 {lstr(spec)} {lstr(note)}) '
                 f'(write-line (strcat {lstr(nm)} ",MISSING") *mf*))')
    for nm, (x, z), b, spec in POINTS:
        o.append(f'(setq B (curves-of {lstr(b)}))(rep {lstr(nm)} (ptd (list {fnum(x)} {fnum(z)} 0.0) B) 1.0 {lstr(spec)} "point query")')
    o.append('(foreach x *tmp* (vla-Delete x))(setq *tmp* nil)(close *mf*)(princ)')
    p = os.path.join(OUT, "measure.lsp")
    open(p, "w", encoding="utf-8").write("\n".join(o))
    print(p)


if __name__ == "__main__":
    build()
