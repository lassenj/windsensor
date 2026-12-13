"""PCB-04 head carrier - board layout from the 3D model (run with KiCad's Python, which has pcbnew and numpy):

    set KICAD_DIR=<KiCad installation>
    "%KICAD_DIR%/bin/python.exe" layout.py

Board 14.2 x 23.6 x 0.8 mm (3D_design/tern_head.py: CAR_W, CAR_LEN, CAR_T). Board coordinates here: origin at the
top edge on the axis, x to the right seen from the front, y down; top = vane end, bottom = rotor end.
In the 3D model the front faces +Y, so board x = model -X (the rod side is the board's right), board y = CAR_TOP - z.
Front: E73 module (antenna end up, 3.4 mm below the top edge), TMAG5273 above it with its Hall elements on the axis.
Back: TMR latch on the axis at the bottom edge, accelerometer, BME280, passives, SWD pads, GND fill; cable pads at
the bottom right, next to where the rod enters. VBAT rail down the left edge, GND rail down the right edge.
The four TMAG5273 wires pass the antenna in the 0.6 mm strips between module and board edge (both layers),
all other connections are found by tools/kipcb.py; KiCad's DRC checks the result.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "tools"), str(HERE.parent / "lib"), str(HERE)]
import kipcb  # noqa: E402
import kisch  # noqa: E402
import pcb04_head  # noqa: E402

W, H = 14.2, 23.6                  # board (3D model: CAR_W, CAR_LEN)
OX, OY = 100.0, 100.0              # KiCad position of the board origin (top edge, on the axis)
E73_TOP = 3.4                      # module top edge below the board top edge (3D model: CAR_TOP - E73_TOP)
E73_C = (0.0, E73_TOP + 9.0)
STRIP_X = 6.7                      # track centre in the strips beside the module
TRACK, VIA_D, VIA_DRILL, CLEAR = 0.15, 0.6, 0.3, 0.15

# footprint placement: ref -> (x, y, rotation deg, side)
PLACE = {
    "U1": (*E73_C, 180, "F"),
    "U2": (-0.12, 1.55, 180, "F"),       # Hall elements at (+0.12, +0.40) from the centre when unrotated -> x = 0, y = 1.15
    "C5": (0.0, 1.25, 0, "B"),
    "R1": (-3.4, 8.4, 0, "B"),
    "R2": (3.1, 8.6, 0, "B"),
    "U5": (-1.6, 11.6, 90, "B"),
    "C8": (-1.6, 9.4, 0, "B"),
    "U4": (1.2, 15.4, 270, "B"),
    "C7": (1.2, 13.4, 0, "B"),
    "TP4": (4.1, 12.2, 0, "B"),
    "TP3": (4.1, 14.4, 0, "B"),
    "TP5": (4.1, 16.6, 0, "B"),
    "C2": (1.9, 18.35, 0, "B"),
    "C1": (-2.6, 18.2, 0, "B"),
    "U3": (0.0, 21.45, 90, "B"),         # TMR latch: long side across the board (sensing axis = board x, check datasheet)
    "C6": (2.6, 21.9, 90, "B"),
    "TP1": (5.6, 22.6, 0, "B"),          # cable pads on the rod side (board right = model -X)
    "TP2": (5.6, 20.0, 0, "B"),
}
ORDER = ["SDA", "SCL", "ACC_INT", "ROTOR", "SWCLK", "SWDIO", "NRESET", "VBAT", "GND"]
AUTO_ORIENT = {"C1": "VBAT", "C2": "VBAT", "C5": "VBAT", "C6": "VBAT", "C7": "VBAT", "C8": "VBAT",
               "R1": "VBAT", "R2": "VBAT"}

mm = pcbnew.FromMM


def V(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def local(p):
    return round(pcbnew.ToMM(p.x) - OX, 4), round(pcbnew.ToMM(p.y) - OY, 4)


def fp_path(fpid):
    lib, name = fpid.split(":")
    if lib == "tern":
        return str(HERE.parent / "lib" / "tern.pretty"), name
    return str(kisch.kicad_dir() / "share/kicad/footprints" / f"{lib}.pretty"), name


class Layout:
    def __init__(self):
        self.sch = pcb04_head.build()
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
        bds.SetBoardThickness(mm(0.8))
        nc = bds.m_NetSettings.GetDefaultNetclass()
        nc.SetClearance(mm(CLEAR))
        nc.SetTrackWidth(mm(TRACK))
        nc.SetViaDiameter(mm(VIA_D))
        nc.SetViaDrill(mm(VIA_DRILL))

    def outline(self):
        pts = [(-W / 2, 0), (W / 2, 0), (W / 2, H), (-W / 2, H)]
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
        for ref, (x, y, rot, side) in PLACE.items():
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
            fp.Reference().SetVisible(False)
            for k, v in parts[ref][5].items():
                fp.SetField(k, v)
                fp.GetField(k).SetVisible(False)
            for gi in list(fp.GraphicalItems()):           # no silkscreen on this tiny board
                if gi.GetLayer() == pcbnew.F_SilkS:      # (removing items breaks the Python binding)
                    gi.SetLayer(pcbnew.F_Fab)
                elif gi.GetLayer() == pcbnew.B_SilkS:
                    gi.SetLayer(pcbnew.B_Fab)
            if ref in AUTO_ORIENT:
                self.orient(fp, ref, AUTO_ORIENT[ref])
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
        missing = {p[0] for p in self.sch.parts} - set(PLACE)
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

    # ------------------------------------------------------------ fixed copper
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

    def fixed_routes(self):
        P = self.pad
        # TMAG5273: SCL / SDA down the front strips straight into E73 pads 43 / 1
        (sx, sy), (dx, dy) = P("U2", "1"), P("U2", "6")
        self.track("SCL", "F", [(sx, sy), (STRIP_X, sy), (STRIP_X, P("U1", "43")[1])])
        self.track("SDA", "F", [(dx, dy), (-STRIP_X, dy), (-STRIP_X, P("U1", "1")[1])])
        # GND: TEST + GND pins to a via, then the right back strip down to the GND fill
        self.track("GND", "F", [P("U2", "3"), P("U2", "2"), (2.55, P("U2", "2")[1])])
        self.via("GND", (2.55, P("U2", "2")[1]))
        self.track("GND", "B", [(2.55, P("U2", "2")[1]), (STRIP_X, P("U2", "2")[1]), (STRIP_X, H - 0.6)])
        # VBAT: VCC pin to a via, then the left back strip down
        vx, vy = P("U2", "4")
        self.track("VBAT", "F", [(vx, vy), (-2.2, vy), (-2.55, vy + 0.35)])
        self.via("VBAT", (-2.55, vy + 0.35))
        cx, cy = P("C1", "1" if self.pin_net[("C1", "1")] == "VBAT" else "2")
        self.track("VBAT", "B", [(-2.55, vy + 0.35), (-STRIP_X, vy + 0.35), (-STRIP_X, cy), (cx, cy)])  # rail to C1
        # LIS2DW12: neighbouring pins on the same net joined directly
        self.track("VBAT", "B", [P("U4", "2"), P("U4", "3")])        # CS, SA0
        self.track("VBAT", "B", [P("U4", "9"), P("U4", "10")])       # VDD, VDD_IO
        self.track("GND", "B", [P("U4", "6"), P("U4", "7"), P("U4", "8")])
        # E73 edge pads in use: short stub inwards to a via (tented, under the module)
        for num in ("1", "43", "5", "7", "39", "37", "26"):
            x, y = P("U1", num)
            v = (round(x - 1.275 if x > 0 else x + 1.275, 3), y)
            self.track(self.pin_net[("U1", num)], "F", [(x, y), v])
            self.via(self.pin_net[("U1", num)], v)
        for num in ("19", "21", "23"):                   # (ROTOR, pad 17: left to the router)
            x, y = P("U1", num)
            v = (x, round(y - 1.9, 3))
            self.track(self.pin_net[("U1", num)], "F", [(x, y), v])
            self.via(self.pin_net[("U1", num)], v)

    # ------------------------------------------------------------ write copper
    def add_track(self, net, L, a, b):
        t = pcbnew.PCB_TRACK(self.board)
        t.SetStart(V(*a))
        t.SetEnd(V(*b))
        t.SetWidth(mm(TRACK))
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
        v.SetDrill(mm(VIA_DRILL))
        try:
            v.SetWidth(mm(VIA_D))
        except TypeError:
            v.SetWidth(pcbnew.F_Cu, mm(VIA_D))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(self.nets[net])

    # ------------------------------------------------------------ routing
    def route(self):
        R = kipcb.Router(-W / 2, 0, W / 2, H, g=0.05, clearance=CLEAR, track=TRACK, via_d=VIA_D, edge=0.3,
                         layer_cost=(1.6, 1.0), via_cost=1.2)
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
                shape, layers = ("circle", geo[0], geo[1], VIA_D / 2), (0, 1)
                R.add(self.netid[net], layers, shape, hole=VIA_DRILL + 0.3)
                items[net].append((layers, shape))
                self.add_via(net, geo)
            else:
                L = 0 if kind == "F" else 1
                for a, b in zip(geo, geo[1:]):
                    shape = ("seg", a[0], a[1], b[0], b[1], TRACK / 2)
                    R.add(self.netid[net], (L,), shape)
                    items[net].append(((L,), shape))
                    self.add_track(net, kind, a, b)
        # no copper under the antenna (both layers); no front tracks under the module (its bottom pads)
        ko = self.antenna_keepout()
        R.keepout((0, 1), ko)
        # front under the module: only the middle, clear of the module's own bottom pads (2.4 mm from its edges)
        for rect in [(-6.5, E73_TOP, -4.1, E73_TOP + 18.0), (4.1, E73_TOP, 6.5, E73_TOP + 18.0),
                     (-6.5, E73_TOP, 6.5, E73_TOP + 5.2), (-6.5, E73_TOP + 15.6, 6.5, E73_TOP + 18.0)]:
            R.keepout((0,), rect)
        self.R, self.items = R, items
        report = {}
        for net in ORDER:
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
                R.add(nid, (L,), ("seg", a[0], a[1], b[0], b[1], TRACK / 2))
                self.add_track(net, L, a, b)
                tree |= R.item_mask((L,), ("seg", a[0], a[1], b[0], b[1], TRACK / 2))
            for v in vias:
                R.add(nid, (0, 1), ("circle", v[0], v[1], VIA_D / 2), hole=VIA_DRILL + 0.3)
                self.add_via(net, v)
                tree |= R.item_mask((0, 1), ("circle", v[0], v[1], VIA_D / 2))
            tree |= islands.pop(k)
            done += 1
        return done, 0

    def zone_pieces(self, layer=pcbnew.B_Cu, L=1):
        """grid masks of the filled GND zone pieces (filled polygons are fractured: outlines only)"""
        import numpy as np
        R, out = self.R, []
        X, Y = np.meshgrid(R.xs, R.ys)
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

    def antenna_keepout(self):
        for z in self.fps["U1"].Zones():
            bb = z.GetBoundingBox()
            (x0, y0), (x1, y1) = local(bb.GetOrigin()), local(bb.GetEnd())
            return min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)
        raise SystemExit("E73 footprint has no keep-out")

    def gnd_fill(self):
        z = pcbnew.ZONE(self.board)
        z.SetLayer(pcbnew.B_Cu)
        z.SetNet(self.nets["GND"])
        ol = z.Outline()
        ol.NewOutline()
        for x, y in [(-W / 2, 0), (W / 2, 0), (W / 2, H), (-W / 2, H)]:
            ol.Append(mm(OX + x), mm(OY + y))
        z.SetLocalClearance(mm(0.2))
        z.SetMinThickness(mm(0.2))
        z.SetThermalReliefGap(mm(0.2))
        z.SetThermalReliefSpokeWidth(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        self.board.Add(z)
        self.board.BuildConnectivity()
        pcbnew.ZONE_FILLER(self.board).Fill(self.board.Zones())


def run_cli(*args):
    env = dict(os.environ)
    env.setdefault("KICAD_DOCUMENTS_HOME", str(HERE.parent / "tools" / ".kicad_docs"))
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


def drc(pcb):
    run_cli("pcb", "drc", "--severity-all", "--schematic-parity", "--format", "json",
            "-o", str(HERE / "out" / "drc.json"), str(pcb))
    return json.loads((HERE / "out" / "drc.json").read_text(encoding="utf-8"))


def main():
    lay = Layout()
    lay.rules()
    lay.outline()
    lay.place()
    lay.fixed_routes()
    report = lay.route()
    lay.gnd_fill()
    lay.stitch_gnd()
    out = HERE / f"{pcb04_head.NAME}.kicad_pcb"
    pcbnew.SaveBoard(str(out), lay.board)
    (HERE / "out").mkdir(exist_ok=True)
    d = drc(out)
    # leftovers: vias the router made redundant and track ends that lead nowhere; remove, check again
    for _ in range(4):
        bad = [(v["type"], v["items"][0]["pos"]) for v in d.get("violations", [])
               if v["type"] in ("via_dangling", "track_dangling")]
        if not bad:
            break
        n_unc = len(d.get("unconnected_items", []))
        at = lambda q, p: abs(pcbnew.ToMM(q.x) - p["x"]) < 1e-3 and abs(pcbnew.ToMM(q.y) - p["y"]) < 1e-3
        gone = 0
        for t in list(lay.board.GetTracks()):
            for kind, p in bad:
                if kind == "via_dangling" and t.GetClass() == "PCB_VIA" and at(t.GetPosition(), p) or \
                   kind == "track_dangling" and t.GetClass() == "PCB_TRACK" and (at(t.GetStart(), p) or at(t.GetEnd(), p)) \
                   and dangling_end(lay.board, t):
                    lay.board.Remove(t)
                    gone += 1
                    break
        lay.board.BuildConnectivity()
        pcbnew.ZONE_FILLER(lay.board).Fill(lay.board.Zones())
        pcbnew.SaveBoard(str(out), lay.board)
        d = drc(out)
        print(f"removed {gone} leftover via(s)/track(s); unconnected {n_unc} -> {len(d.get('unconnected_items', []))}")
    viol = d.get("violations", [])
    unc = d.get("unconnected_items", [])
    par = d.get("schematic_parity", [])
    kinds = {}
    for v in viol:
        kinds[v["type"]] = kinds.get(v["type"], 0) + 1
    print(f"DRC: {len(viol)} violations {kinds}, {len(unc)} unconnected, {len(par)} parity")
    return lay, report


if __name__ == "__main__":
    main()
