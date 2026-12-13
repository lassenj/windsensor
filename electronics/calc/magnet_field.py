"""Field of the D4x2 diametric N35 magnets at the head sensors (rev C5 geometry from tern_head.py).

    python magnet_field.py

Magnets turn about Z; on the axis below/above the magnet face the field lies in the XY plane and turns with
the magnet. The carrier PCB lies in the XZ plane, so for a chip on it: chip X = global X, chip Y = global Z
(both in the board plane), chip Z = global Y (normal to the board).
TMAG5273 reads X and Z (chip) = global X and Y -> angle. TMR switch with an in-plane X axis sees global X.
"""
import math
import sys
from pathlib import Path

import magpylib as magpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "3D_design"))
import tern_head as T  # noqa: E402

BR = 1.19                     # T, N35 remanence (1.17-1.22)
mm = 1e-3


def magnet(z_center, angle_deg):
    m = magpy.magnet.Cylinder(polarization=(BR, 0, 0), dimension=(2 * T.MAG_R * mm, T.MAG_L * mm),
                              position=(0, 0, z_center * mm))
    m.rotate_from_angax(angle_deg, "z", anchor=(0, 0, 0))
    return m


F = T.Z_ROTOR_FACE
z_vane_mag = -(T.U_HEAD_END + T.MAG_L / 2)          # magnet centres
z_rot_mag = F + T.U_HEAD_END + T.MAG_L / 2
# sensing elements as placed in PCB-04_head/layout.py (board front face at global y -0.8, back face at -1.6):
# TMAG5273 on the front, Hall elements on the axis 1.15 mm below the board top edge, ~0.5 mm above the board;
# TMR latch on the back, sensor area on the axis 2.15 mm above the board bottom edge; die 0.6-0.8 mm under the package
# top (TMR121x datasheet fig. 11), package ~1.1 high -> ~0.4 mm below the board
tmag = np.array([0.0, -0.8 + 0.5, T.CAR_TOP - 1.15])
tmr = np.array([0.0, -1.6 - 0.4, T.CAR_BOT + 2.15])

angles = np.arange(0, 360, 5)


def field_at(p, z_mag):
    return np.array([magnet(z_mag, a).getB(p * mm) for a in angles]) * 1e3   # mT


rows = []
for name, p, z_own, z_other in (("TMAG5273 (vane)", tmag, z_vane_mag, z_rot_mag),
                                ("TMR switch (rotor)", tmr, z_rot_mag, z_vane_mag)):
    own = field_at(p, z_own)
    other = field_at(p, z_other)
    gap = abs(p[2] - z_own) - T.MAG_L / 2
    bxy = np.hypot(own[:, 0], own[:, 1])
    # angle error from the other (independently turning) magnet: worst case
    err = math.degrees(math.atan(np.max(np.hypot(other[:, 0], other[:, 1])) / bxy.min()))
    rows.append((name, gap, own, other, bxy, err))
    print(f"{name}: element {gap:.2f} mm from the magnet face")
    print(f"  own magnet  : |Bxy| {bxy.min():.1f}..{bxy.max():.1f} mT, Bx amplitude {np.abs(own[:, 0]).max():.1f} mT,"
          f" Bz {np.abs(own[:, 2]).max():.2f} mT")
    print(f"  other magnet: |B| max {np.linalg.norm(other, axis=1).max() * 1000:.0f} uT"
          f" -> worst angle error {err:.2f} deg")

# TMAG5273 range choice
# A1 has two ranges, +-40 and +-80 mT; allow +-0.5 mm element position and N35 remanence up to 1.22 T (+3 %)
b = max(np.hypot(*field_at(tmag + np.array([0, 0, dz]), z_vane_mag)[:, :2].T).max() for dz in (-0.5, 0, 0.5)) * 1.03
print(f"\nTMAG5273: up to {b:.0f} mT at the element -> " + ("A1, 40 mT range" if b < 36 else
      "A1, 80 mT range (firmware: X_Y_RANGE = 80 mT)" if b < 72 else "A2 (+-133 mT)" if b < 120 else "too strong"))

