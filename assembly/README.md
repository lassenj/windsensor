# Assembly – Tern head rev C5

How to put the head together: body, the two bearing units, electronics, vane and rotor.
The pictures are rendered from the model ([`3D_design/tern_head.py`](../3D_design/tern_head.py));
photos of a real build will follow. Time: about 1 hour plus epoxy curing.

## Parts

| Qty | Part | Note |
|---|---|---|
| 1 | P-01a body half +Y | [STL](../3D_design/stl/tern_P-01a_body_half_plusY_revC5.stl), bolt-head side, vent |
| 1 | P-01b body half −Y | [STL](../3D_design/stl/tern_P-01b_body_half_minusY_revC5.stl), nut pockets, carrier groove |
| 1 | P-02 vane | [STL](../3D_design/stl/tern_P-02_vane_revC5.stl) |
| 1 | P-03 rotor | [STL](../3D_design/stl/tern_P-03_rotor_revC5.stl) |
| 2 | hex bolt M4 × 30, ISO 4014 / DIN 931, A4 | the shafts, used as bought (16 mm shank, 14 mm thread) |
| 2 | nyloc nut M4, ISO 10511 / DIN 985, A4 | |
| 4 | polymer ball bearing igus xiros BB-684-B180-30-GL, 4 × 9 × 4 | xirodur B180 rings and cage, glass balls |
| 2 + 2 | brass tube 5 × 0.45 (ID 4.1), cut to 1.0 and 5.5 mm | spacers |
| 2 | magnet Ø4 × 2, diametrically magnetised, N35 | |
| 5 + 5 | bolt M2 × 6 ISO 4762 A4, nut M2 ISO 4032 A4 | close the body |
| 1 | hex bolt M8 × 20 ISO 4017 / DIN 933 A4, head cut off, cut to 13.7 mm | vane counterweight |
| 1 | PCB-04 head board with E73, TMAG5273 and TMR latch, 14.2 × 23.6 × 0.8 | [cost and sources](../bom/README.md) |
| 1 | carbon tube 8 × 6 | mast rod |
| – | 2-part epoxy (slow), neutral-cure silicone sealant, 2-core cable, PTFE vent sticker | |

Tools: 7 mm wrench, small flat-nose pliers, 1.5 mm hex key, side cutter.

**Before you start:** measure the shank of the M4 bolts. It must be 3.95–4.0 mm and must
slide into a bearing. Some cheap bolts have a thinner shank (rolled thread); those don't work
as shafts.

**Printing:** print both body halves split face down, without supports. Vane and rotor
print standing upright on their flat bottoms (as in the pictures), without supports: no
surface is flatter than 45°, only the pocket ceilings are bridged. Check that the
bearings drop into their seats in both halves.

## 1 · Build the two bearing units

![bearing unit, exploded](images/01_bearing_unit.png)

For each unit (vane and rotor are the same), from the bolt head outwards:

1. Put the 1 mm spacer on the bolt, against the head.
2. Slide on two bearings.
3. Glue a magnet with a drop of epoxy onto the middle of the bolt head. It sits on the axis;
   which way it points doesn't matter (the vane zero is calibrated in software).

Keep the two units apart while the epoxy cures – the magnets pull them together.

## 2 · Lay the bearing units into the body half −Y

![bearing units in the open body half](images/02_bearings_in_half.png)

1. Lay body half **−Y** (the one with the hex pockets and the groove) on the table, split
   face up.
2. Lay each unit into its seat: heads inside, threads out at the top and the bottom.
   The printed shoulder between the bearings holds them apart, and the lips hold them in.
3. On each thread put the 5.5 mm spacer, then screw on the nyloc nut with the 7 mm wrench.
   Hold the bare thread end with the pliers (that part ends up inside the hub).
4. Tighten until the unit has **no axial play but still spins freely**. Check with a finger
   on the head. The nyloc nut holds the setting.

## 3 · Electronics and rod

![carrier and rod laid in](images/03_carrier_and_rod.png)

1. Pull the cable through the rod and solder it to the carrier.
2. Lay the carrier into the groove, E73 module facing up, with the **TMAG5273 at the top**
   (under the vane magnet) and the TMR latch at the bottom. Both chips sit on the axis,
   1.6 mm (vane) and 2.4 mm (rotor) from the magnets.
3. Fix the carrier with a dab of silicone at each end.
4. Lay the rod into its half socket, pushed in up to the step.

## 4 · Close the body

![closing the body with the +Y half](images/04_close_body.png)

1. Put the five M2 nuts into the hex pockets of half −Y (outside face); a strip of tape
   holds them while you turn the body over.
2. Put half **+Y** on top, then the five M2 × 6 bolts from the +Y side.
3. Tighten crosswise, gently: the halves clamp the bearings and the rod. Don't crush the
   plastic.
4. Spin both bolts by hand: they must turn freely and evenly.
5. **Seal the seam.** Both halves have a 45° bevel on the outer edge, so the closed seam is
   a V-groove (1.6 mm wide, 0.8 mm deep) all round: body, lugs, rod socket, top and bottom
   faces. Fill it with neutral-cure silicone sealant (not acetic: it corrodes the
   electronics), smooth it with a wet finger, and also run a bead round the rod where it
   enters the socket. Leave the vent hole open (BMP390); cover it from inside with a
   breathable membrane (e.g. a PTFE vent sticker).

## 5 · Glue on vane and rotor

![vane and rotor go on last](images/05_hubs.png)

The hubs are the housings for the bolt ends: a hex pocket slides over spacer and nut,
and a blind bore takes the thread end.

1. Cut the head off the M8 bolt and cut the threaded part to 13.7 mm; deburr. Glue it into
   the vane's holder.
2. Fill the vane's hub pocket about half with epoxy and push the vane onto the top nut
   until the pocket rests on the nut. Wipe off any epoxy that reaches the body: the hub
   must not touch the body (0.5 mm gap).
3. Turn the head over and do the same with the rotor on the bottom nut.
4. Let it cure with the head upright, vane up, then rotor down; check the gap before
   the epoxy sets.

## 6 · Done

![assembled head](images/06_done.png)

Checks:
- the vane balances: hold the head with the axis horizontal; the vane stays put at any angle
  (if it doesn't, file the counterweight shorter);
- the rotor spins freely and runs down slowly; the vane turns with a light breath;
- the readings: vane angle and rotor pulses arrive over BLE (calibration: see the backlog).

To take it apart: the five M2 bolts open the body. Vane and rotor are glued to their bolts
and come out with the bearing units.
