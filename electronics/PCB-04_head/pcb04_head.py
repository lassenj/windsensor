"""PCB-04 head carrier (rev C) - schematic in code -> KiCad schematic, ERC, PDF, netlist, BOM.

    set KICAD_DIR=<KiCad installation>      (folder with bin/ and share/)
    python pcb04_head.py

Nets are the source of truth here; the .kicad_sch is generated (every pin carries a net label).
Power: the LiFePO4 cell via the 2-core rod cable (VBAT 2.7-3.5 V from the BQ25504 on PCB-03) feeds everything
directly; the nRF52840 runs in normal-voltage mode (VDDH = VDD) and measures VDD = battery internally.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
sys.path.insert(0, str(HERE.parent / "lib"))
import kisch as k  # noqa: E402
import make_lib  # noqa: E402

NAME = "PCB-04_head"
REV = "C1"
LIB = {s.lib_id: s for s in make_lib.SYMBOLS}
R, C = k.load_lib_symbol("Device", "R"), k.load_lib_symbol("Device", "C")
TP = k.load_lib_symbol("Connector", "TestPoint")
R0402, C0402, C0603 = "Resistor_SMD:R_0402_1005Metric", "Capacitor_SMD:C_0402_1005Metric", "Capacitor_SMD:C_0603_1608Metric"
C100N = {"MPN": "CL05B104KO5NNNC", "LCSC": "C1525"}   # 100 nF 16 V X7R 0402, JLCPCB basic part

# nRF52840 pin use (E73 edge pads), chosen for the layout: SDA and SCL on the two pads next to the antenna end,
# straight below the TMAG5273 tracks in the board-edge strips. P0.10 is NFC2: firmware sets UICR NFCPINS to GPIO.
# Low-frequency pins (P1.10, P0.03, P1.13, P0.02, P0.29, P0.31, P0.30) only for slow signals.
PINMAP = {"SDA": ("1", "P1.11"), "SCL": ("43", "P0.10/NFC2"), "ACC_INT": ("7", "P0.02"), "ROTOR": ("17", "P1.09")}


def build():
    s = k.Schematic(NAME, "PCB-04 head carrier", REV)
    g = 2.54
    # ---------------- U1 radio module
    u1_conn = {"19": "VBAT", "23": "VBAT", "5": "GND", "21": "GND", "37": "SWDIO", "39": "SWCLK", "26": "NRESET",
               "27": "VBUS", "29": "USB_DM", "31": "USB_DP"}
    for net, (pin, _) in PINMAP.items():
        u1_conn[pin] = net
    u1_nc = [p for p in LIB["tern:E73-2G4M08S1C"].pins if p not in u1_conn]
    s.place(LIB["tern:E73-2G4M08S1C"], "U1", "E73-2G4M08S1C", (81.28, 101.6), u1_conn, nc=u1_nc,
            fields={"MPN": "E73-2G4M08S1C", "LCSC": "C356849"})
    s.place(C, "C1", "10u", (40.64, 60.96), {"1": "VBAT", "2": "GND"}, C0603, fields={"Note": "bulk, at U1 VDD"})
    s.place(C, "C2", "100n", (50.8, 60.96), {"1": "VBAT", "2": "GND"}, C0402, fields={"Note": "at U1 VDD", **C100N})
    # ---------------- vane angle: TMAG5273A1 at the top edge, on the axis
    s.place(k.load_lib_symbol("Sensor_Magnetic", "TMAG5273x1QDBV"), "U2", "TMAG5273A1QDBVR", (180.34, 60.96),
            {"VCC": "VBAT", "GND": "GND", "TEST": "GND", "SCL": "SCL", "SDA": "SDA"}, nc=["~{INT}"],
            fields={"MPN": "TMAG5273A1QDBVR", "LCSC": "C3716049", "Note": "Hall elements on the axis, 1.15 mm below the board top edge; polled, INT not used"})
    s.place(C, "C5", "100n", (200.66, 60.96), {"1": "VBAT", "2": "GND"}, C0402, fields=C100N)
    # ---------------- rotor: TMR bipolar latch at the bottom edge, on the axis
    s.place(LIB["tern:TMR_Latch_SOT23"], "U3", "TMR1215S", (180.34, 160.02), {"VCC": "VBAT", "GND": "GND", "OUT": "ROTOR"},
            fields={"MPN": "TMR1215S", "Note": "MultiDimension TMR121x datasheet V2.0.1: 1 VCC, 2 VOUT, 3 GND; sensing "
                    "axis along the package long side = board X; sensor area 0.475 mm off centre towards pin 1, placed on the axis"})
    s.place(C, "C6", "100n", (200.66, 160.02), {"1": "VBAT", "2": "GND"}, C0402, fields=C100N)
    # ---------------- accelerometer (heel, pitch) and air sensor, back side
    s.place(LIB["tern:LIS2DW12"], "U4", "LIS2DW12", (180.34, 106.68),
            {"VDD": "VBAT", "VDD_IO": "VBAT", "CS": "VBAT", "SDO/SA0": "VBAT", "RES": "GND", "6": "GND", "8": "GND",
             "SDA": "SDA", "SCL": "SCL", "INT1": "ACC_INT"}, nc=["INT2", "NC"],
            fields={"MPN": "LIS2DW12TR", "LCSC": "C189624", "Note": "I2C 0x19 (SA0 high)"})
    s.place(C, "C7", "100n", (205.74, 101.6), {"1": "VBAT", "2": "GND"}, C0402, fields=C100N)
    s.place(LIB["tern:BMP390"], "U5", "BMP390", (264.16, 106.68),
            {"VDD": "VBAT", "VDDIO": "VBAT", "3": "GND", "8": "GND", "9": "GND", "CSB": "VBAT", "SDO": "VBAT",
             "SDI": "SDA", "SCK": "SCL"}, nc=["INT"],
            fields={"MPN": "BMP390", "LCSC": "C5124834", "Note": "I2C 0x77 (SDO high, CSB high = I2C); near the vent"})
    s.place(C, "C8", "100n", (287.02, 101.6), {"1": "VBAT", "2": "GND"}, C0402, fields=C100N)
    # ---------------- I2C pull-ups
    s.place(R, "R1", "4k7", (139.7, 58.42), {"1": "VBAT", "2": "SDA"}, R0402)
    s.place(R, "R2", "4k7", (149.86, 58.42), {"1": "VBAT", "2": "SCL"}, R0402)
    # ---------------- cable and programming pads
    for i, (net, fp, note) in enumerate([("VBAT", "TestPoint:TestPoint_Pad_1.5x1.5mm", "cable +"),
                                          ("GND", "TestPoint:TestPoint_Pad_1.5x1.5mm", "cable -"),
                                          ("SWDIO", "TestPoint:TestPoint_Pad_D1.0mm", "SWD"),
                                          ("SWCLK", "TestPoint:TestPoint_Pad_D1.0mm", "SWD"),
                                          ("NRESET", "TestPoint:TestPoint_Pad_D1.0mm", "SWD"),
                                          ("VBUS", "TestPoint:TestPoint_Pad_D1.0mm", "USB (development: UF2 bootloader, CircuitPython)"),
                                          ("USB_DM", "TestPoint:TestPoint_Pad_D1.0mm", "USB D-"),
                                          ("USB_DP", "TestPoint:TestPoint_Pad_D1.0mm", "USB D+")], 1):
        s.place(TP, f"TP{i}", net, (264.16 + (i - 1) * 12.7, 165.1), {"1": net}, fp, fields={"Note": note}, in_bom=False)
    s.place(C, "C9", "4u7", (264.16, 139.7), {"1": "VBUS", "2": "GND"}, C0402, fields={"Note": "VBUS decoupling (Nordic ref.)"})
    s.pwr_flag("VBUS", (25.4, 40.64))
    s.pwr_flag("VBAT", (40.64, 40.64))
    s.pwr_flag("GND", (55.88, 40.64))
    notes = ["Power: LiFePO4 via 2-core rod cable (VBAT 2.7-3.5 V, set by BQ25504 on PCB-03), no regulator.",
             "nRF52840 normal-voltage mode: VDDH = VDD, DCCH open. VDD measured internally (battery).",
             "USB pads TP6-8 (VBUS, D-, D+) for development only: UF2 bootloader + CircuitPython; VBUS does not power"
             " the board - VBAT (cell or 3.3 V bench supply) must be connected too.",
             "I2C: TMAG5273A1 0x35 (polled), LIS2DW12 0x19, BMP390 0x77. No 32.768 kHz crystal: internal RC (LFRC).",
             "Pins: " + ", ".join(f"{n} {p[1]} (pad {p[0]})" for n, p in PINMAP.items()),
             "E73: edge pads only; bottom pads 12-24, 28-42 unused. Antenna end towards the board top (vane).",
             "P0.10 (SCL) is NFC2: firmware must set UICR NFCPINS = GPIO. P0.09 (NFC1) not connected."]
    for i, t in enumerate(notes):
        s.text(t, (25.4, 228.6 + i * 5.08), 1.5)
    return s


if __name__ == "__main__":
    sch = build()
    k.outputs(sch, HERE, NAME, REV, Path(__file__).name)
    print("wrote", NAME, "schematic, PDF, netlist, BOM, nets.md")
