# Backlog – windsensor "Tern"

Status: rev C4 modelled in build123d (`3D_design/tern_head.py`): rotor below the body, vane on top,
rod at 30°, one ball-bearing unit for vane and rotor. Tick items off as they are done.

## Mechanics
- [x] **Finish rev C3** – rotor hanging below the body, clear of the 30° rod; triangular vane, short tail, balanced
- [x] Section drawing of the head (`3D_design/drawings/head_revC4_section.pdf/.dxf`)
- [x] **Rev C4: same bearing unit for vane and rotor** – shaft Ø4 × 30 glued in the hub, 2 × SMR74ZZ in the body,
      brass sleeve on the inner end, D4×2 diametric magnet on the shaft end; sensors on the E73 carrier
      (fixes C3: rotor not carried by its downward cone tip, 3.3 mm shaft seat, rotor–rod clearance now 3.8 mm)
- [ ] Bearing friction: start-up torque of SMR74ZZ (shielded) vs. open SMR74 or igus xiros polymer bearings,
      against the cup torque at 1 m/s; decide grease/oil
- [ ] Magnetic check: field of the D4×2 magnets at TMAG5273A2 (1.7 mm gap) and DRV5032 (1.9 mm gap);
      effect of the steel bearings 2 mm from each magnet on the vane-angle accuracy
- [ ] Body split: the carrier must go into the closed cavity – split the body (e.g. bottom cap with the rotor
      bearing seat, or a side split) and decide the joint (glue, snap, screws)
- [ ] **Optimise for 3D printing** – print orientation per part, support-free overhangs (vane booms, cup shells,
      rotor flange), FDM allowances on holes/fits, material (ASA/PETG), test coupons
- [ ] **Optimise assembly** – assembly order, press fits (bearings), glue points (shaft, brass sleeve, magnet),
      drip edges, cable routing through the rod, serviceability
- [ ] Base housing and lid in build123d (solar cells, BQ25570, LiFePO4 14250), top-level "Tern" assembly
      (head + rod + base)
- [ ] Retire `model.py` (rev A) and the ZWCAD drawing set (rev B), or regenerate the drawings from rev C4
- [ ] Purchased-part sourcing: SMR74ZZ, shaft Ø4 h6 × 30, brass tube 5 × 0.45, magnets D4×2 diametric
- [ ] **Test print + build** – print all parts, fit bearings, shafts, sleeves, magnets; spin-down and start-up
      test of rotor and vane; balance the vane by trimming the brass

## Electronics
- [ ] **Create PCB** – schematic and layout (KiCad): PCB-04 E73 carrier with TMAG5273 (top end, on axis)
      and DRV5032 (bottom end, on axis), PCB-03 base (BQ25570, cell); BQ25570 resistor values; 2-core cable through the rod
- [ ] **Test PCB** – bring-up, current consumption in sleep and while advertising, harvester start-up from an
      empty cell, sensor readings against a reference
- [ ] RF test: BLE range from the masthead (halyard test, nRF dongle / nRF Connect), Coded PHY
- [ ] Decide location of IMU (heel/pitch) and BME280

## Software
- [ ] **Create software** – nRF52840 firmware (Zephyr / nRF Connect SDK): TMAG5273 angle, DRV5032 pulse count,
      BME280, battery voltage; BLE advertising/GATT; low-power scheduling; calibration (vane offset, cup factor)
- [ ] Display / app side: data format, NMEA 0183/2000 or SignalK output

## Receiver
- [ ] **Build receiver unit** – BLE central on deck/below: receives the sensor data and passes it on
      (NMEA 0183/2000, SignalK, Wi-Fi); housing, power from the boat supply

## Documentation
- [ ] **Create bill of materials (BOM)** – printed parts, purchased parts with sources and prices, PCBs, rod,
      fasteners, consumables
- [ ] Assembly and installation guide (photos), calibration procedure
