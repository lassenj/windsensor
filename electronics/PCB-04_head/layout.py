"""PCB-04 head carrier - board layout from the 3D model (run with KiCad's Python, which has pcbnew and numpy):

    set KICAD_DIR=<KiCad installation>
    "%KICAD_DIR%/bin/python.exe" layout.py

Board 14.2 x 23.6 x 0.8 mm (3D_design/tern_head.py: CAR_W, CAR_LEN, CAR_T). Board coordinates here: origin at the
top edge on the axis, x to the right seen from the front, y down; top = vane end, bottom = rotor end.
In the 3D model the front faces +Y, so board x = model -X (the rod side is the board's right), board y = CAR_TOP - z.
Front: E73 module (antenna end up, 3.4 mm below the top edge), TMAG5273 above it with its Hall elements on the axis.
Back: TMR latch on the axis at the bottom edge, accelerometer, BMP390, passives, SWD pads, GND fill; cable pads at
the bottom right, next to where the rod enters. VBAT rail down the left edge, GND rail down the right edge.
The four TMAG5273 wires pass the antenna in the 0.6 mm strips between module and board edge (both layers),
all other connections are found by tools/kipcb.py; KiCad's DRC checks the result.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "tools"), str(HERE.parent / "lib"), str(HERE)]
import kilayout  # noqa: E402
import pcb04_head  # noqa: E402

W, H = 14.2, 23.6                  # board (3D model: CAR_W, CAR_LEN)
E73_TOP = 3.4                      # module top edge below the board top edge (3D model: CAR_TOP - E73_TOP)
E73_C = (0.0, E73_TOP + 9.0)
STRIP_X = 6.7                      # track centre in the strips beside the module

# footprint placement: ref -> (x, y, rotation deg, side)
PLACE = {
    "U1": (*E73_C, 180, "F"),
    "U2": (-0.12, 1.55, 180, "F"),       # Hall elements at (+0.12, +0.40) from the centre when unrotated -> x = 0, y = 1.15
    "C5": (0.0, 1.25, 0, "B"),
    "R1": (-3.4, 8.4, 0, "B"),
    "R2": (3.1, 8.6, 0, "B"),
    "U5": (-1.6, 11.6, 0, "B"),          # BMP390, LGA-10 2 x 2
    "C8": (-1.6, 9.4, 0, "B"),
    "U4": (1.2, 15.4, 270, "B"),
    "C7": (1.2, 13.4, 0, "B"),
    "TP4": (4.1, 12.2, 0, "B"),
    "TP3": (4.1, 14.4, 0, "B"),
    "TP5": (4.1, 16.6, 0, "B"),
    "C2": (1.9, 18.35, 0, "B"),
    "C1": (-2.6, 18.2, 0, "B"),
    "U3": (-0.475, 21.45, 90, "B"),      # TMR1215S: long side across the board = sensing axis (board x); its sensor
                                         # area is 0.475 off the package centre towards pin 1 (+x): shifted onto the axis
    "C6": (2.6, 21.9, 90, "B"),
    "TP1": (5.6, 22.6, 0, "B"),          # cable pads on the rod side (board right = model -X)
    "TP2": (5.6, 20.0, 0, "B"),
    "TP6": (5.95, 17.6, 0, "B"),         # USB VBUS pad next to its via (development only)
    "TP7": (-3.4, 22.6, 0, "B"),         # USB D-, D+ at the bottom edge, left
    "TP8": (-5.6, 22.6, 0, "B"),
    "C9": (5.9, 13.3, 90, "B"),          # VBUS decoupling
}
ORDER = ["SDA", "SCL", "ACC_INT", "ROTOR", "SWCLK", "SWDIO", "NRESET", "USB_DP", "USB_DM", "VBUS", "VBAT", "GND"]
AUTO_ORIENT = {"C1": "VBAT", "C2": "VBAT", "C5": "VBAT", "C6": "VBAT", "C7": "VBAT", "C8": "VBAT",
               "R1": "VBAT", "R2": "VBAT"}



class Layout(kilayout.Layout):
    W, H = W, H
    THICKNESS = 0.8
    PLACE, ORDER, AUTO_ORIENT = PLACE, ORDER, AUTO_ORIENT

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
        # BMP390: SDO (5, high: address 0x77) to CSB (6); GND 8 to 9 (neighbouring pads)
        (x5, y5), (x6, y6) = P("U5", "5"), P("U5", "6")
        self.track("VBAT", "B", [(x5, y5), (x5 + (y6 - y5), y6) if abs(x6 - x5) > abs(y6 - y5) else (x6, y5 + (x6 - x5)), (x6, y6)])
        # GND 9-8, then up to the GND pad of C8 (in the GND fill); GND 3 (corner pad) out sideways to a GND via
        x8, y8 = P("U5", "8")
        gx, gy = P("C8", "2")
        self.track("GND", "B", [P("U5", "9"), (x8, y8), (x8, round(gy + abs(x8 - gx), 3)), (gx, gy)])
        x3, y3 = P("U5", "3")
        sx = -1 if x3 < x8 else 1
        v3 = (round(x3 + sx * 1.0, 3), y3)
        self.track("GND", "B", [(x3, y3), v3])
        self.via("GND", v3)
        # E73 edge pads in use: short stub inwards to a via (tented, under the module)
        for num in ("1", "43", "5", "7", "39", "37", "26"):
            x, y = P("U1", num)
            v = (round(x - 1.275 if x > 0 else x + 1.275, 3), y)
            self.track(self.pin_net[("U1", num)], "F", [(x, y), v])
            self.via(self.pin_net[("U1", num)], v)
        for num in ("27", "29", "31"):                   # USB: shorter stubs (vias clear of the SWD pads on the back)
            x, y = P("U1", num)
            v = (round(x - 1.02, 3), y)
            self.track(self.pin_net[("U1", num)], "F", [(x, y), v])
            self.via(self.pin_net[("U1", num)], v)
        for num in ("19", "21", "23"):                   # (ROTOR, pad 17: left to the router)
            x, y = P("U1", num)
            v = (x, round(y - 1.9, 3))
            self.track(self.pin_net[("U1", num)], "F", [(x, y), v])
            self.via(self.pin_net[("U1", num)], v)

    def keepouts(self, R):
        # no copper under the antenna (both layers); no front tracks under the module (its bottom pads)
        R.keepout((0, 1), self.antenna_keepout())
        # front under the module: only the middle, clear of the module's own bottom pads (2.4 mm from its edges)
        for rect in [(-6.5, E73_TOP, -4.1, E73_TOP + 18.0), (4.1, E73_TOP, 6.5, E73_TOP + 18.0),
                     (-6.5, E73_TOP, 6.5, E73_TOP + 5.2), (-6.5, E73_TOP + 15.6, 6.5, E73_TOP + 18.0)]:
            R.keepout((0,), rect)

    def antenna_keepout(self):
        for z in self.fps["U1"].Zones():
            bb = z.GetBoundingBox()
            (x0, y0), (x1, y1) = kilayout.local(bb.GetOrigin()), kilayout.local(bb.GetEnd())
            return min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)
        raise SystemExit("E73 footprint has no keep-out")



def main():
    lay = Layout(pcb04_head.build(), HERE)
    report, _ = lay.run(pcb04_head.NAME)
    return lay, report


if __name__ == "__main__":
    main()
