"""Project library 'tern': symbols and footprints that KiCad does not ship.

    python make_lib.py        -> tern.kicad_sym, tern.pretty/*.kicad_mod
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
import kisch as k  # noqa: E402

PW, IO, IN, OUT, PS, NC = "power_in", "bidirectional", "input", "output", "passive", "no_connect"

# E73-2G4M08S1C: only the 28 castellated edge pads (even pins 12-24 / 28-42 are bottom-only pads, not used)
E73_PINS = {1: "P1.11", 2: "P1.10", 3: "P0.03/AIN1", 4: "P0.28/AIN4", 5: "GND", 6: "P1.13", 7: "P0.02/AIN0",
            8: "P0.29/AIN5", 9: "P0.31/AIN7", 10: "P0.30/AIN6", 11: "P0.00/XL1", 13: "P0.01/XL2", 15: "P0.05/AIN3",
            17: "P1.09", 19: "VDD", 21: "GND", 23: "VDDH", 25: "DCCH", 26: "P0.18/RESET", 27: "VBUS", 29: "D-",
            31: "D+", 33: "P0.13", 35: "P0.24", 37: "SWDIO", 39: "SWDCLK", 41: "P0.09/NFC1", 43: "P0.10/NFC2"}


def e73_symbol():
    et = lambda n, nm: PW if nm in ("VDD", "VDDH", "GND") else (PS if nm in ("DCCH", "VBUS", "D-", "D+") else IO)
    left = [(str(n), E73_PINS[n], et(n, E73_PINS[n])) for n in (19, 23, 27, 25, 26, 37, 39, 29, 31, 11, 13, 5, 21)]
    right = [(str(n), E73_PINS[n], et(n, E73_PINS[n])) for n in (1, 2, 3, 4, 6, 7, 8, 9, 10, 15, 17, 33, 35, 41, 43)]
    return k.make_symbol("tern:E73-2G4M08S1C", "U", "E73-2G4M08S1C", left, right, footprint="tern:E73-2G4M08S1C",
                         width=25.4, descr="Ebyte nRF52840 module 13x18, edge pads only")


def lis2dw12_symbol():
    left = [("9", "VDD", PW), ("10", "VDD_IO", PW), ("2", "CS", IN), ("3", "SDO/SA0", PS), ("7", "RES", IN),
            ("6", "GND", PW), ("8", "GND", PW)]
    right = [("4", "SDA", IO), ("1", "SCL", IN), ("12", "INT1", OUT), ("11", "INT2", OUT), ("5", "NC", NC)]
    return k.make_symbol("tern:LIS2DW12", "U", "LIS2DW12", left, right, footprint="Package_LGA:LGA-12_2x2mm_P0.5mm",
                         descr="ST 3-axis accelerometer, I2C/SPI")


def tmr_latch_symbol():
    # MDT TMR13xx/TMR12xx SOT23-3 pin-out (TMR1302B datasheet: 1 VCC, 2 VOUT, 3 GND) - check for TMR1215S / LF11215TMR
    return k.make_symbol("tern:TMR_Latch_SOT23", "U", "TMR1215S", [("1", "VCC", PW), ("3", "GND", PW)], [("2", "OUT", OUT)],
                         footprint="Package_TO_SOT_SMD:SOT-23-3", descr="TMR bipolar latch, push-pull")


def bmp390_symbol():
    # Bosch BST-BMP390-DS002 rev 1.7, table 52
    left = [("10", "VDD", PW), ("1", "VDDIO", PW), ("6", "CSB", IN), ("5", "SDO", IO),
            ("3", "VSS", PW), ("8", "VSS", PW), ("9", "VSS", PW)]
    right = [("4", "SDI", IO), ("2", "SCK", IN), ("7", "INT", OUT)]
    return k.make_symbol("tern:BMP390", "U", "BMP390", left, right, footprint="tern:Bosch_LGA-10_2x2mm_P0.5mm",
                         descr="Bosch barometric pressure + temperature sensor, I2C/SPI, LGA-10 2x2")


SYMBOLS = [e73_symbol(), lis2dw12_symbol(), tmr_latch_symbol(), bmp390_symbol()]


def e73_footprint():
    """land pattern from the Ebyte drawing (top view): pins 1-10 right edge (1 at the antenna end), 26-43 left edge,
    11-25 along the far end; pitch 1.27; antenna in the 3.97 mm end without pads. PCB y points down, the antenna
    end is +y."""
    W, H, P = 13.0, 18.0, 1.27
    side_y = [6.40 - i * P for i in range(10)]          # top-view y of rows from the pad end (pin 10 / 26) to the antenna end
    out, inn = 0.35, 0.90                               # land beyond / inside the module edge
    plen = out + inn
    pads = []
    for i, n in enumerate(range(10, 0, -1)):            # right edge: 10 ... 1
        pads.append((n, W / 2 + out - plen / 2, -side_y[i], plen, 0.8))
    for i, n in enumerate([26] + list(range(27, 44, 2))):   # left edge: 26, 27, 29 ... 43
        pads.append((n, -(W / 2 + out - plen / 2), -side_y[i], plen, 0.8))
    for i, n in enumerate(range(25, 10, -2)):           # far end: 25 (left) ... 11 (right)
        pads.append((n, -W / 2 + 2.06 + i * P, -(H / 2 + out - plen / 2), 0.8, plen))
    t = ['(footprint "E73-2G4M08S1C" (version 20241229) (generator "tern_make_lib") (layer "F.Cu")',
         '(descr "Ebyte E73-2G4M08S1C nRF52840 module 13x18 mm, 1.27 mm castellated edge pads only; inner bottom pads '
         '12-24/28-42 not used (solder mask under the module). Antenna end +y, copper keep-out.")',
         '(attr smd)',
         '(property "Reference" "REF**" (at 0 -10.5 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
         '(property "Value" "E73-2G4M08S1C" (at 0 10.8 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
    x, y = W / 2, H / 2
    for (a, b) in [((-x, -y), (x, -y)), ((x, -y), (x, y)), ((x, y), (-x, y)), ((-x, y), (-x, -y))]:
        t.append(f'(fp_line (start {a[0]:g} {a[1]:g}) (end {b[0]:g} {b[1]:g}) (stroke (width 0.1) (type solid)) (layer "F.Fab"))')
    # courtyard: around the pads on three sides, tight at the antenna end (TMAG5273 sits just beyond it)
    t.append(f'(fp_rect (start {-(x + out + 0.15):g} {-(y + out + 0.15):g}) (end {x + out + 0.15:g} {y + 0.05:g}) '
             '(stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))')
    ay = H / 2 - 3.47
    t.append(f'(fp_line (start {-x:g} {ay:g}) (end {x:g} {ay:g}) (stroke (width 0.1) (type dash)) (layer "F.Fab"))')
    t.append(f'(fp_text user "ANTENNA" (at 0 {(ay + y) / 2:g} 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.1))))')
    t.append(f'(fp_circle (center {x - 1.2:g} {y - 3.97:g}) (end {x - 1.0:g} {y - 3.97:g}) (stroke (width 0.1) (type solid)) '
             f'(fill yes) (layer "F.Fab"))')   # pin 1 mark (pin 1 is the right-edge pad next to the antenna)
    for n, px, py, w, h in pads:
        t.append(f'(pad "{n}" smd roundrect (at {px:.3f} {py:.3f}) (size {w:g} {h:g}) (layers "F.Cu" "F.Mask" "F.Paste") '
                 f'(roundrect_rratio 0.25))')
    # keep-out: no copper under the pad-free antenna end (both layers), to 0.3 mm beyond the module end;
    # the 0.6 mm strips between module and board edge stay usable
    ka = 3.97 - 0.4 - 0.1
    pts = " ".join(f"(xy {a:g} {b:g})" for a, b in [(-x, y - ka), (x, y - ka), (x, y + 0.3), (-x, y + 0.3)])
    t.append('(zone (net 0) (net_name "") (layers "F&B.Cu") (name "antenna keep-out") (hatch edge 0.5) '
             '(connect_pads (clearance 0)) (min_thickness 0.25) (filled_areas_thickness no) '
             '(keepout (tracks not_allowed) (vias not_allowed) (pads allowed) (copperpour not_allowed) (footprints allowed)) '
             '(placement (enabled no) (sheetname "")) (fill (thermal_gap 0.5) (thermal_bridge_width 0.5)) '
             f'(polygon (pts {pts})))')
    t.append(")")
    return "\n".join(t) + "\n"


def bmp390_footprint():
    """Bosch BMP390 LGA-10 2.0 x 2.0 x 0.75, top view (datasheet fig. 23/26, land pattern = pad outline, sect. 7.2):
    pads 0.1 mm in from the body edge; side columns x +-0.7625 (1.525 apart), rows y -0.5/0/+0.5, pads 0.275 x 0.250;
    top/bottom rows x +-0.25 (0.5 apart), pads 0.250 x 0.275. Top view: 1-2 top row (1 right), 3-5 left column
    downwards, 6-7 bottom row (6 left), 8-10 right column upwards."""
    c = 1.0 - 0.1 - 0.275 / 2                           # 0.7625
    side = (0.275, 0.250)
    row = (0.250, 0.275)
    pads = [(1, 0.25, -c, *row), (2, -0.25, -c, *row),
            (3, -c, -0.5, *side), (4, -c, 0.0, *side), (5, -c, 0.5, *side),
            (6, -0.25, c, *row), (7, 0.25, c, *row),
            (8, c, 0.5, *side), (9, c, 0.0, *side), (10, c, -0.5, *side)]
    t = ['(footprint "Bosch_LGA-10_2x2mm_P0.5mm" (version 20241229) (generator "tern_make_lib") (layer "F.Cu")',
         '(descr "Bosch BMP390 LGA-10 2.0x2.0x0.75 mm, pitch 0.5; land pattern = pad outline (BST-BMP390-DS002 7.2)")',
         '(attr smd)',
         '(property "Reference" "REF**" (at 0 -2 0) (layer "F.SilkS") (effects (font (size 0.5 0.5) (thickness 0.08))))',
         '(property "Value" "BMP390" (at 0 2 0) (layer "F.Fab") (effects (font (size 0.5 0.5) (thickness 0.08))))',
         '(fp_rect (start -1 -1) (end 1 1) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab"))',
         '(fp_rect (start -1.25 -1.25) (end 1.25 1.25) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))',
         # pin 1 mark: silk corner at the top right (pin 1 is the right pad of the top row)
         '(fp_line (start 0.55 -1.12) (end 1.12 -1.12) (stroke (width 0.1) (type solid)) (layer "F.SilkS"))',
         '(fp_line (start 1.12 -1.12) (end 1.12 -0.85) (stroke (width 0.1) (type solid)) (layer "F.SilkS"))']
    for n, px, py, w, h in pads:
        t.append(f'(pad "{n}" smd rect (at {px:g} {py:g}) (size {w:g} {h:g}) (layers "F.Cu" "F.Mask" "F.Paste"))')
    # body stand-in for the 3D model: KiCad's 2x2 LGA-10 (1.0 high, the BMP390 is 0.75: conservative in the fit check)
    t.append('(model "${KICAD10_3DMODEL_DIR}/Package_LGA.3dshapes/ST_HLGA-10_2x2mm_P0.5mm_LayoutBorder3x2y.step" '
             '(offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    t.append(")")
    return "\n".join(t) + "\n"


if __name__ == "__main__":
    k.write_symbol_lib(HERE / "tern.kicad_sym", SYMBOLS)
    (HERE / "tern.pretty").mkdir(exist_ok=True)
    (HERE / "tern.pretty/E73-2G4M08S1C.kicad_mod").write_text(e73_footprint(), encoding="utf-8")
    (HERE / "tern.pretty/Bosch_LGA-10_2x2mm_P0.5mm.kicad_mod").write_text(bmp390_footprint(), encoding="utf-8")
    print("tern.kicad_sym:", ", ".join(s.lib_id for s in SYMBOLS), "| tern.pretty: E73-2G4M08S1C, Bosch_LGA-10_2x2mm_P0.5mm")
