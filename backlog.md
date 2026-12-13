# Backlog – windsensor "Tern"

Status: rev C3 modelled in build123d (`3D_design/tern_revC3.py`): rotor below the body, vane on top,
rod at 30°. Tick items off as they are done.

## Mechanics
- [x] **Finish rev C3** – rotor hanging below the body, clear of the 30° rod; triangular vane, short tail, balanced
- [x] Section drawing of the head (`3D_design/drawings/head_revC3_section.pdf/.dxf`)
- [ ] Rotor shaft seat: the Ø4 shaft is pressed only 3.3 mm into the body boss – lengthen the boss or
      let the shaft pass into the cavity (PCB-05 is in the way today)
- [ ] Rotor–rod clearance is 2.6 mm (target 3); lower the cups by 0.5 mm if needed
- [ ] **Optimise for 3D printing** – print orientation per part, support-free overhangs (vane booms, cup shells,
      rotor flange), print pauses (vane magnet), FDM allowances on holes/fits, material (ASA/PETG), test coupons
- [ ] **Optimise assembly** – assembly order, press fits (pins, jewels, sleeves), glue points, retention of the
      hubs against lifting, drip edges / drain holes, cable routing through the rod, serviceability
- [ ] Base housing and lid in build123d (solar cells, BQ25570, LiFePO4 14250), top-level "Tern" assembly
      (head + rod + base)
- [ ] Retire `model.py` (rev A) and the ZWCAD drawing set (rev B), or regenerate the drawings from rev C3
- [ ] Magnet sourcing: 10×5×3 diametric ring (vane), Ø3×3 axial (rotor speed); check field at the sensors
- [ ] **Test print + build** – print all parts, fit sleeves, pins, jewels, magnets; spin-down and start-up
      test of rotor and vane; balance the vane by trimming the brass

## Electronics
- [ ] **Create PCB** – schematic and layout (KiCad): PCB-01 sensor disc (TMAG5273), speed board (DRV5032),
      PCB-04 E73 carrier, PCB-03 base (BQ25570, cell); BQ25570 resistor values; 2-core cable through the rod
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
