"""PCB-03 base board (rev C) - solar harvester BQ25504 + LiFePO4 14250; feeds the head through the rod cable.

    set KICAD_DIR=<KiCad installation>
    python pcb03_base.py

Thresholds (BQ25504 datasheet SLUSAH0G, section 9.2.1.2, VBIAS 1.25 V typ, 1.21-1.27 V):
  VBAT_OV = 3/2 * VBIAS * (1 + ROV2/ROV1)        charging stops (LiFePO4 full)
  VBAT_UV = VBIAS * (1 + RUV2/RUV1)              VSTOR (= load = head) disconnected below this
  MPPT    = ROC1 / (ROC1 + ROC2) of the open-circuit voltage (solar 70-80 %)
The head is supplied from VSTOR, so the undervoltage cut-off protects the cell.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
import kisch as k  # noqa: E402

NAME = "PCB-03_base"
REV = "C1"
VBIAS = 1.25
ROV1, ROV2 = 5.36e6, 4.64e6
RUV1, RUV2 = 4.64e6, 5.36e6
ROC1, ROC2 = 15e6, 4.3e6

R, C, L = (k.load_lib_symbol("Device", n) for n in ("R", "C", "L"))
TP = k.load_lib_symbol("Connector", "TestPoint")
R0402, C0402, C0603 = "Resistor_SMD:R_0402_1005Metric", "Capacitor_SMD:C_0402_1005Metric", "Capacitor_SMD:C_0603_1608Metric"


def thresholds(vb=VBIAS):
    return 1.5 * vb * (1 + ROV2 / ROV1), vb * (1 + RUV2 / RUV1), ROC1 / (ROC1 + ROC2)


def build():
    s = k.Schematic(NAME, "PCB-03 base: solar harvester", REV)
    s.place(k.load_lib_symbol("Battery_Management", "BQ25504"), "U1", "BQ25504RGTR", (139.7, 101.6),
            {"VIN_DC": "VSOLAR", "LBST": "LBST", "VSTOR": "VSTOR", "VBAT": "VCELL", "VRDIV": "VRDIV",
             "VBAT_OV": "OV", "VBAT_UV": "UV", "VOC_SAMP": "VOC", "VREF_SAMP": "VREF", "OT_PROG": "GND",
             "OK_HYST": "GND", "OK_PROG": "GND", "1": "GND", "13": "GND", "AVSS": "GND", "PAD": "GND"},
            nc=["VBAT_OK"], fields={"MPN": "BQ25504RGTR", "LCSC": "C2876746"})
    s.place(L, "L1", "22u", (101.6, 76.2), {"1": "VSOLAR", "2": "LBST"}, "Inductor_SMD:L_1210_3225Metric",
            fields={"MPN": "CBC3225T220MR", "LCSC": "C90320", "Note": "22 uH, 620 mA rated (>= 300 mA needed, 230 mA peak), 351 mOhm"})
    s.place(C, "C1", "4u7", (86.36, 111.76), {"1": "VSOLAR", "2": "GND"}, C0603, fields={"Note": "CIN at VIN_DC"})
    s.place(C, "C2", "4u7", (198.12, 81.28), {"1": "VSTOR", "2": "GND"}, C0603, fields={"Note": "CSTOR"})
    s.place(C, "C3", "100n", (208.28, 81.28), {"1": "VSTOR", "2": "GND"}, C0402, fields={"MPN": "CL05B104KO5NNNC", "LCSC": "C1525"})
    s.place(C, "C4", "10n", (218.44, 81.28), {"1": "VSTOR", "2": "GND"}, C0402, fields={"Note": "CBYP, at pins 15/13"})
    s.place(C, "C5", "10n", (86.36, 132.08), {"1": "VREF", "2": "GND"}, C0402, fields={"Note": "CREF, C0G low leakage"})
    for ref, val, a, b in [("R1", ROC2, "VSOLAR", "VOC"), ("R2", ROC1, "VOC", "GND"), ("R3", ROV2, "VRDIV", "OV"),
                           ("R4", ROV1, "OV", "GND"), ("R5", RUV2, "VRDIV", "UV"), ("R6", RUV1, "UV", "GND")]:
        x = {"R1": 66.04, "R2": 66.04, "R3": 190.5, "R4": 190.5, "R5": 205.74, "R6": 205.74}[ref]
        y = 121.92 if ref in ("R1", "R3", "R5") else 137.16
        s.place(R, ref, f"{val / 1e6:g}M", (x, y), {"1": a, "2": b}, R0402, fields={"Note": "1 %"})
    pads = [("VSOLAR", "solar +"), ("GND", "solar -"), ("VCELL", "cell +"), ("GND", "cell -"),
            ("VSTOR", "rod cable + (head VBAT)"), ("GND", "rod cable -")]
    for i, (net, note) in enumerate(pads, 1):
        s.place(TP, f"TP{i}", net, (60.96 + (i - 1) * 15.24, 175.26), {"1": net}, "TestPoint:TestPoint_Pad_1.5x1.5mm",
                fields={"Note": note}, in_bom=False)
    s.pwr_flag("VSOLAR", (40.64, 40.64))
    s.pwr_flag("GND", (55.88, 40.64))
    ov, uv, mp = thresholds()
    lo, hi = thresholds(1.21), thresholds(1.27)
    for i, t in enumerate([
            f"VBAT_OV {ov:.2f} V ({lo[0]:.2f}-{hi[0]:.2f} V over VBIAS 1.21-1.27 V): LiFePO4 charge limit, below 3.6 V for the nRF52840.",
            f"VBAT_UV {uv:.2f} V ({lo[1]:.2f}-{hi[1]:.2f} V): head (VSTOR) disconnected below, protects the cell.",
            f"MPPT {mp:.0%} of the solar open-circuit voltage. OT_PROG = GND: no charging above 60 C. VBAT_OK not used.",
            "Cell LiFePO4 14250 on VCELL (>= 100 uF equivalent). Head current from VSTOR through the 2-core rod cable."]):
        s.text(t, (25.4, 228.6 + i * 5.08), 1.5)
    return s


if __name__ == "__main__":
    ov, uv, mp = thresholds()
    print(f"VBAT_OV {ov:.3f} V, VBAT_UV {uv:.3f} V, MPPT {mp:.1%}")
    sch = build()
    k.outputs(sch, HERE, NAME, REV, Path(__file__).name)
    print("wrote", NAME, "schematic, PDF, netlist, BOM, nets.md")