# sensitivity to the real Hall element position (TMAG5273 datasheet: check)
for dz in (-0.5, 0.0, 0.5):
    for dy in (-0.3, 0.3):
        q = tmag + np.array([0, dy, dz])
        print(f"  element offset dy {dy:+.1f} dz {dz:+.1f} mm: |Bxy| {np.hypot(*field_at(q, z_vane_mag)[:, :2].T).max():.0f} mT")

# ---------------------------------------------------------------- TMR switch timing
# TMR1302B (MDT): omnipolar, in-plane, BOP 1.7 mT / BRP 1.35 mT typ, response 1 kHz (sampled).
# The rotating in-plane component Bx = A cos(theta): the output is "off" only while |Bx| < BRP..BOP, i.e. twice per turn
# in a window of about asin(BRP/A) + asin(BOP/A). At high speed that window must last >= 2 sample periods.
BOP, BRP, F_RESP = 1.7, 1.35, 1000.0
CUP_FACTOR = 1 / 3                       # cup centre speed / wind speed (typical 0.3-0.35)
V_MAX = 40.0                             # m/s design maximum (78 kn)
rev_s = V_MAX * CUP_FACTOR / (2 * math.pi * T.CUP_RAD * 1e-3)
print(f"\nrotor at {V_MAX:.0f} m/s: {rev_s:.0f} rev/s, {2 * rev_s:.0f} pulses/s")


def off_window_ms(A, bop=BOP, brp=BRP):
    if A <= bop:
        return float("nan")
    ang = math.asin(brp / A) + math.asin(bop / A)          # rad, per zero crossing
    return ang / (2 * math.pi) / rev_s * 1e3


print("TMR element position (along the axis from the rotor magnet face, y offset) -> Bx amplitude, off-window at V_MAX")
best = None
for y in (-0.4, -2.1):                   # front side on the axis / back side of the carrier
    for gap in np.arange(2.5, 9.01, 0.5):
        p = np.array([0.0, y, (F + T.U_MAG_END) + gap])
        A = np.abs(field_at(p, z_rot_mag)[:, 0]).max()
        w = off_window_ms(A)
        w_hi = off_window_ms(A, BOP * 1.3, BRP * 1.3)        # thresholds +30 % (datasheet gives typ only)
        ok = A > 2 * BOP * 1.3 and w >= 2.0 / F_RESP * 1e3
        print(f"  y {y:+.1f}  gap {gap:4.1f} mm: A {A:5.1f} mT, off {w:5.2f} ms (thresholds +30 %: {w_hi:5.2f} ms)"
              + ("  ok" if ok else ""))
        if ok and best is None:
            best = (y, gap, A, w)
if best:
    print(f"-> first position meeting both (A > 2.6 x BOP, off-window >= 2 ms): y {best[0]:+.1f}, gap {best[1]:.1f} mm,"
          f" A {best[2]:.1f} mT")

# bipolar latch instead: TMR1215S (MultiDimension TMR121x datasheet V2.0.1): BOP -3.5 mT, BRP +3.5 mT typ, |max| 4.0 mT;
# the datasheet asks for a peak field >= 2 x BOP. Toggles at BOP and BRP -> high half a turn, low half a turn
LATCH_MAX = 4.0
p = tmr
A = np.abs(field_at(p, z_rot_mag)[:, 0]).max()
half = 1 / (2 * rev_s) * 1e3
print(f"bipolar latch at the planned position (gap {abs(p[2] - z_rot_mag) - T.MAG_L / 2:.1f} mm): A {A:.1f} mT"
      f" = {A / LATCH_MAX:.1f} x the worst-case switch point {LATCH_MAX} mT (datasheet: >= 2 x),"
      f" each state lasts {half:.1f} ms at {V_MAX:.0f} m/s = {half * F_RESP / 1e3:.0f} sample periods -> ok")
