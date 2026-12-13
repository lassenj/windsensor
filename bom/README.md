# Bill of materials and cost estimate

One Tern sensor: rev C5 head, head board PCB-04, base board PCB-03, base parts. The full list with every part, its
LCSC number where known, unit price and source is [`bom.csv`](bom.csv); `python make_bom.py` rebuilds it and the
tables below from the KiCad BOMs (`../electronics/PCB-0*/*_bom.csv`) and the price list in the script.

**Status 2026-12-13 – an estimate, not a quote.** Prices are USD for small quantities. The chips marked with an
LCSC number were looked up on LCSC/JLCPCB, the bearing price is an estimate (igus shop not checked), the assembly fees on JLCPCB's price page;
everything marked "est." is a rough figure. The base (housing, solar cells, mount) and PCB-03's layout don't exist
yet, so their lines are placeholders. Tools, the 3D printer and customs/VAT are not included.

How the columns are meant:
- **One sensor** – cash out to build a single sensor: whole packs and lengths, both PCB orders with their set-up
  fees, JLCPCB's minimum of 2 assembled boards, the hand-soldered chips for one board.
- **5 sensors** – the same for five; packs are used up first.
- **Per sensor (of 5)** – the 5-sensor total divided by five.

<!-- BOM:START -->
| Group | One sensor | 5 sensors | Per sensor (of 5) |
|---|---:|---:|---:|
| printed | 20.00 | 20.00 | 4.00 |
| bearing unit | 28.00 | 68.00 | 13.60 |
| body | 8.00 | 8.00 | 1.60 |
| vane | 4.00 | 4.00 | 0.80 |
| mast | 12.00 | 24.00 | 4.80 |
| base | 9.00 | 45.00 | 9.00 |
| consumables | 20.00 | 20.00 | 4.00 |
| PCB-04 parts | 17.74 | 68.67 | 13.74 |
| PCB-03 parts | 7.43 | 18.58 | 3.72 |
| PCB-04 fab | 19.68 | 19.68 | 3.94 |
| PCB-03 fab | 34.68 | 34.68 | 6.94 |
| shipping | 35.00 | 35.00 | 7.00 |
| **Total (USD)** | **216** | **366** | **73** |

| Group | Qty | Part | LCSC | Unit | Per sensor | Note |
|---|---:|---|---|---:|---:|---|
| printed | 1 | head P-01a/b, P-02, P-03 (~14 cm3) + base housing and lid (not designed yet), PETG ~45 g incl. waste |  | 0.90 | 4.00 | 1 kg spool ~20 USD |
| bearing unit | 4 | polymer ball bearing igus xiros BB-684-B180-30-GL, 4 x 9 x 4, glass balls |  | 2.50 | 10.00 | price not looked up: igus shop |
| bearing unit | 2 | hex bolt M4 x 30 ISO 4014 / DIN 931 A4 |  | 0.30 | 1.00 | pack of 10-20 |
| bearing unit | 2 | nyloc nut M4 ISO 10511 / DIN 985 A4 |  | 0.10 | 0.60 | pack of 20-50 |
| bearing unit | 2 | magnet D4 x 2 diametric N35 |  | 0.30 | 1.20 | pack of 20 |
| bearing unit | 1 | brass tube 5 x 0.45, 13 mm cut into 2 x 1.0 + 2 x 5.5 |  | 0.15 | 0.80 | 300 mm tube |
| body | 5 | bolt M2 x 6 ISO 4762 A4 |  | 0.08 | 1.00 | pack of 50-100 |
| body | 5 | nut M2 ISO 4032 A4 |  | 0.04 | 0.60 | pack of 50-100 |
| vane | 1 | hex bolt M8 x 20 ISO 4017 A4, head cut off, cut to 13.7 mm (counterweight) |  | 0.40 | 0.80 | pack of 10 |
| mast | 1 | carbon tube 8 x 6, ~0.5 m |  | 4.00 | 4.00 | 1 m tube |
| mast | 1 | 2-core cable, ~0.7 m, through the rod |  | 0.40 | 0.80 | 5 m roll |
| base | 1 | LiFePO4 cell 14250 (1/2 AA), 3.2 V, 200-280 mAh |  | 4.00 | 4.00 |  |
| base | 1 | solar cells for the base lid, ~0.3-0.5 W |  | 3.00 | 3.00 | size depends on the base design |
| base | 1 | mast-top mount, screws (not designed yet) |  | 2.00 | 2.00 |  |
| consumables | 1 | epoxy (slow), neutral-cure silicone, PTFE vent sticker |  | 1.00 | 4.00 | epoxy ~6, silicone ~6, vent stickers ~8 |
| PCB-04 parts | 1 | 10u C_0603_1608Metric |  | 0.02 | 0.02 | C1; JLCPCB assembly |
| PCB-04 parts | 5 | 100n C_0402_1005Metric | C1525 | 0.01 | 0.03 | C2 C5 C6 C7 C8; JLCPCB assembly |
| PCB-04 parts | 1 | 4u7 C_0402_1005Metric |  | 0.01 | 0.01 | C9; JLCPCB assembly |
| PCB-04 parts | 2 | 4k7 R_0402_1005Metric |  | 0.01 | 0.01 | R1 R2; JLCPCB assembly |
| PCB-04 parts | 1 | E73-2G4M08S1C E73-2G4M08S1C | C356849 | 7.59 | 7.59 | U1; hand-soldered (buy from LCSC) |
| PCB-04 parts | 1 | TMAG5273A1QDBVR SOT-23-6 | C3716049 | 0.64 | 0.64 | U2; hand-soldered (buy from LCSC) |
| PCB-04 parts | 1 | TMR1215S SOT-23-3 |  | 1.50 | 1.50 | U3; hand-soldered (buy from LCSC) |
| PCB-04 parts | 1 | LIS2DW12 LGA-12_2x2mm_P0.5mm | C189624 | 0.94 | 0.94 | U4; JLCPCB assembly |
| PCB-04 parts | 1 | BMP390 Bosch_LGA-10_2x2mm_P0.5mm | C5124834 | 3.00 | 3.00 | U5; JLCPCB assembly |
| PCB-03 parts | 2 | 4u7 C_0603_1608Metric |  | 0.01 | 0.02 | C1 C2; JLCPCB assembly |
| PCB-03 parts | 1 | 100n C_0402_1005Metric | C1525 | 0.01 | 0.01 | C3; JLCPCB assembly |
| PCB-03 parts | 2 | 10n C_0402_1005Metric |  | 0.01 | 0.01 | C4 C5; JLCPCB assembly |
| PCB-03 parts | 1 | 22u L_1210_3225Metric | C90320 | 0.30 | 0.30 | L1; JLCPCB assembly |
| PCB-03 parts | 1 | 4.3M R_0402_1005Metric |  | 0.01 | 0.01 | R1; JLCPCB assembly |
| PCB-03 parts | 1 | 15M R_0402_1005Metric |  | 0.01 | 0.01 | R2; JLCPCB assembly |
| PCB-03 parts | 2 | 4.64M R_0402_1005Metric |  | 0.01 | 0.02 | R3 R6; JLCPCB assembly |
| PCB-03 parts | 2 | 5.36M R_0402_1005Metric |  | 0.01 | 0.02 | R4 R5; JLCPCB assembly |
| PCB-03 parts | 1 | BQ25504RGTR VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm | C2876746 | 3.32 | 3.32 | U1; JLCPCB assembly |
| PCB-04 fab | 1 | PCB 2 layers, 0.8 mm, 5 pcs |  | 4.00 | 0.80 | small board; 0.8 mm may add a little |
| PCB-04 fab | 1 | Economic assembly set-up (one side: the back) |  | 8.18 | 1.64 | TMAG5273 and E73 on the front: by hand |
| PCB-04 fab | 1 | stencil |  | 1.50 | 0.30 |  |
| PCB-04 fab | 1 | extended-part loading fee, 2 parts (LIS2DW12, BMP390) |  | 6.00 | 1.20 | 1.50-3 USD each depending on JLCPCB's current rate |
| PCB-03 fab | 1 | PCB 2 layers, 1.6 mm, 16 x 16 mm, 5 pcs |  | 4.00 | 0.80 |  |
| PCB-03 fab | 1 | Economic assembly set-up |  | 8.18 | 1.64 |  |
| PCB-03 fab | 1 | stencil |  | 1.50 | 0.30 |  |
| PCB-03 fab | 1 | extended-part loading fee, ~7 parts (BQ25504, inductor, 4 M-ohm values, C0G 10n) |  | 21.00 | 4.20 |  |
| shipping | 1 | JLCPCB (boards) + LCSC (E73, TMAG5273), economy |  | 25.00 | 5.00 | very variable |
| shipping | 1 | DigiKey/Mouser (TMR latch), small order |  | 10.00 | 2.00 | or add it to a larger order |
<!-- BOM:END -->

