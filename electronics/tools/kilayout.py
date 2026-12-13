"""Shared board-layout machinery for the layout scripts (run with KiCad's Python: pcbnew + numpy).

A board is a W x H rectangle; board coordinates have their origin at the top edge in the middle, x to the right,
y down. KiCad position = (OX + x, OY + y). A subclass gives PLACE / ORDER / AUTO_ORIENT and may add fixed copper
(fixed_routes) and router keep-outs (keepouts); run() does the rest: place, route (tools/kipcb.py), GND fill,
DRC with schematic parity, and removal of leftover vias/tracks.
"""
import json
import os
import subprocess
from pathlib import Path

import pcbnew

import kipcb
import kisch

mm = pcbnew.FromMM
OX, OY = 100.0, 100.0


def V(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def local(p):
    return round(pcbnew.ToMM(p.x) - OX, 4), round(pcbnew.ToMM(p.y) - OY, 4)


def fp_path(fpid):
    lib, name = fpid.split(":")
    if lib == "tern":
        return str(Path(__file__).resolve().parent.parent / "lib" / "tern.pretty"), name
    return str(kisch.kicad_dir() / "share/kicad/footprints" / f"{lib}.pretty"), name


def run_cli(*args):
    env = dict(os.environ)
    env.setdefault("KICAD_DOCUMENTS_HOME", str(Path(__file__).resolve().parent / ".kicad_docs"))
    cli = str(kisch.kicad_dir() / "bin" / ("kicad-cli.exe" if os.name == "nt" else "kicad-cli"))
    r = subprocess.run([cli, *args], capture_output=True, text=True, env=env)
    return r.returncode, "\n".join(l for l in (r.stdout + r.stderr).splitlines() if "couldn't be created" not in l)


def dangling_end(board, t):
    """True if one end of track t touches no other copper of its net"""
    for end in (t.GetStart(), t.GetEnd()):
        hit = False
        for o in board.GetTracks():
            if o is t or o.GetNetCode() != t.GetNetCode():
                continue
            if o.GetClass() == "PCB_VIA" and (o.GetPosition() - end).EuclideanNorm() < pcbnew.FromMM(0.3) or \
               o.GetClass() == "PCB_TRACK" and o.GetLayer() == t.GetLayer() and o.HitTest(end, 0):
                hit = True
                break
        if not hit:
            for fp in board.Footprints():
                for pd in fp.Pads():
                    if pd.GetNetCode() == t.GetNetCode() and pd.IsOnLayer(t.GetLayer()) and pd.HitTest(end):
                        hit = True
        if not hit:
            return True
    return False


class Layout:
    W = H = None                       # board size, mm
    THICKNESS = 1.6
    TRACK, VIA_D, VIA_DRILL, CLEAR = 0.15, 0.6, 0.3, 0.15
    EDGE = 0.3                         # router: track centre to board edge
    LAYER_COST = (1.6, 1.0)            # router: front, back
    VIA_COST = 1.2
    PLACE = {}                         # ref -> (x, y, rotation deg, "F"/"B")
    ORDER = []                         # nets in routing order, GND last
    AUTO_ORIENT = {}                   # 2-pin ref -> net whose pad goes left (or up)
    FILL = (pcbnew.B_Cu,)              # GND zone layers
    SILK_TO_FAB = True                 # small boards: no silkscreen

    def __init__(self, sch, out_dir):
        self.sch, self.out_dir = sch, Path(out_dir)
        self.board = pcbnew.BOARD()
        self.nets, self.netid = {}, {}
        for i, n in enumerate(sorted(self.sch.nets), 1):
            ni = pcbnew.NETINFO_ITEM(self.board, "/" + n)       # schematic local labels -> /NAME
            self.board.Add(ni)
            self.nets[n], self.netid[n] = ni, i
        self.pin_net = {(r, p): n for n, rp in self.sch.nets.items() for r, p in rp}
        self.lib_of = {p[0]: self.sch.libs[p[3]] for p in self.sch.parts}
        self.fps = {}
        self.fixed = []                     # (net, layer, [(x, y), ...]) and (net, "via", (x, y))

    # ------------------------------------------------------------ board
    def rules(self):
        bds = self.board.GetDesignSettings()
        bds.m_MinClearance = mm(0.127)
        bds.m_TrackMinWidth = mm(0.127)
        bds.m_ViasMinSize = mm(0.5)
        bds.m_MinThroughDrill = mm(0.3)
        bds.m_CopperEdgeClearance = mm(0.2)
        bds.m_HoleClearance = mm(0.2)
        bds.m_HoleToHoleMin = mm(0.25)
        bds.SetBoardThickness(mm(self.THICKNESS))
        nc = bds.m_NetSettings.GetDefaultNetclass()
        nc.SetClearance(mm(self.CLEAR))
        nc.SetTrackWidth(mm(self.TRACK))
        nc.SetViaDiameter(mm(self.VIA_D))
        nc.SetViaDrill(mm(self.VIA_DRILL))

    def corners(self):
        W, H = self.W, self.H
        return [(-W / 2, 0), (W / 2, 0), (W / 2, H), (-W / 2, H)]

    def outline(self):
        pts = self.corners()
        for a, b in zip(pts, pts[1:] + pts[:1]):
            s = pcbnew.PCB_SHAPE(self.board)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(V(*a))
            s.SetEnd(V(*b))
            s.SetLayer(pcbnew.Edge_Cuts)
            s.SetWidth(mm(0.05))
            self.board.Add(s)

    def place(self):
        parts = {p[0]: p for p in self.sch.parts}
        for ref, (x, y, rot, side) in self.PLACE.items():
            _, val, fpid, _, _, _ = parts[ref]
            fp = pcbnew.FootprintLoad(*fp_path(fpid))
            fp.SetFPID(pcbnew.LIB_ID(*fpid.split(":")))
            fp.SetReference(ref)
            fp.SetValue(val)
            fp.SetPath(pcbnew.KIID_PATH("/" + self.sch.sym_uuid(ref)))
            self.board.Add(fp)
            fp.SetPosition(V(x, y))
            if side == "B":
                fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            fp.SetOrientationDegrees(rot)
            fp.Reference().SetVisible(not self.SILK_TO_FAB)
            for k, v in parts[ref][5].items():
                fp.SetField(k, v)
                fp.GetField(k).SetVisible(False)
            if self.SILK_TO_FAB:
                for gi in list(fp.GraphicalItems()):           # (removing items breaks the Python binding)
                    if gi.GetLayer() == pcbnew.F_SilkS:
                        gi.SetLayer(pcbnew.F_Fab)
                    elif gi.GetLayer() == pcbnew.B_SilkS:
                        gi.SetLayer(pcbnew.B_Fab)
            if ref in self.AUTO_ORIENT:
                self.orient(fp, ref, self.AUTO_ORIENT[ref])
            for pad in fp.Pads():
                n = self.pin_net.get((ref, pad.GetNumber()))
                if n:
                    pad.SetNet(self.nets[n])
                elif pad.GetNumber() in self.lib_of[ref].pins:       # same name as KiCad gives unconnected pins
                    pin = self.lib_of[ref].pins[pad.GetNumber()][3].replace("/", "{slash}")
                    ni = pcbnew.NETINFO_ITEM(self.board, f"unconnected-({ref}-{pin}-Pad{pad.GetNumber()})")
                    self.board.Add(ni)
                    pad.SetNet(ni)
            self.fps[ref] = fp
        missing = {p[0] for p in self.sch.parts} - set(self.PLACE)
        if missing:
            raise SystemExit(f"not placed: {sorted(missing)}")

    def orient(self, fp, ref, left_net):
        """2-pin part: turn it so that the pad on left_net is the left one (or the upper one if vertical)"""
        base = fp.GetOrientationDegrees()
        for add in (0, 180):
            fp.SetOrientationDegrees(base + add)
            p = {self.pin_net.get((ref, pd.GetNumber())): local(pd.GetPosition()) for pd in fp.Pads()}
            a = p[left_net]
            b = [v for k, v in p.items() if k != left_net][0]
            if (a[0] < b[0] - 0.01) or (abs(a[0] - b[0]) < 0.01 and a[1] < b[1]):
                return

    def pad(self, ref, num):
        return local(self.fps[ref].FindPadByNumber(num).GetPosition())

    def pad_on(self, ref, net):
        """position of the pad of ref on net (first one)"""
        for pd in self.fps[ref].Pads():
            if self.pin_net.get((ref, pd.GetNumber())) == net:
                return local(pd.GetPosition())
        raise KeyError((ref, net))

    # ------------------------------------------------------------ fixed copper (subclasses)
    def fixed_routes(self):
        pass

    def keepouts(self, R):
        pass

    def track(self, net, layer, pts):
        # keep 0/45/90 deg: snap a nearly straight piece (pads a few 0.01 mm off line) to the exact line
        pts = [tuple(p) for p in pts]
        for k in range(1, len(pts)):
            (x0, y0), (x1, y1) = pts[k - 1], pts[k]
            if 0 < abs(x1 - x0) < 0.05:
                pts[k] = (x0, y1)
            elif 0 < abs(y1 - y0) < 0.05:
                pts[k] = (x1, y0)
        self.fixed.append((net, layer, pts))

    def via(self, net, p):
        self.fixed.append((net, "via", p))

    # ------------------------------------------------------------ write copper
    def add_track(self, net, L, a, b):
        t = pcbnew.PCB_TRACK(self.board)
        t.SetStart(V(*a))
        t.SetEnd(V(*b))
        t.SetWidth(mm(self.TRACK))
        t.SetLayer(pcbnew.F_Cu if L in (0, "F") else pcbnew.B_Cu)
        t.SetNet(self.nets[net])
        self.board.Add(t)

    def add_via(self, net, p):
        for t in self.board.GetTracks():                    # never two vias on the same spot
            if t.GetClass() == "PCB_VIA" and t.GetPosition() == V(*p):
                return
        v = pcbnew.PCB_VIA(self.board)
        self.board.Add(v)
        v.SetPosition(V(*p))
        v.SetDrill(mm(self.VIA_DRILL))
        try:
            v.SetWidth(mm(self.VIA_D))
        except TypeError:
            v.SetWidth(pcbnew.F_Cu, mm(self.VIA_D))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(self.nets[net])

    # ------------------------------------------------------------ routing
    def route(self):
        W, H = self.W, self.H
        R = kipcb.Router(-W / 2, 0, W / 2, H, g=0.05, clearance=self.CLEAR, track=self.TRACK, via_d=self.VIA_D,
                         edge=self.EDGE, layer_cost=self.LAYER_COST, via_cost=self.VIA_COST)
        items = {n: [] for n in self.nets}               # net -> [(layers, shape)]
        for ref, fp in self.fps.items():
            for pad in fp.Pads():
                bb = pad.GetBoundingBox()
                (x0, y0), (x1, y1) = local(bb.GetOrigin()), local(bb.GetEnd())
                if pad.GetShape(pcbnew.F_Cu) == pcbnew.PAD_SHAPE_CIRCLE:
                    shape = ("circle", (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2)
                else:
                    shape = ("rect", (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2)
                layers = tuple(L for L, kl in ((0, pcbnew.F_Cu), (1, pcbnew.B_Cu)) if pad.IsOnLayer(kl))
                net = pad.GetNetname().lstrip("/")
                R.add(self.netid.get(net, 0), layers, shape, no_via=True)
                if net in items:
                    items[net].append((layers, shape))
        for f in self.fixed:
            net, kind, geo = f
            if kind == "via":
                shape, layers = ("circle", geo[0], geo[1], self.VIA_D / 2), (0, 1)
                R.add(self.netid[net], layers, shape, hole=self.VIA_DRILL + 0.3)
                items[net].append((layers, shape))
                self.add_via(net, geo)
            else:
                L = 0 if kind == "F" else 1
                for a, b in zip(geo, geo[1:]):
                    shape = ("seg", a[0], a[1], b[0], b[1], self.TRACK / 2)
                    R.add(self.netid[net], (L,), shape)
                    items[net].append(((L,), shape))
                    self.add_track(net, kind, a, b)
        self.keepouts(R)
        self.R, self.items = R, items
        report = {}
        for net in self.ORDER:
            masks = [R.item_mask(layers, shape) for layers, shape in items[net]]
            report[net] = self.join(net, masks)
            print(f"  {net:8s} connections {report[net][0]}, unrouted islands {report[net][1]}")
        return report

    def join(self, net, masks):
        """connect all pieces (bool masks) of a net: biggest piece first, then always the nearest other piece"""
        R, nid = self.R, self.netid[net]
        islands = []
        for m in masks:
            m = m.copy()
            hit = [k for k, isl in enumerate(islands) if (isl & m).any()]
            for k in sorted(hit, reverse=True):
                m |= islands.pop(k)
            islands.append(m)
        islands.sort(key=lambda m: -int(m.sum()))
        tree = islands.pop(0)
        done = 0
        while islands:
            src = islands[0].copy()
            for isl in islands[1:]:
                src |= isl
            res = R.route(nid, src, tree)
            if res is None:
                import numpy as np
                for isl in islands:
                    L, j, i = np.nonzero(isl)
                    print(f"    {net}: not joined: x {self.R.xs[i].min():.2f}..{self.R.xs[i].max():.2f}, "
                          f"y {self.R.ys[j].min():.2f}..{self.R.ys[j].max():.2f}, layers {sorted(set(L.tolist()))}")
                return done, len(islands)
            k = next(k for k, isl in enumerate(islands) if isl[res[0]])
            tracks, vias = R.to_geometry(nid, res)
            for L, a, b in tracks:
                R.add(nid, (L,), ("seg", a[0], a[1], b[0], b[1], self.TRACK / 2))
                self.add_track(net, L, a, b)
                tree |= R.item_mask((L,), ("seg", a[0], a[1], b[0], b[1], self.TRACK / 2))
            for v in vias:
                R.add(nid, (0, 1), ("circle", v[0], v[1], self.VIA_D / 2), hole=self.VIA_DRILL + 0.3)
                self.add_via(net, v)
                tree |= R.item_mask((0, 1), ("circle", v[0], v[1], self.VIA_D / 2))
            tree |= islands.pop(k)
            done += 1
        return done, 0

    # ------------------------------------------------------------ GND fill
    def zone_pieces(self):
        """grid masks of the filled GND zone pieces (filled polygons are fractured: outlines only)"""
        import numpy as np
        R, out = self.R, []
        X, Y = np.meshgrid(R.xs, R.ys)
        for layer in self.FILL:
            L = 0 if layer == pcbnew.F_Cu else 1
            for z in self.board.Zones():
                if z.GetNetname().lstrip("/") != "GND" or not z.IsOnLayer(layer):
                    continue
                ps = z.GetFilledPolysList(layer)
                for i in range(ps.OutlineCount()):
                    ol = ps.Outline(i)
                    pts = [local(ol.CPoint(j)) for j in range(ol.PointCount())]
                    inside = np.zeros(X.shape, bool)
                    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                        c = ((y1 > Y) != (y2 > Y)) & (X < (x2 - x1) * (Y - y1) / ((y2 - y1) or 1e-12) + x1)
                        inside ^= c
                    m = np.zeros((2, R.ny, R.nx), bool)
                    m[L] = inside
                    out.append(m)
        return out

    def stitch_gnd(self):
        """join zone pieces that ended up separated by tracks, then fill again"""
        masks = [self.R.item_mask(l, s) for l, s in self.items["GND"]] + self.zone_pieces()
        done, fail = self.join("GND", masks)
        print(f"  GND fill pieces joined {done}, still separate {fail}")
        self.board.BuildConnectivity()
        pcbnew.ZONE_FILLER(self.board).Fill(self.board.Zones())

    def gnd_fill(self):
        for layer in self.FILL:
            z = pcbnew.ZONE(self.board)
            z.SetLayer(layer)
            z.SetNet(self.nets["GND"])
            ol = z.Outline()
            ol.NewOutline()
            for x, y in self.corners():
                ol.Append(mm(OX + x), mm(OY + y))
            z.SetLocalClearance(mm(0.2))
            z.SetMinThickness(mm(0.2))
            z.SetThermalReliefGap(mm(0.2))
            z.SetThermalReliefSpokeWidth(mm(0.25))
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
            self.board.Add(z)
        self.board.BuildConnectivity()
        pcbnew.ZONE_FILLER(self.board).Fill(self.board.Zones())

    # ------------------------------------------------------------ DRC
    def drc(self, pcb):
        run_cli("pcb", "drc", "--severity-all", "--schematic-parity", "--format", "json",
                "-o", str(self.out_dir / "out" / "drc.json"), str(pcb))
        return json.loads((self.out_dir / "out" / "drc.json").read_text(encoding="utf-8"))

    def run(self, name):
        self.rules()
        self.outline()
        self.place()
        self.fixed_routes()
        report = self.route()
        self.gnd_fill()
        self.stitch_gnd()
        out = self.out_dir / f"{name}.kicad_pcb"
        pcbnew.SaveBoard(str(out), self.board)
        (self.out_dir / "out").mkdir(exist_ok=True)
        d = self.drc(out)
        # leftovers: vias the router made redundant and track ends that lead nowhere; remove, check again
        for _ in range(4):
            bad = [(v["type"], v["items"][0]["pos"]) for v in d.get("violations", [])
                   if v["type"] in ("via_dangling", "track_dangling")]
            if not bad:
                break
            n_unc = len(d.get("unconnected_items", []))
            at = lambda q, p: abs(pcbnew.ToMM(q.x) - p["x"]) < 1e-3 and abs(pcbnew.ToMM(q.y) - p["y"]) < 1e-3
            gone = 0
            for t in list(self.board.GetTracks()):
                for kind, p in bad:
                    if kind == "via_dangling" and t.GetClass() == "PCB_VIA" and at(t.GetPosition(), p) or \
                       kind == "track_dangling" and t.GetClass() == "PCB_TRACK" and \
                       (at(t.GetStart(), p) or at(t.GetEnd(), p)) and dangling_end(self.board, t):
                        self.board.Remove(t)
                        gone += 1
                        break
            self.board.BuildConnectivity()
            pcbnew.ZONE_FILLER(self.board).Fill(self.board.Zones())
            pcbnew.SaveBoard(str(out), self.board)
            d = self.drc(out)
            print(f"removed {gone} leftover via(s)/track(s); unconnected {n_unc} -> "
                  f"{len(d.get('unconnected_items', []))}")
        viol = d.get("violations", [])
        unc = d.get("unconnected_items", [])
        par = d.get("schematic_parity", [])
        kinds = {}
        for v in viol:
            kinds[v["type"]] = kinds.get(v["type"], 0) + 1
        print(f"DRC: {len(viol)} violations {kinds}, {len(unc)} unconnected, {len(par)} parity")
        return report, d
