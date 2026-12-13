# Backlog – windsensor "Tern"

Status: rev C5 modelled in build123d (`3D_design/tern_head.py`): rotor below the body, vane on top,
rod at 30°, one ball-bearing unit for vane and rotor, body in two bolted halves. Tick items off as they are done.

## Mechanics
- [x] **Finish rev C3** – rotor hanging below the body, clear of the 30° rod; triangular vane, short tail, balanced
- [x] Section drawing of the head (`3D_design/drawings/head_revC5_section.pdf/.dxf`)
- [x] **Rev C4: same bearing unit for vane and rotor** – shaft Ø4 × 30 glued in the hub, 2 × SMR74ZZ in the body,
      brass sleeve on the inner end, D4×2 diametric magnet on the shaft end; sensors on the E73 carrier
      (fixes C3: rotor not carried by its downward cone tip, 3.3 mm shaft seat, rotor–rod clearance now 3.8 mm)
- [x] **Bearings: igus xiros BB-684-B180-30-GL** (4 × 9 × 4, xirodur B180, glass balls) instead of SMR74ZZ – no rust;
      shafts M4×30 (16 mm shank), outer spacer 5.5 mm, body 59.2 mm (+6 mm)
      Datasheet (igus, _local/datasheets): 4600 rpm max (rotor ~3700 rpm at 40 m/s), static 10 N, dynamic 11 N,
      0.2 g, -40..+80 °C, shaft h6 / housing H7; check the M4 shank (often 3.9x) and the printed seat fit
- [ ] Bearing friction: start-up torque of the xiros bearings against the cup torque at 1 m/s; igus price and stock
- [ ] Magnetic check: field of the D4×2 magnets at TMAG5273A2 (1.7 mm gap) and DRV5032 (1.9 mm gap);
      effect of the steel bearings 2 mm and the A4 bolt head (slightly magnetic
      when cold-formed) under each magnet on the vane-angle accuracy
- [x] **Rev C5: body split** on the rod plane into two halves, 5 × M2×6 A4 bolts with nuts in hex pockets;
      bearings, shafts, carrier (in a groove) and rod are laid into the open half, the rod is clamped
- [x] **Rev C5: shafts = uncut hex bolts M4×25 ISO 4014 A4** – head inside the body (brass spacer, magnet on the
      head), spacer + nyloc nut M4 on the thread outside, hub glued over nut and thread end; body 53.2 mm (+3.2 mm)
- [x] Sealing: 45° bevel 0.8 mm on the outer split edge of both halves -> V-groove round the seam for silicone
- [ ] Water test of the sealed body (hose / immersion); vent membrane for the BMP390 vent
- [ ] Bolt shank: check the real shank diameter of the bought M4×30 bolts against the 4 mm bearing bore
      (rolled threads can have a reduced shank ~3.3 mm – then the bolt does not work as a shaft)
- [ ] Nut preload: no axial play but free spin – test on the first build; epoxy type for the hub pocket
- [x] Vane and rotor printable upright without support: vane one plate joined to the hub, flat bottom; rotor
      flat bottom, teardrop cups (45° max), arms flat strips 10 wide × 2 high; counterweight M8 stainless (bolt, head cut off)
- [ ] **Optimise for 3D printing** – FDM allowances on holes/fits, material (ASA/PETG), test coupons
- [ ] **Optimise assembly** – assembly order, press fits (bearings), glue points (nut pocket, magnet),
      drip edges, cable routing through the rod, serviceability
- [ ] Base housing and lid in build123d (solar cells, PCB-03 with BQ25504, LiFePO4 14250), top-level "Tern" assembly
      (head + rod + base)
- [x] Retire `model.py` (rev A), the ZWCAD drawing set (rev B) and the Onshape scripts: moved to `_bak/`
- [ ] Purchased-part sourcing: igus BB-684-B180-30-GL, M4×30 ISO 4014 A4, nyloc M4 A4, M2×6 + M2 nuts A4, brass tube 5 × 0.45,
      magnets D4×2 diametric, M8×20 ISO 4017 A4 (counterweight)
- [ ] **Test print + build** – print all parts, fit bearings, bolts, spacers, magnets; spin-down and start-up
      test of rotor and vane; balance the vane by filing the counterweight
- [ ] add sealing edge  to the housing so we can fill with conventional silicone sealant. 

## Electronics
- [x] PCB plan rev C (`electronics/README.md`): all electronics in the head (PCB-04), base power only,
      3-core cable, TMR switch for the rotor (DRV5032 too slow above ~13 m/s), SKiDL + KiCad 9, JLCPCB assembly
- [x] PCB part checks (plan step 2): TMAG5273A1, TMR bipolar latch (TMR1215S), LIS2DW12, BME280,
      E73 without 32 kHz crystal (LFRC), BQ25504, cell feeds the head directly (2-core cable), budget ~29 µA
- [x] Schematics PCB-04 head and PCB-03 base (KiCad 10, generated from Python, ERC clean)
- [x] Layout PCB-04 head (KiCad 10, placed and routed by script, DRC clean)
- [x] Fit check of PCB-04 in the 3D model (board STEP + E73 3.0 mm): no interference
- [x] Layout PCB-03 base (16 × 16 provisional, DRC clean)
- [x] JLCPCB order files for both boards (`tools/jlc_fab.py`: Gerbers, BOM, CPL); LCSC numbers for the ICs,
      100 nF and the inductor (Taiyo Yuden CBC3225T220MR, C90320)
- [x] TMR latch checked against the MultiDimension TMR121x datasheet: pin-out and sensing axis as assumed,
      switch points +-3.5 mT (4.0 max) -> 16 mT peak = 4 x; U3 shifted 0.475 mm (off-centre sensor area)
- [ ] **Create PCB** – step 6 of the plan: order; before that: PCB-03 size and pad positions once the base
      housing exists
- [ ] **Test PCB** – bring-up, current consumption in sleep and while advertising, harvester start-up from an
      empty cell, sensor readings against a reference
- [ ] RF test: BLE range from the masthead (halyard test, nRF dongle / nRF Connect), Coded PHY

## Software
- [x] USB pads on PCB-04 (VBUS, D−, D+) for the UF2 bootloader and CircuitPython (2026-12-13)
- [ ] **Create software** – nRF52840 firmware in CircuitPython (board definition, UF2 bootloader): TMAG5273 angle, TMR pulse count,
      BMP390, battery voltage; BLE advertising/GATT; low-power scheduling; calibration (vane offset, cup factor)
- [ ] Display / app side: data format, NMEA 0183/2000 or SignalK output

## Receiver
- [ ] **Build receiver unit** – BLE central on deck/below: receives the sensor data and passes it on
      (NMEA 0183/2000, SignalK, Wi-Fi); housing, power from the boat supply

## Documentation
- [x] Bill of materials and cost estimate (`bom/`): ~74 USD per sensor in a batch of 5, ~217 USD for a single one
- [ ] BOM: real prices for cell, solar, base; plain passives are matched by JLCPCB's BOM tool
- [x] Assembly guide with rendered pictures (`assembly/README.md`)
- [ ] Installation guide (photos of a real build), calibration procedure
