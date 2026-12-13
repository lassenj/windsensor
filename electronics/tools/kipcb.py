"""Small 2-layer grid router for tiny boards (runs in KiCad's Python: numpy + pcbnew).

Copper is kept as simple shapes (rectangles, circles, round-ended segments) on a grid per layer. For every grid
cell and layer two arrays say which net may put a track centre (env_t) or a via centre (env_v) there:
0 = any net, n > 0 = only net n, -1 = no net. A connection is found with Dijkstra (8 directions, vias between the
layers), then straightened into 0/45/90 degree segments and returned as tracks and vias. The grid margin keeps every
straight segment at least `clearance` away from other copper; KiCad's DRC checks the result.
"""
import heapq
import math

import numpy as np


class Router:
    def __init__(self, x0, y0, x1, y1, g=0.05, clearance=0.15, track=0.15, via_d=0.6, edge=0.3,
                 layer_cost=(1.0, 1.0), via_cost=1.0):
        self.g, self.x0, self.y0 = g, x0, y0
        self.nx, self.ny = int(round((x1 - x0) / g)) + 1, int(round((y1 - y0) / g)) + 1
        self.xs, self.ys = x0 + g * np.arange(self.nx), y0 + g * np.arange(self.ny)
        self.cl, self.w, self.vr = clearance, track, via_d / 2
        self.margin = g * 0.75 + 0.005                    # grid cell centre to any point of a straight segment
        self.layer_cost, self.via_cost = layer_cost, via_cost
        self.env_t = np.zeros((2, self.ny, self.nx), np.int32)
        self.env_v = np.zeros((2, self.ny, self.nx), np.int32)
        self.copper = {}                                   # net -> bool (2, ny, nx): cells inside the net's copper
        self.items = []                                    # (net, layers, shape)
        # board edge
        X, Y = np.meshgrid(self.xs, self.ys)
        dedge = np.minimum.reduce([X - x0, x1 - X, Y - y0, y1 - Y])
        for L in (0, 1):
            self.env_t[L][dedge < edge + self.w / 2 + self.margin] = -1
            self.env_v[L][dedge < edge + self.vr + self.margin] = -1

    # ------------------------------------------------------------ geometry
    def _win(self, bb, pad):
        x0, y0, x1, y1 = bb
        i0 = max(0, int(math.floor((x0 - pad - self.x0) / self.g)))
        i1 = min(self.nx, int(math.ceil((x1 + pad - self.x0) / self.g)) + 1)
        j0 = max(0, int(math.floor((y0 - pad - self.y0) / self.g)))
        j1 = min(self.ny, int(math.ceil((y1 + pad - self.y0) / self.g)) + 1)
        X, Y = np.meshgrid(self.xs[i0:i1], self.ys[j0:j1])
        return (slice(j0, j1), slice(i0, i1)), X, Y

    @staticmethod
    def _dist(shape, X, Y):
        """distance from points to the copper of shape (0 inside)"""
        k = shape[0]
        if k == "rect":
            _, cx, cy, hw, hh = shape
            return np.hypot(np.maximum(abs(X - cx) - hw, 0), np.maximum(abs(Y - cy) - hh, 0))
        if k == "circle":
            _, cx, cy, r = shape
            return np.maximum(np.hypot(X - cx, Y - cy) - r, 0)
        _, ax, ay, bx, by, hw = shape                      # segment with round ends
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        t = np.clip(((X - ax) * dx + (Y - ay) * dy) / L2, 0, 1) if L2 > 0 else 0 * X
        return np.maximum(np.hypot(X - (ax + t * dx), Y - (ay + t * dy)) - hw, 0)

    @staticmethod
    def _bb(shape):
        k = shape[0]
        if k == "rect":
            return shape[1] - shape[3], shape[2] - shape[4], shape[1] + shape[3], shape[2] + shape[4]
        if k == "circle":
            return shape[1] - shape[3], shape[2] - shape[3], shape[1] + shape[3], shape[2] + shape[3]
        _, ax, ay, bx, by, hw = shape
        return min(ax, bx) - hw, min(ay, by) - hw, max(ax, bx) + hw, max(ay, by) + hw

    def _mark(self, env, L, sl, m, net):
        e = env[L][sl]
        e[m & (e == 0)] = net
        e[m & (e > 0) & (e != net)] = -1

    def add(self, net, layers, shape, no_via=False, hole=None):
        """add copper of `net` (net 0 = no net, blocks everything) on layers (0 F, 1 B)"""
        self.items.append((net, layers, shape))
        inf_t, inf_v = self.cl + self.w / 2 + self.margin, self.cl + self.vr + self.margin
        sl, X, Y = self._win(self._bb(shape), max(inf_t, inf_v))
        d = self._dist(shape, X, Y)
        if net and net not in self.copper:
            self.copper[net] = np.zeros((2, self.ny, self.nx), bool)
        for L in layers:
            if net:
                # cells that count as "on this copper": well inside, so a track ending there is connected
                inside = self._inside(shape, X, Y)
                self.copper[net][L][sl] |= inside
            self._mark(self.env_t, L, sl, d < inf_t, net if net else -1)
            mv = d < inf_v
            if no_via:                                     # no via in or right next to a pad, of any net
                self.env_v[L][sl][d < self.vr + 0.05] = -1
            self._mark(self.env_v, L, sl, mv, net if net else -1)
            if hole:                                       # drilled hole: no other via centre within hole-to-hole
                dc = np.hypot(X - shape[1], Y - shape[2])
                self.env_v[L][sl][dc < hole + self.margin] = -1

    def keepout(self, layers, rect, tracks=True, vias=True):
        """block a rectangle (x0, y0, x1, y1) for track copper / vias"""
        x0, y0, x1, y1 = rect
        for L in layers:
            for env, inf, use in ((self.env_t, self.w / 2, tracks), (self.env_v, self.vr, vias)):
                if not use:
                    continue
                sl, X, Y = self._win(rect, inf + self.margin)
                m = (X > x0 - inf - self.margin) & (X < x1 + inf + self.margin) & \
                    (Y > y0 - inf - self.margin) & (Y < y1 + inf + self.margin)
                env[L][sl][m] = -1

    # ------------------------------------------------------------ routing
    def _ok(self, env, L, j, i, net):
        e = env[L, j, i]
        return e == 0 or e == net

    def route(self, net, src, dst):
        """src, dst: bool masks (2, ny, nx). Returns list of cells (L, j, i) from src to dst, or None"""
        g, d2 = self.g, self.g * math.sqrt(2)
        own = self.copper.get(net)
        okt = (self.env_t == 0) | (self.env_t == net)
        if own is not None:
            okt |= own
        okv = ((self.env_v == 0) | (self.env_v == net)).all(axis=0)
        dist = np.full((2, self.ny, self.nx), np.inf)
        prev = {}
        h = []
        for L, j, i in zip(*np.nonzero(src)):
            dist[L, j, i] = 0
            h.append((0.0, int(L), int(j), int(i)))
        heapq.heapify(h)
        steps = [(1, 0, g), (-1, 0, g), (0, 1, g), (0, -1, g), (1, 1, d2), (1, -1, d2), (-1, 1, d2), (-1, -1, d2)]
        while h:
            c, L, j, i = heapq.heappop(h)
            if c > dist[L, j, i]:
                continue
            if dst[L, j, i]:
                path = [(L, j, i)]
                while path[-1] in prev:
                    path.append(prev[path[-1]])
                return path[::-1]
            lc = self.layer_cost[L]
            for dj, di, s in steps:
                jj, ii = j + dj, i + di
                if 0 <= jj < self.ny and 0 <= ii < self.nx and okt[L, jj, ii]:
                    if dj and di and not (okt[L, j, ii] or okt[L, jj, i]):
                        continue
                    nc = c + s * lc
                    if nc < dist[L, jj, ii]:
                        dist[L, jj, ii] = nc
                        prev[(L, jj, ii)] = (L, j, i)
                        heapq.heappush(h, (nc, L, jj, ii))
            if okv[j, i] and okt[1 - L, j, i]:
                nc = c + self.via_cost
                if nc < dist[1 - L, j, i]:
                    dist[1 - L, j, i] = nc
                    prev[(1 - L, j, i)] = (L, j, i)
                    heapq.heappush(h, (nc, 1 - L, j, i))
        return None

    def _clear(self, net, L, a, b):
        """straight track from cell a to cell b on layer L stays on allowed cells"""
        (ja, ia), (jb, ib) = a, b
        n = int(max(abs(ja - jb), abs(ia - ib)) * 2) + 1
        okt_l = self.env_t[L]
        own = self.copper.get(net)
        for t in np.linspace(0, 1, n + 1):
            j, i = int(round(ja + t * (jb - ja))), int(round(ia + t * (ib - ia)))
            e = okt_l[j, i]
            if not (e == 0 or e == net or (own is not None and own[L, j, i])):
                return False
        return True

    def _octi(self, net, L, a, b):
        """corner points to go from cell a to b with one 0/90 deg and one 45 deg segment (None if blocked)"""
        dj, di = b[0] - a[0], b[1] - a[1]
        n = min(abs(dj), abs(di))
        sj, si = (dj > 0) - (dj < 0), (di > 0) - (di < 0)
        diag_first = (a[0] + sj * n, a[1] + si * n)
        straight_first = (b[0] - sj * n, b[1] - si * n)
        for c in (straight_first, diag_first):
            if self._clear(net, L, a, c) and self._clear(net, L, c, b):
                return [c, b] if c not in (a, b) else [b]
        return None

    def to_geometry(self, net, path):
        """cells -> (tracks [(L, (x, y), (x, y))], vias [(x, y)]) with string pulling per layer run"""
        pt = lambda c: (round(self.x0 + c[1] * self.g, 4), round(self.y0 + c[0] * self.g, 4))
        runs, vias = [], []
        cur = [path[0]]
        for c in path[1:]:
            if c[0] != cur[-1][0]:
                vias.append(pt(c[1:]))
                runs.append(cur)
                cur = [c]
            else:
                cur.append(c)
        runs.append(cur)
        tracks = []
        for run in runs:
            L = run[0][0]
            cells = [c[1:] for c in run]
            pts = [cells[0]]
            k = 0
            while k < len(cells) - 1:
                # farthest cell reachable as one straight (0/90 deg) run plus one 45 deg run, in either order
                for m in range(len(cells) - 1, k, -1):
                    leg = self._octi(net, L, cells[k], cells[m])
                    if leg is not None:
                        break
                else:
                    leg, m = [cells[k + 1]], k + 1
                pts += leg
                k = m
            # merge collinear pieces
            out = [pts[0]]
            for q in pts[1:]:
                if q == out[-1]:
                    continue
                if len(out) >= 2:
                    (j0, i0), (j1, i1) = out[-2], out[-1]
                    d1 = (j1 - j0, i1 - i0)
                    d2 = (q[0] - j1, q[1] - i1)
                    if d1[0] * d2[1] == d1[1] * d2[0] and d1[0] * d2[0] + d1[1] * d2[1] > 0:
                        out[-1] = q
                        continue
                out.append(q)
            for a, b in zip(out, out[1:]):
                tracks.append((L, pt(a), pt(b)))
        return tracks, vias

    def connect(self, net, src, dst):
        path = self.route(net, src, dst)
        if path is None:
            return None
        tracks, vias = self.to_geometry(net, path)
        for L, a, b in tracks:
            self.add(net, (L,), ("seg", a[0], a[1], b[0], b[1], self.w / 2))
        for v in vias:
            self.add(net, (0, 1), ("circle", v[0], v[1], self.vr))
        return tracks, vias

    def _inside(self, shape, X, Y):
        """cells where a track may end and still be connected to this copper (KiCad: end point inside the item)"""
        if shape[0] == "seg":
            return self._dist(shape[:5] + (shape[5] / 2,), X, Y) <= 0
        if shape[0] == "rect":                             # pads: away from the (rounded) corners and edges
            k = min(0.1, shape[3] / 3, shape[4] / 3)
            return self._dist(("rect", shape[1], shape[2], shape[3] - k, shape[4] - k), X, Y) <= 0
        return self._dist(shape[:3] + (shape[3] * 0.75,), X, Y) <= 0

    def item_mask(self, layers, shape):
        m = np.zeros((2, self.ny, self.nx), bool)
        sl, X, Y = self._win(self._bb(shape), self.g)
        inside = self._inside(shape, X, Y)
        for L in layers:
            m[L][sl] = inside
        return m
