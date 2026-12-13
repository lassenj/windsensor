"""Bill of materials and cost estimate for one Tern sensor (rev C5 head, PCB-04, PCB-03).

    python make_bom.py      -> bom.csv (comma separated) and the tables in README.md (between the markers)

Electronics lines come from the KiCad BOMs written by electronics/PCB-0*/pcb0*.py; prices below are looked up by
value. Prices in USD, small quantities, as found on 2026-12-13 (see SOURCES); "est." = rough estimate, not
looked up. Columns:
  one sensor  = cash out to build a single sensor: whole packs/lengths, PCB orders with set-up fees,
                JLCPCB assembly minimum of 2 boards, hand-soldered chips for 1 board,
  5 sensors   = cash out for five (packs used up first, then unit price x quantity),
  per sensor  = 5 sensors / 5.
"""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BATCH = 5                       # JLCPCB makes 5 boards
JLC_MIN_ASSEMBLED = 2           # JLCPCB assembles at least 2 of them

# value -> (unit price, LCSC part, source key, assembled by JLCPCB?)
ELEC_PRICE = {
    "E73-2G4M08S1C": (7.59, "C356849", "lcsc_e73", False),
    "TMAG5273A1QDBVR": (0.64, "C3716049", "lcsc_tmag", False),
    "TMR1215S": (1.50, "", "est", False),     # not at LCSC: DigiKey/Mouser (TMR1215S or LF11215TMR), by hand
    "LIS2DW12": (0.94, "C189624", "lcsc_lis", True),
    "BMP390": (3.00, "C5124834", "est", True),       # LCSC page shows no price to scripts: estimate
    "BQ25504RGTR": (3.32, "C2876746", "lcsc_bq", True),
    "22u": (0.30, "C90320", "est", True),      # Taiyo Yuden CBC3225T220MR
    "10u": (0.02, "", "est", True), "4u7": (0.01, "", "est", True), "100n": (0.005, "", "est", True),
    "10n": (0.005, "", "est", True), "4k7": (0.005, "", "est", True),
}
HIGH_OHM = 0.01                 # the M-ohm 1 % resistors of the BQ25504 dividers (est.)

# mechanical and other parts: (group, qty per sensor, part, unit price, first buy price, source, note)
MECH = [
    ("printed", 1, "head P-01a/b, P-02, P-03 (~14 cm3) + base housing and lid (not designed yet), PETG ~45 g "
     "incl. waste", 0.90, 20.00, "est", "1 kg spool ~20 USD"),
    ("bearing unit", 4, "polymer ball bearing igus xiros BB-684-B180-30-GL, 4 x 9 x 4, glass balls", 2.50, 10.00,
     "est", "price not looked up: igus shop"),
    ("bearing unit", 2, "hex bolt M4 x 30 ISO 4014 / DIN 931 A4", 0.30, 5.00, "est", "pack of 10-20"),
    ("bearing unit", 2, "nyloc nut M4 ISO 10511 / DIN 985 A4", 0.10, 3.00, "est", "pack of 20-50"),
    ("bearing unit", 2, "magnet D4 x 2 diametric N35", 0.30, 6.00, "est", "pack of 20"),
    ("bearing unit", 1, "brass tube 5 x 0.45, 13 mm cut into 2 x 1.0 + 2 x 5.5", 0.15, 4.00, "est", "300 mm tube"),
    ("body", 5, "bolt M2 x 6 ISO 4762 A4", 0.08, 5.00, "est", "pack of 50-100"),
    ("body", 5, "nut M2 ISO 4032 A4", 0.04, 3.00, "est", "pack of 50-100"),
    ("vane", 1, "hex bolt M8 x 20 ISO 4017 A4, head cut off, cut to 13.7 mm (counterweight)", 0.40, 4.00, "est",
     "pack of 10"),
    ("mast", 1, "carbon tube 8 x 6, ~0.5 m", 4.00, 8.00, "est", "1 m tube"),
    ("mast", 1, "2-core cable, ~0.7 m, through the rod", 0.40, 4.00, "est", "5 m roll"),
    ("base", 1, "LiFePO4 cell 14250 (1/2 AA), 3.2 V, 200-280 mAh", 4.00, 4.00, "est", ""),
    ("base", 1, "solar cells for the base lid, ~0.3-0.5 W", 3.00, 3.00, "est", "size depends on the base design"),
    ("base", 1, "mast-top mount, screws (not designed yet)", 2.00, 2.00, "est", ""),
    ("consumables", 1, "epoxy (slow), neutral-cure silicone, PTFE vent sticker", 1.00, 20.00, "est",
     "epoxy ~6, silicone ~6, vent stickers ~8"),
]

# PCB fab and assembly, per order of BATCH boards (JLCPCB price page, see SOURCES)
FAB = [
    # (board, item, cost per order, source, note)
    ("PCB-04", "PCB 2 layers, 0.8 mm, 5 pcs", 4.00, "est", "small board; 0.8 mm may add a little"),
    ("PCB-04", "Economic assembly set-up (one side: the back)", 8.18, "jlc_pcba", "TMAG5273 and E73 on the front: by hand"),
    ("PCB-04", "stencil", 1.50, "est", ""),
    ("PCB-04", "extended-part loading fee, 2 parts (LIS2DW12, BMP390)", 2 * 3.00, "jlc_pcba",
     "1.50-3 USD each depending on JLCPCB's current rate"),
    ("PCB-03", "PCB 2 layers, 1.6 mm, 16 x 16 mm, 5 pcs", 4.00, "est", ""),
    ("PCB-03", "Economic assembly set-up", 8.18, "jlc_pcba", ""),
    ("PCB-03", "stencil", 1.50, "est", ""),
    ("PCB-03", "extended-part loading fee, ~7 parts (BQ25504, inductor, 4 M-ohm values, C0G 10n)", 7 * 3.00,
     "jlc_pcba", ""),
    ("shipping", "JLCPCB (boards) + LCSC (E73, TMAG5273), economy", 25.00, "est", "very variable"),
    ("shipping", "DigiKey/Mouser (TMR latch), small order", 10.00, "est", "or add it to a larger order"),
]

