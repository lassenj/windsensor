"""Slim BLE wind sensor - parametric head + rod + base model (CadQuery).
Units: mm. Head axis = Z. +X = forward (bow), rod runs aft-down from head to base.
"""
import math, json
import cadquery as cq

P = dict(
    body_od=12.0, body_wall=1.2, body_bot=-34.0, cap_top=0.0, cavity_top=-4.0,
    tube_od=4.0, tube_id=2.5, tube_bot=-3.5, tube_top=29.0,
    rod_od=8.0, rod_id=6.0, rod_angle=30.0, rod_len_shown=160.0, rod_joint_z=-26.0,
    sleeve_id=4.0, sleeve_od=5.5, sleeve_len=4.0,          # iglidur 4x5.5x4
    washer_id=4.2, washer_od=8.0, washer_t=0.8,             # iglidur thrust washer
    ring_od=10.0, ring_id=5.0, ring_h=3.0,                  # diametric NdFeB ring
    vane_hub_od=12.0, vane_hub_top=15.0,
    cup_hub_od=12.0, cup_hub_bot=16.0, cup_hub_top=33.4,
    cup_r=34.0, cup_d=18.0, cup_wall=0.8, arm_d=2.5, arm_z=26.0,
    pcb_d=9.2, pcb_t=0.8,
)
p = P