## Where the money goes
- **Bearings** (4 igus xiros BB-684-B180-30-GL polymer bearings with glass balls, ~10 USD per sensor, estimate)
  and the **E73 module** (~7.60 USD) are the two biggest single items. The polymer bearings don't rust at the
  masthead; their friction decides the low-wind start-up (backlog).
- **BMP390** instead of the BME280 (no humidity; the BMP280 is being discontinued): ~0.30 USD less (price is an
  estimate), and a current part with better pressure accuracy.
- **Fixed costs dominate a single build:** PCB orders, set-up and loading fees and shipping are ~89 USD whether
  you build one sensor or five.
- **BQ25504** stock at LCSC goes up and down (0–few hundred, 3.30–7.30 USD); check before ordering. Mouser/DigiKey
  carry it too.

## Assembly split
- JLCPCB (Economic assembly, one side): the back of PCB-04 (LIS2DW12, BMP390, passives) and the front of PCB-03.
  Order files: `electronics/PCB-0*/fab/` (see the electronics README, step 6).
- By hand: the **TMAG5273** (SOT-23-6) and the **E73** (castellated edge pads) on the front of PCB-04 – both bought
  from LCSC – and the **TMR latch** (SOT-23-3) on the back of PCB-04: LCSC doesn't stock it, it comes from
  DigiKey/Mouser (TMR1215S, MultiDimension).

## Still to fill in
- LCSC numbers for the plain passives (10 µF, 4.7 µF, 10 nF, 4.7 kΩ, the 4.3–15 MΩ 1 % dividers): left empty on
  purpose – JLCPCB's BOM tool proposes parts by value and footprint; check each. The 4.3/4.64/5.36/15 MΩ 1 % 0402
  values are rare; if JLCPCB has none, use the nearest stocked values and recompute the thresholds in
  `pcb03_base.py`.
- Real prices for the cell, solar cells, carbon tube and the base once it is designed.

Sources (2026-12-13): [E73 at LCSC](https://www.lcsc.com/product-image/C356849.html),
[TMAG5273A1 at LCSC](https://www.lcsc.com/product-detail/C3716049.html),
[BMP390 at LCSC](https://www.lcsc.com/product-detail/C5124834.html),
[BQ25504 at JLCPCB/LCSC](https://jlcpcb.com/partdetail/TexasInstruments-BQ25504RGTR/C2876746),
[igus xiros B180 glass-ball bearings](https://www.igus.eu/product/xiros_radial_B180_GL_B180),
[JLCPCB assembly prices](https://jlcpcb.com/help/article/pcb-assembly-price).
