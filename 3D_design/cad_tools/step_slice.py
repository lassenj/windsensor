"""Slice the STEP assemblies with planes (OCP) -> JSON polylines per product.
Used for the locked REFERENCE layer and for the automatic geometry check.
usage: python step_slice.py <step> <out.json> <plane> ...   plane = y0 | z<value>
"""
import sys, json
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence
from OCP.TDataStd import TDataStd_Name
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln, gp_Pnt, gp_Dir
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box


def load(path):
    doc = TDocStd_Document(TCollection_ExtendedString("doc"))
    r = STEPCAFControl_Reader()
    r.SetNameMode(True)
    r.ReadFile(path)
    r.Transfer(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    free = TDF_LabelSequence()
    st.GetFreeShapes(free)
    out = []

    def name_of(lab):
        n = TDataStd_Name()
        if lab.FindAttribute(TDataStd_Name.GetID_s(), n):
            return n.Get().ToExtString()
        return "?"

    def walk(lab, loc_shape=None):
        comps = TDF_LabelSequence()
        st.GetComponents_s(lab, comps)
        if comps.Length() == 0:
            return
        for i in range(1, comps.Length() + 1):
            c = comps.Value(i)
            shp = st.GetShape_s(c)          # located shape
            ref = c
            from OCP.TDF import TDF_Label
            r_ = TDF_Label()
            if st.GetReferredShape_s(c, r_):
                ref = r_
            nm = name_of(ref)
            sub = TDF_LabelSequence()
            st.GetComponents_s(ref, sub)
            if sub.Length():
                walk(ref)
            else:
                out.append((nm, shp))

    for i in range(1, free.Length() + 1):
        walk(free.Value(i))
    return out


def section(shape, plane):
    if plane == "y0":
        pl = gp_Pln(gp_Pnt(0, 0, 0), gp_Dir(0, 1, 0))
    else:
        pl = gp_Pln(gp_Pnt(0, 0, float(plane[1:])), gp_Dir(0, 0, 1))
    sec = BRepAlgoAPI_Section(shape, pl)
    sec.Build()
    polys = []
    ex = TopExp_Explorer(sec.Shape(), TopAbs_EDGE)
    while ex.More():
        e = TopoDS.Edge_s(ex.Current())
        c = BRepAdaptor_Curve(e)
        d = GCPnts_QuasiUniformDeflection(c, 0.005)
        pts = []
        for k in range(1, d.NbPoints() + 1):
            p = d.Value(k)
            pts.append((round(p.X(), 4), round(p.Y(), 4), round(p.Z(), 4)))
        if len(pts) >= 2:
            polys.append(pts)
        ex.Next()
    return polys


if __name__ == "__main__":
    src, dst, planes = sys.argv[1], sys.argv[2], sys.argv[3:]
    parts = load(src)
    res = {}
    for nm, shp in parts:
        bb = Bnd_Box()
        BRepBndLib.Add_s(shp, bb)
        x0, y0, z0, x1, y1, z1 = bb.Get()
        res[nm] = {"bbox": [round(v, 4) for v in (x0, y0, z0, x1, y1, z1)]}
        for pl in planes:
            res[nm][pl] = section(shp, pl)
    json.dump(res, open(dst, "w"))
    for nm in res:
        print(nm, res[nm]["bbox"], {pl: len(res[nm][pl]) for pl in planes})