def zcyl(r, z0, h, x=0, y=0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(r).extrude(h)

def ztube(ro, ri, z0, h):
    return zcyl(ro, z0, h).cut(zcyl(ri, z0 - 1, h + 2))

parts = {}   # name -> (shape, group, color)
def add(name, shape, group, color):
    parts[name] = (shape, group, color)

# ---------------- FIXED -----------------
R = p['body_od'] / 2
body = zcyl(R, p['body_bot'], p['cap_top'] - p['body_bot'])
# rod socket (aft-down, 30 deg)
a = math.radians(p['rod_angle'])
d = (-math.cos(a), 0.0, -math.sin(a))
P0 = (0.0, 0.0, p['rod_joint_z'])
def along_rod(shape_z):   # shape built along +Z from origin -> rod direction at P0
    return shape_z.rotate((0, 0, 0), (0, 1, 0), -120).translate(P0)
sock = along_rod(zcyl(p['rod_od'] / 2 + 1.5, 0, 22))
body = body.union(sock)
# internal cavity + rod bore + tube bore + wire channel
cav = zcyl(R - p['body_wall'], p['body_bot'] + 1.5, p['cavity_top'] - p['body_bot'] - 1.5)
rodbore = along_rod(zcyl(p['rod_od'] / 2 + 0.05, 4, 30))
rodpass = along_rod(zcyl(p['rod_id'] / 2, -2, 8))
tubebore = zcyl(p['tube_od'] / 2, p['tube_bot'], 10)
wirech = zcyl(0.6, p['cavity_top'] - 0.5, 2.0, x=2.9)
wireslot = cq.Workplane("XY").box(3.0, 1.2, 1.2).translate((1.8, 0, -2.6))
body = body.cut(cav).cut(rodbore).cut(rodpass).cut(tubebore).cut(wirech).cut(wireslot)
add("body", body, "fixed", "#d9d9d9")

tube = ztube(p['tube_od'] / 2, p['tube_id'] / 2, p['tube_bot'], p['tube_top'] - p['tube_bot'])
tube = tube.cut(cq.Workplane("XY").box(2, 1.0, 1.2).translate((1.5, 0, -2.6)))  # wire exit slot
add("spindle_tube_316", tube, "fixed", "#8a8f99")
plug = zcyl(p['tube_id'] / 2, 26.0, p['tube_top'] - 26.0 + 0.9)
cone = cq.Solid.makeCone(p['tube_id'] / 2, 0.05, 1.1, cq.Vector(0, 0, p['tube_top'] + 0.9))
plug = plug.union(cq.Workplane().add(cone))
add("pivot_pin_hardened", plug, "fixed", "#5b6170")
# DRV5032 on sliver inside tube top, facing +X
sliver = cq.Workplane("XY").box(0.4, 2.0, 3.2).translate((-0.35, 0, 23.5))
add("drv_sliver_pcb", sliver, "fixed", "#2e7d32")
drv = cq.Workplane("XY").box(0.4, 1.1, 1.4).translate((0.05, 0, 23.5))
add("DRV5032_X2SON", drv, "fixed", "#111111")
# sensor disc PCB + TMAG5273 under tube end
tmag_h = 1.45
pcb_top = p['cavity_top'] - 0.2 - tmag_h
pcb = zcyl(p['pcb_d'] / 2, pcb_top - p['pcb_t'], p['pcb_t'])
add("sensor_disc_pcb", pcb, "fixed", "#2e7d32")
tmag = cq.Workplane("XY").box(2.9, 1.6, tmag_h).translate((0, 0, pcb_top + tmag_h / 2))
add("TMAG5273_SOT23", tmag, "fixed", "#111111")
# rod + cable
rod = along_rod(ztube(p['rod_od'] / 2, p['rod_id'] / 2, 4, p['rod_len_shown']))
add("rod_carbon_8x6", rod, "fixed", "#222222")
cable = along_rod(zcyl(1.4, -1, p['rod_len_shown'] + 5))   # 5-core ~2.8 mm
add("cable_5core_2.8", cable, "fixed", "#c0392b")
washer = ztube(p['washer_od'] / 2, p['washer_id'] / 2, 0.0, p['washer_t'])
add("thrust_washer_iglidur", washer, "fixed", "#e0a030")

# ---------------- VANE (rotates) -----------------
z0 = p['washer_t']
hub = zcyl(p['vane_hub_od'] / 2, z0, p['vane_hub_top'] - z0)
hub = hub.cut(zcyl(p['ring_od'] / 2, z0 + 0.5, p['ring_h']))            # embedded magnet pocket (print pause)
hub = hub.cut(zcyl(2.3, z0, 20))                                       # clearance bore
s1z = z0 + p['ring_h'] + 1.0
s2z = p['vane_hub_top'] - p['sleeve_len']
for sz in (s1z, s2z):
    hub = hub.cut(zcyl(p['sleeve_od'] / 2, sz, p['sleeve_len']))
boom_z = 6.0
boom = cq.Workplane("YZ").workplane(offset=-108).center(0, boom_z).circle(1.5).extrude(108 - 4)
cwboom = cq.Workplane("YZ").workplane(offset=4).center(0, boom_z).circle(1.5).extrude(26)
cw = cq.Workplane("YZ").workplane(offset=26).center(0, boom_z).circle(4.5).extrude(12)
fin = cq.Workplane("XY").box(42, 1.2, 30).translate((-88, 0, boom_z + 4))
vane = hub.union(boom).union(cwboom).union(cw).union(fin)
add("vane_hub_boom_fin", vane, "vane", "#1f77b4")
ring = ztube(p['ring_od'] / 2, p['ring_id'] / 2, z0 + 0.5, p['ring_h'])
add("ring_magnet_10x5x3_diametric", ring, "vane", "#b03a2e")
for i, sz in enumerate((s1z, s2z)):
    add(f"vane_sleeve_{i+1}", ztube(p['sleeve_od'] / 2, p['sleeve_id'] / 2, sz, p['sleeve_len']), "vane", "#e0a030")

# ---------------- CUPS (rotates) -----------------
cb, ct = p['cup_hub_bot'], p['cup_hub_top']
chub = zcyl(p['cup_hub_od'] / 2, cb, ct - cb)
chub = chub.cut(zcyl(2.3, cb - 1, 30.4 - cb + 1))                        # bore up to jewel
chub = chub.cut(zcyl(1.5, 30.4, 1.5))                                   # jewel pocket
cs1, cs2 = cb + 1.0, 24.5
for sz in (cs1, cs2):
    chub = chub.cut(zcyl(p['sleeve_od'] / 2, sz, p['sleeve_len']))
mag_hole = cq.Workplane("YZ").workplane(offset=2.2).center(0, 23.5).circle(1.0).extrude(2.2)
chub = chub.cut(mag_hole)
arms = None
cups = None
for k in range(3):
    ang = 120 * k
    arm = cq.Workplane("YZ").workplane(offset=5).center(0, p['arm_z']).circle(p['arm_d'] / 2).extrude(p['cup_r'] - 5)
    ro = p['cup_d'] / 2
    shell = cq.Workplane("XY").sphere(ro).cut(cq.Workplane("XY").sphere(ro - p['cup_wall']))
    shell = shell.cut(cq.Workplane("XY").box(3 * ro, 3 * ro, 3 * ro).translate((0, -1.5 * ro, 0)))  # open toward -Y
    shell = shell.translate((p['cup_r'], 0, p['arm_z']))
    arm = arm.union(shell).rotate((0, 0, 0), (0, 0, 1), ang)
    arms = arm if arms is None else arms.union(arm)
cupass = chub.union(arms)
add("cup_hub_arms_cups", cupass, "cups", "#2ca02c")
for i, sz in enumerate((cs1, cs2)):
    add(f"cup_sleeve_{i+1}", ztube(p['sleeve_od'] / 2, p['sleeve_id'] / 2, sz, p['sleeve_len']), "cups", "#e0a030")
jewel = zcyl(1.5, 30.4, 1.5)
jewel = jewel.cut(cq.Workplane().add(cq.Solid.makeCone(0.9, 0.05, 0.6, cq.Vector(0, 0, 30.4))))
add("sapphire_cup_jewel", jewel, "cups", "#7fb3d5")
smag = cq.Workplane("YZ").workplane(offset=2.4).center(0, 23.5).circle(1.0).extrude(2.0)
add("speed_magnet_2x2", smag, "cups", "#b03a2e")

# ---------------- BASE (separate, at mast top) -----------------
def build_base():
    bp = {}
    L, W, H, wall = 70.0, 44.0, 26.0, 2.0
    box = cq.Workplane("XY").box(L, W, H).translate((0, 0, H / 2)).edges("|Z").fillet(4)
    inner = cq.Workplane("XY").box(L - 2 * wall, W - 2 * wall, H - wall).translate((0, 0, wall + (H - wall) / 2))
    # rod socket at front, 30 deg up/forward
    a = math.radians(30)
    sp = (L / 2 - 3, 0, 11.0)
    sock = cq.Workplane("XY").circle(5.5).extrude(26).rotate((0, 0, 0), (0, 1, 0), 60).translate(sp)
    housing = box.union(sock).cut(inner)
    housing = housing.cut(cq.Workplane("XY").circle(4.05).extrude(40).rotate((0, 0, 0), (0, 1, 0), 60).translate((sp[0] + 4 * math.cos(a), 0, sp[2] + 4 * math.sin(a))))
    housing = housing.cut(cq.Workplane("XY").circle(3.0).extrude(30).rotate((0, 0, 0), (0, 1, 0), 60).translate((sp[0] - 8 * math.cos(a), 0, sp[2] - 8 * math.sin(a))))
    # vent hole for BME280 (ePTFE membrane), side wall
    housing = housing.cut(cq.Workplane("XZ").center(-5, 8).circle(3).extrude(30).translate((0, 0, 0)))
    bp["base_housing"] = (housing, "base", "#d9d9d9")
    lid = cq.Workplane("XY").box(L, W, 1.6).translate((0, 0, H + 0.8)).edges("|Z").fillet(4)
    bp["lid"] = (lid, "base", "#bbbbbb")
    solar = cq.Workplane("XY").box(L - 6, W - 6, 0.6).translate((0, 0, H + 1.6 + 0.3))
    bp["solar_cells_64x38"] = (solar, "base", "#1b2a49")
    batt = cq.Workplane("YZ").circle(7.25).extrude(25.0).translate((-30, 8, wall + 7.6))
    bp["LiFePO4_14250"] = (batt, "base", "#e67e22")
    holder = cq.Workplane("XY").box(27, 16, 3).translate((-17.5, 8, wall + 1.5)).cut(
        cq.Workplane("YZ").circle(7.35).extrude(30).translate((-32, 8, wall + 7.6)))
    bp["battery_cradle"] = (holder, "base", "#888888")
    pcb = cq.Workplane("XY").box(36, 18, 1.0).translate((10, -10, wall + 4 + 0.5))
    bp["main_pcb_36x18"] = (pcb, "base", "#2e7d32")
    for nm, (dx, dy, sx, sy, sz) in {
        "nRF52840_module_E73": (17, -10, 18, 13, 2.2),
        "BQ25570": (2, -14, 3.5, 3.5, 0.9),
        "LSM6DSO_IMU": (2, -6, 2.5, 3.0, 0.9),
        "BME280": (-5, -17, 2.5, 2.5, 0.95),
    }.items():
        top = wall + 5
        bp[nm] = (cq.Workplane("XY").box(sx, sy, sz).translate((dx, dy, top + sz / 2)), "base", "#111111")
    standoffs = None
    for sx_, sy_ in ((-6, -17), (26, -17), (-6, -3), (26, -3)):
        s = zcyl(1.8, wall, 4, x=sx_, y=sy_)
        standoffs = s if standoffs is None else standoffs.union(s)
    bp["standoffs"] = (standoffs, "base", "#888888")
    rod = cq.Workplane("XY").circle(4).circle(3).extrude(60).rotate((0, 0, 0), (0, 1, 0), 60).translate((sp[0] + 4 * math.cos(a), 0, sp[2] + 4 * math.sin(a)))
    bp["rod_stub"] = (rod, "base_rod", "#222222")
    plate = cq.Workplane("XY").box(90, 50, 3).translate((0, 0, -1.5))
    bp["masthead_plate"] = (plate, "base_rod", "#999999")
    return bp

base_parts = build_base()

if __name__ == "__main__":
    import os
    os.makedirs("out", exist_ok=True)
    for setname, pdict in (("head", parts), ("base", base_parts)):
        asm = cq.Assembly(name=f"windsensor_{setname}")
        for n, (s, g, c) in pdict.items():
            asm.add(s, name=n, color=cq.Color(c))
        asm.save(f"out/windsensor_{setname}.step")
        for n, (s, g, c) in pdict.items():
            cq.exporters.export(s, f"out/stl_{setname}_{n}.stl", tolerance=0.02, angularTolerance=0.15)
    json.dump({n: [g, c] for n, (s, g, c) in {**parts, **base_parts}.items()}, open("out/meta.json", "w"), indent=1)
    print("exported", len(parts), "head parts,", len(base_parts), "base parts")
