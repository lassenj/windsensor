"""PCB-03 base board - layout (run with KiCad's Python, which has pcbnew and numpy):

    set KICAD_DIR=<KiCad installation>
    "%KICAD_DIR%/bin/python.exe" layout.py

Board 16 x 16 x 1.6 mm, provisional: the base housing is not designed yet, change W, H and the pad positions when
it is. Board coordinates: origin at the top edge in the middle, x right, y down (seen from the component side).
All parts on the front (one-sided JLCPCB assembly), GND fill on both layers. BQ25504 in the middle, placed as its
datasheet layout asks: CIN at VIN_DC, the inductor short to LBST, CSTOR/CBYP at VSTOR, the high-ohm dividers short
and away from the switching node LBST. Wire pads (1.5 mm square) on the back, labelled: solar at the top left, the
rod cable to the head at the top right, the cell at the bottom right.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "tools"), str(HERE.parent / "lib"), str(HERE)]
import kilayout  # noqa: E402
import pcb03_base  # noqa: E402

W, H = 16.0, 16.0

# footprint placement: ref -> (x, y, rotation deg, side). U1 pins (U1 at y 7.6): left 1-4 GND VIN_DC VOC VREF
# (y 6.85..8.35), bottom 5-8 GND OV VRDIV UV (x -0.75..0.75), right 9-12 GND, top 16-13 LBST VSTOR VBAT GND
UY = 7.6
PLACE = {
    "U1": (0.0, UY, 0, "F"),
    "L1": (-3.0, 2.4, 0, "F"),           # VSOLAR left, LBST right
    "C1": (-3.0, 4.95, 0, "F"),          # CIN: VSOLAR left, GND right, short loop to pins 1/2
    "R1": (-4.5, 7.0, 90, "F"),          # MPPT divider: VSOLAR (top) - VOC - GND (R2 bottom)
    "R2": (-4.5, 9.0, 90, "F"),
    "C5": (-2.6, 9.6, 90, "F"),          # CREF: VREF top, GND bottom
    "C4": (1.4, 3.4, 90, "F"),           # CBYP, CSTOR: VSTOR top, GND bottom
    "C3": (2.5, 3.4, 90, "F"),
    "C2": (3.8, 3.4, 90, "F"),
    "R4": (-2.2, 11.8, 90, "F"),         # OV divider: OV top; R4 to GND, R3 to VRDIV
    "R3": (-0.9, 11.8, 90, "F"),
    "R5": (0.9, 11.8, 90, "F"),          # UV divider: UV top; R5 to VRDIV, R6 to GND
    "R6": (2.2, 11.8, 90, "F"),
    # wire pads on the back (no parts there, room for labels); positions seen from the front
    "TP1": (-6.6, 1.4, 0, "B"),          # SUN+
    "TP2": (-6.6, 4.1, 0, "B"),          # SUN-
    "TP5": (6.6, 1.4, 0, "B"),           # HEAD+ (rod cable, VSTOR)
    "TP6": (6.6, 4.1, 0, "B"),           # HEAD-
    "TP3": (6.6, 11.9, 0, "B"),          # CELL+
    "TP4": (6.6, 14.6, 0, "B"),          # CELL-
}
LABELS = {"TP1": "SUN+", "TP2": "SUN-", "TP5": "HEAD+", "TP6": "HEAD-", "TP3": "CELL+", "TP4": "CELL-"}
ORDER = ["VSOLAR", "VOC", "VREF", "OV", "UV", "VRDIV", "VSTOR", "VCELL", "GND"]
AUTO_ORIENT = {"C1": "VSOLAR", "C2": "VSTOR", "C3": "VSTOR", "C4": "VSTOR", "C5": "VREF",
               "R1": "VSOLAR", "R2": "VOC", "R3": "OV", "R4": "OV", "R5": "UV", "R6": "UV"}


class Layout(kilayout.Layout):
    W, H = W, H
    THICKNESS = 1.6
    PLACE, ORDER, AUTO_ORIENT = PLACE, ORDER, AUTO_ORIENT
    FILL = (kilayout.pcbnew.F_Cu, kilayout.pcbnew.B_Cu)
    LAYER_COST = (1.0, 1.4)              # parts on the front: prefer front tracks
    TRACK = 0.2

    def fixed_routes(self):
        P, on = self.pad, self.pad_on
        # switching node short: LBST pin straight up, then to the inductor
        lx, ly = on("L1", "LBST")
        self.track("LBST", "F", [P("U1", "16"), (P("U1", "16")[0], ly), (lx, ly)])
        # VBAT (cell) pin: out between the VSTOR pin and the GND pin, under the capacitor row
        vx, vy = P("U1", "14")
        self.track("VCELL", "F", [(vx, vy), (vx, 5.35), (1.4, 5.35)])
        # GND: vias into the back fill at the exposed pad and next to every GND pad on the front
        self.via("GND", (0.0, UY))
        for ref, d in [("C1", (0.0, 0.75)), ("C2", (0.0, 0.75)), ("C3", (0.0, 0.75)), ("C4", (0.0, 0.75)),
                       ("C5", (-0.8, 0.0)), ("R2", (0.0, 0.75)), ("R4", (0.0, 0.75)), ("R6", (0.0, 0.75))]:
            x, y = on(ref, "GND")
            v = (round(x + d[0], 3), round(y + d[1], 3))
            self.track("GND", "F", [(x, y), v])
            self.via("GND", v)

    def silk(self):
        pcbnew = kilayout.pcbnew
        for ref, txt in LABELS.items():
            x, y = self.pad(ref, "1")
            t = pcbnew.PCB_TEXT(self.board)
            t.SetText(txt)
            t.SetLayer(pcbnew.B_SilkS)
            t.SetMirrored(True)
            t.SetTextSize(pcbnew.VECTOR2I(kilayout.mm(0.8), kilayout.mm(0.8)))
            t.SetTextThickness(kilayout.mm(0.15))
            left = x < 0                     # (mirrored text: justification flips too)
            t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT if left else pcbnew.GR_TEXT_H_ALIGN_LEFT)
            t.SetPosition(kilayout.V(x + (1.05 if left else -1.05), y))
            self.board.Add(t)

    def place(self):
        super().place()
        self.silk()


def main():
    lay = Layout(pcb03_base.build(), HERE)
    report, _ = lay.run(pcb03_base.NAME)
    return lay, report


if __name__ == "__main__":
    main()
