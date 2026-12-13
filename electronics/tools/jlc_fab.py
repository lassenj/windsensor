"""JLCPCB order files for a board: Gerbers + drill (zip), assembly BOM and placement (CPL), from the KiCad files.

    python tools/jlc_fab.py PCB-04_head     (or PCB-03_base)

Writes <board>/fab/: <board>_gerbers.zip, <board>_bom_jlc.csv, <board>_cpl_jlc.csv (comma separated).
JLCPCB assembles one side per board (Economic assembly); parts that are hand-soldered (HAND) and test/wire pads
(not in the BOM) are left out of BOM and CPL. Parts without an LCSC number keep an empty "LCSC Part #": JLCPCB's
BOM tool then proposes a part by value and footprint - check each proposal. Check the rotations in JLCPCB's
placement preview (their reel orientation can differ from KiCad's 0 deg, mostly for ICs).
"""
import csv
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kisch  # noqa: E402

import os  # noqa: E402


def run_cli(*args):
    return kisch.run_cli(str(kisch.kicad_dir() / "bin" / ("kicad-cli.exe" if os.name == "nt" else "kicad-cli")), *args)


EL = Path(__file__).resolve().parent.parent
BOARDS = {
    # board: (assembled side, hand-soldered refs)
    "PCB-04_head": ("bottom", {"U1", "U2", "U3"}),     # E73 + TMAG5273 on the front; TMR latch not stocked at LCSC
    "PCB-03_base": ("top", set()),
}
LAYERS = "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"


def main(name):
    side, hand = BOARDS[name]
    d = EL / name
    pcb = d / f"{name}.kicad_pcb"
    fab = d / "fab"
    tmp = fab / "gerbers"
    tmp.mkdir(parents=True, exist_ok=True)
    for f in tmp.iterdir():
        f.unlink()
    rc, out = run_cli("pcb", "export", "gerbers", "--layers", LAYERS, "--no-x2", "-o", str(tmp), str(pcb))
    assert rc == 0, out
    rc, out = run_cli("pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm",
                      "--excellon-separate-th", "-o", str(tmp) + "/", str(pcb))
    assert rc == 0, out
    zp = fab / f"{name}_gerbers.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(tmp.iterdir()):
            z.write(f, f.name)
    files = sorted(f.name for f in tmp.iterdir())
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()

    pos = fab / "pos.csv"
    rc, out = run_cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both",
                      "--exclude-dnp", "-o", str(pos), str(pcb))
    assert rc == 0, out
    with open(pos, encoding="utf-8") as f:
        placed = list(csv.DictReader(f))
    pos.unlink()

    bom_rows = []
    with open(d / f"{name}_bom.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            refs = [x for x in r["References"].split() if x not in hand]
            if refs and r["Fitted"] == "yes":
                bom_rows.append((r["Value"], refs, r["Footprint"].split(":")[1], r["LCSC"]))
    jlc_refs = {x for _, refs, _, _ in bom_rows for x in refs}
    with open(fab / f"{name}_bom_jlc.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for val, refs, fp, lcsc in bom_rows:
            w.writerow([val, ",".join(refs), fp, lcsc])
    n = 0
    with open(fab / f"{name}_cpl_jlc.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for p in placed:
            if p["Ref"] in jlc_refs:
                assert p["Side"] == side, f"{p['Ref']} is on {p['Side']}, JLCPCB assembles {side} only"
                w.writerow([p["Ref"], f"{float(p['PosX']):.3f}mm", f"{float(p['PosY']):.3f}mm",
                            "Top" if p["Side"] == "top" else "Bottom", f"{float(p['Rot']):.0f}"])
                n += 1
    missing = [x for _, refs, _, l in bom_rows if not l for x in refs]
    print(f"{name}: {zp.name} ({len(files)} files), BOM {len(bom_rows)} lines, CPL {n} parts on the {side}, "
          f"hand-soldered {sorted(hand) or 'none'}")
    print(f"  no LCSC number yet (JLCPCB proposes by value): {missing or 'none'}")


if __name__ == "__main__":
    kisch.kicad_dir()
    main(sys.argv[1])