SOURCES = {
    "lcsc_e73": "https://www.lcsc.com/product-image/C356849.html",
    "lcsc_tmag": "https://www.lcsc.com/product-detail/C3716049.html",
    "lcsc_bmp": "https://www.lcsc.com/product-detail/C5124834.html",
    "lcsc_lis": "https://www.lcsc.com/product-detail/C189624.html",
    "lcsc_bq": "https://jlcpcb.com/partdetail/TexasInstruments-BQ25504RGTR/C2876746",
    "jlc_pcba": "https://jlcpcb.com/help/article/pcb-assembly-price",
    "est": "",
}


def kicad_lines(board, csv_path):
    rows = []
    with open(csv_path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["Fitted"] != "yes":
                continue
            val = r["Value"]
            if val.endswith("M"):
                price, lcsc, src, jlc = HIGH_OHM, "", "est", True
            else:
                price, lcsc, src, jlc = ELEC_PRICE[val]
            part = f"{val} {r['Footprint'].split(':')[1]}"
            how = "JLCPCB assembly" if jlc else "hand-soldered (buy from LCSC)"
            rows.append((board, int(r["Qty"]), part, price, ("jlc" if jlc else "hand"), src,
                         f"{r['References']}; {how}", r["MPN"], lcsc or r["LCSC"]))
    return rows


def main():
    rows = []
    for g, q, part, unit, first, src, note in MECH:
        rows.append((g, q, part, unit, first, src, note, "", ""))
    rows += kicad_lines("PCB-04 parts", ROOT / "electronics/PCB-04_head/PCB-04_head_bom.csv")
    rows += kicad_lines("PCB-03 parts", ROOT / "electronics/PCB-03_base/PCB-03_base_bom.csv")
    out = []
    for g, q, part, unit, pack, src, note, mpn, lcsc in rows:
        if pack == "jlc":
            one, five = q * unit * JLC_MIN_ASSEMBLED, q * unit * BATCH
        elif pack == "hand":
            one, five = q * unit, q * unit * BATCH
        else:
            one, five = max(pack, q * unit), max(pack, q * unit * BATCH)
        out.append(dict(group=g, qty=q, part=part, mpn=mpn, lcsc=lcsc, unit_usd=round(unit, 3),
                        one_sensor_usd=round(one, 2), five_sensors_usd=round(five, 2),
                        per_sensor_usd=round(five / BATCH, 2),
                        source="est." if src == "est" else SOURCES[src], note=note))
    for b, item, cost, src, note in FAB:
        out.append(dict(group=b + " fab" if b != "shipping" else "shipping", qty=1, part=item, mpn="", lcsc="",
                        unit_usd=round(cost, 2), one_sensor_usd=round(cost, 2), five_sensors_usd=round(cost, 2),
                        per_sensor_usd=round(cost / BATCH, 2),
                        source="est." if src == "est" else SOURCES[src], note=note))
    with open(HERE / "bom.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)

    groups = {}
    for r in out:
        g = groups.setdefault(r["group"], [0.0, 0.0, 0.0])
        g[0] += r["one_sensor_usd"]
        g[1] += r["five_sensors_usd"]
        g[2] += r["per_sensor_usd"]
    tot = [sum(v[i] for v in groups.values()) for i in range(3)]
    lines = ["| Group | One sensor | 5 sensors | Per sensor (of 5) |", "|---|---:|---:|---:|"]
    for k, v in groups.items():
        lines.append(f"| {k} | {v[0]:.2f} | {v[1]:.2f} | {v[2]:.2f} |")
    lines.append(f"| **Total (USD)** | **{tot[0]:.0f}** | **{tot[1]:.0f}** | **{tot[2]:.0f}** |")
    lines += ["", "| Group | Qty | Part | LCSC | Unit | Per sensor | Note |", "|---|---:|---|---|---:|---:|---|"]
    for r in out:
        lines.append(f"| {r['group']} | {r['qty']} | {r['part']} | {r['lcsc']} | {r['unit_usd']:.2f} | "
                     f"{r['per_sensor_usd']:.2f} | {r['note']} |")
    readme = HERE / "README.md"
    s = readme.read_text(encoding="utf-8")
    a, b = "<!-- BOM:START -->", "<!-- BOM:END -->"
    s = s[:s.index(a) + len(a)] + "\n" + "\n".join(lines) + "\n" + s[s.index(b):]
    readme.write_text(s, encoding="utf-8", newline="\n")
    print(f"one sensor {tot[0]:.2f}, 5 sensors {tot[1]:.2f}, per sensor of 5 {tot[2]:.2f} USD")
    for k, v in groups.items():
        print(f"  {k:16s} {v[0]:8.2f} {v[1]:8.2f} {v[2]:7.2f}")


if __name__ == "__main__":
    main()
