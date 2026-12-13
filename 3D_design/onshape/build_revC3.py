"""Rev C2 -> rev C3: cup rotor hanging below the body (clear of the 30 deg rod), body/PCB in the middle,
vane on top with a triangular fin close to the axis. Edits in place where a part exists.

  python build_revC3.py body purchased rotor vane assembly

Rev C3 layout (z = 0 at the top of the body, spindle axis = Z, rod leaves towards -X at 30 deg from z -28):
  vane    : tube 4x2.5 z -3.5..14 fixed in the body top, washer 0..0.8, hub 0.8..18.4 on 2 sleeves 4x5.5x4,
            ring magnet 10x5x3 at 1.6..4.6 above the TMAG5273 on PCB-01, pivot pin + jewel at the top
  rotor   : shaft D4 fixed in a boss under the body (z -35.7..-68.1, cone tip down), hub hangs on the tip
            (jewel in the hub floor), sleeve at the top, speed magnet D3x3 at x 5.2 below the DRV5032 board
  cups    : centre z -66 -> 3 mm below the rod at the worst radius (r 38.5)
"""
import math
import sys
import urllib.parse as u

import onshape_sync as o
import osfeat as F
from build_revC2 import rect, delete_after, vane_moment, RHO_PRINT, RHO_BRASS

C = o.cfg()
ST = C["studios"]

Z_ARM = -66.0                 # cup centre height
Z_HUB_TOP, Z_HUB_BOT = -40.0, -70.5
X_SPEED = 5.2                 # speed magnet / DRV5032 position
Z_BOOM = 5.0                  # vane booms
FIN = [(-6.0, Z_BOOM - 1.5), (-68.0, Z_BOOM - 1.5), (-68.0, Z_BOOM + 38.5)]   # triangle, 1240 mm2
X_HOLDER = 8.0
Z_VANE_TOP = 18.4
Z_ROTOR_REF = -69.0           # jewel-seat floor of the rotor (upward face on the axis, used for the mate)


def body():
    S = F.Studio(ST["P-01 Body"])
    prof = [(2, 0), (6, 0), (6, -9), (8.5, -11.5), (8.5, -36.5), (3.5, -36.5), (3.5, -39), (2, -39), (2, -35.7),
            (0, -35.7), (0, -35), (7.3, -35), (7.3, -13), (4.8, -13), (4.8, -5.65), (4.2, -5.65), (4.2, -4),
            (0, -4), (0, -3.5), (2, -3.5)]
    S.update_sketch("S1 body half-profile (r,z) mm", polys=[prof])
    S.set_params(next(f["featureId"] for f in S.features() if f["name"].startswith("R0 body revolve")),
                 new_name="R0 body revolve (tube seat D4, stop ring, 45deg step, rotor-shaft boss D7)")
    S.check()


def purchased():
    S = F.Studio(ST["Head purchased"])

    def rev(old, name, poly, axis=None):
        S.update_sketch("S " + old, new_name="S " + name, polys=[poly])
        S.set_params(old, new_name=name)
        F.name_feature_part(S, S.feature(name)["featureId"], name, C)

    rev("Spindle tube 5x4x32.5 (1.4301)", "Spindle tube 4x2.5x17.5 (1.4401)", rect(1.25, -3.5, 2.0, 14.0))
    rev("Pivot pin D4x6.1 cone tip", "Pivot pin 2.5x5 cone tip",
        [(0, 11.0), (1.25, 11.0), (1.25, 14.9), (0.05, 16.0), (0, 16.0)])
    rev("Jewel 3x1.5 sapphire (vane)", "Jewel 3x1.5 sapphire (vane)",
        [(0, 16.9), (0, 16.0), (0.9, 15.4), (1.5, 15.4), (1.5, 16.9)])
    rev("Sleeve iglidur 5x7x4 #1 (rotor)", "Sleeve iglidur 4x5.5x4 #1 (vane)", rect(2.0, 5.6, 2.75, 9.6))
    rev("Sleeve iglidur 5x7x4 #2 (rotor)", "Sleeve iglidur 4x5.5x4 #2 (vane)", rect(2.0, 9.6, 2.75, 13.6))
    rev("Sleeve iglidur 5x7x4 #3 (vane)", "Sleeve iglidur 4x5.5x4 #3 (rotor)", rect(2.0, Z_HUB_TOP - 4, 2.75, Z_HUB_TOP))
    rev("Thrust washer iglidur 5.2/10x0.8", "Thrust washer iglidur 4.2/8x0.8", rect(2.1, 0, 4.0, 0.8))
    rev("Ring magnet 12x6x3 diametric (vane)", "Ring magnet 10x5x3 diametric (vane)", rect(2.5, 1.6, 5.0, 4.6))
    # speed magnet: vertical D3x3 under the DRV board (revolve about a vertical construction line)
    S.update_sketch("_Axis speed magnet", construction=[((X_SPEED, Z_HUB_TOP - 6), (X_SPEED, Z_HUB_TOP + 2))])
    rev("Speed magnet D2x2 N52 (rotor)", "Speed magnet D3x3 N52 axial (rotor)",
        rect(X_SPEED, Z_HUB_TOP - 3, X_SPEED + 1.5, Z_HUB_TOP))

    def flat(old, name, poly, depth):
        S.update_sketch("S " + old, new_name="S " + name, polys=[poly])
        f = S.feature(old)
        f["name"] = name
        f["parameters"] = [p for p in f["parameters"] if not p["parameterId"].startswith("startOffset")]
        for p in f["parameters"]:
            if p["parameterId"] == "depth": p["expression"] = f"{depth} mm"
            if p["parameterId"] == "symmetric": p["value"] = True
            if p["parameterId"] == "oppositeDirection": p["value"] = False
        S.update(f)
        fid = S.feature(name)["featureId"]
        F.name_feature_part(S, fid, name, C)
        v, cg, (lo, hi) = S.body_info(fid)
        print(f"    {name}: x {lo[0]:.2f}..{hi[0]:.2f}  y {lo[1]:.2f}..{hi[1]:.2f}  z {lo[2]:.2f}..{hi[2]:.2f}")

    flat("TMAG5273A2 SOT-23-6 (vane angle)", "TMAG5273 SOT-23-6 (vane angle)", rect(-1.45, -5.65, 1.45, -4.2), 1.6)
    # PCB-02 strip becomes the small speed board on the cavity floor, next to the E73 carrier
    flat("PCB-02 sensor strip 3.2x0.6x29.65", "PCB-05 speed board 5.1x5x0.8", rect(1.5, -35.0, 6.6, -34.2), 5.0)
    flat("DRV5032 X2SON (rotor speed)", "DRV5032 X2SON (rotor speed)",
         rect(X_SPEED - 0.7, -34.2, X_SPEED + 0.7, -33.8), 1.1)

    # new parts: rotor shaft and rotor jewel
    have = {f["name"] for f in S.features()}
    zax = next(f for f in S.features() if f["name"] == "_Axis Z")
    zid = S.edges_of(zax["featureId"])[0]
    for name, poly in [("Rotor shaft D4 cone tip down (1.4034 hardened)",
                        [(0, -35.7), (2.0, -35.7), (2.0, -66.0), (0.05, -68.1), (0, -68.1)]),
                       ("Jewel 3x1.5 sapphire (rotor)",
                        [(0, -69.0), (1.5, -69.0), (1.5, -67.5), (0.9, -67.5), (0, -68.1)])]:
        if name in have:
            S.update_sketch("S " + name, polys=[poly])
        else:
            s = S.sketch("S " + name, polys=[poly])
            fid = S.revolve(name, s, zid, "NEW")
            F.name_feature_part(S, fid, name, C)
    S.check()


def rotor():
    S = F.Studio(ST["P-03 Rotor"])
    hub = [(2.75, Z_HUB_TOP), (7.5, Z_HUB_TOP), (7.5, -44), (4.5, -47), (4.5, -59), (6.5, -61), (6.5, Z_HUB_BOT),
           (0, Z_HUB_BOT), (0, -69.0), (1.5, -69.0), (1.5, -67.5), (2.3, -67.5), (2.3, -44), (2.75, -44)]
    S.update_sketch("S1 hub profile", polys=[hub])
    S.set_params(next(f["featureId"] for f in S.features() if f["name"].startswith("R1 hub")),
                 new_name="R1 hanging hub (sleeve seat 5.5 H7 at top, jewel 3 H7 in the floor)")
    S.update_sketch("_Axis speed magnet z7.8", new_name="_Axis speed magnet x5.2 (vertical)",
                    construction=[((X_SPEED, Z_HUB_TOP - 6), (X_SPEED, Z_HUB_TOP + 2))])
    S.update_sketch("S2 speed magnet hole D2", new_name="S2 speed magnet pocket D3.1 (open top, glued)",
                    polys=[rect(X_SPEED, Z_HUB_TOP - 3, X_SPEED + 1.55, Z_HUB_TOP + 1)])
    S.update_sketch("_Axis arm z10.8", new_name=f"_Axis arm z{Z_ARM}", construction=[((4, Z_ARM), (46, Z_ARM))])
    S.update_sketch("S3 arm D2.5", polys=[rect(5, Z_ARM, 25.6, Z_ARM + 1.25)])
    N = 24
    arc = lambda r, a0, a1: [(34 + r * math.cos(math.radians(a0 + (a1 - a0) * i / N)),
                              Z_ARM + r * math.sin(math.radians(a0 + (a1 - a0) * i / N))) for i in range(N + 1)]
    S.update_sketch("S4 cup shell S18 wall 0.8", polys=[arc(9.0, 0, 180) + arc(8.2, 180, 0)])
    S.update_sketch("S5 cup opening cut", polys=[rect(25.0, Z_ARM - 9.5, 43.5, Z_ARM + 9.5)])
    if not any(f["name"].startswith("R6 drain") for f in S.features()):
        ax = S.axis("_Axis drain x1.9 (vertical)", (1.9, Z_HUB_BOT - 2), (1.9, -66))
        s = S.sketch("S6 drain hole D1", polys=[rect(1.9, Z_HUB_BOT - 1, 2.4, -67.4)])
        S.revolve("R6 drain hole beside the jewel", s, ax, "REMOVE")
    st = o.call("GET", S.base + "/features")["featureStates"]
    print("  not OK:", {k: v["featureStatus"] for k, v in st.items() if v["featureStatus"] not in ("OK", "INFO")})
    S.check()


def counterweight_moment(L, x0=X_HOLDER):
    a_out, a_bore, a_brass = math.pi * 5.0 ** 2, math.pi * 4.1 ** 2, math.pi * 4.0 ** 2
    boom = math.pi * 1.5 ** 2 * (x0 - 5.5) * (x0 + 5.5) / 2
    holder = a_out * (L + 1) * (x0 + (L + 1) / 2) - a_bore * (L + 1) * (x0 + 1 + (L + 1) / 2)
    return RHO_PRINT * (boom + holder) + RHO_BRASS * a_brass * L * (x0 + 1 + L / 2)


def vane():
    S = F.Studio(ST["P-02 Vane"])
    fs = S.features()
    keep = {f["featureId"] for f in fs if f["name"] in ("_Axis Z", "S1 hub profile") or f["name"].startswith("R1 hub")}
    delete_after(S, keep)
    hub = [(2.75, 0.8), (6, 0.8), (6, 5.6), (5, 6.6), (5, Z_VANE_TOP), (0, Z_VANE_TOP), (0, 16.9), (1.5, 16.9),
           (1.5, 15.4), (2.3, 15.4), (2.3, 13.6), (2.75, 13.6), (2.75, 4.6), (5.1, 4.6), (5.1, 1.6), (2.75, 1.6)]
    S.update_sketch("S1 hub profile", polys=[hub])
    S.set_params(next(f["featureId"] for f in S.features() if f["name"].startswith("R1 hub")),
                 new_name="R1 hub (sleeves 5.5 H7 from below, magnet pocket 10.2 - print pause, jewel 3 H7)")
    bax = S.axis(f"_Axis booms z{Z_BOOM}", (-75, Z_BOOM), (40, Z_BOOM))
    s = S.sketch("S2 fin root boom D3", polys=[rect(FIN[1][0], Z_BOOM, -5.0, Z_BOOM + 1.5)])
    S.revolve("R2 fin root boom", s, bax, "ADD")
    area = 0.5 * (FIN[0][0] - FIN[1][0]) * (FIN[2][1] - FIN[1][1])
    s = S.sketch(f"S3 triangular fin {area:.0f} mm2", polys=[FIN])
    S.extrude("X1 fin 1.2 (sym.)", s, 1.2, "ADD", symmetric=True)
    v, cx, cy = vane_moment(S)
    m_tail = RHO_PRINT * v * cx
    print(f"  without counterweight: {RHO_PRINT * v:.2f} g, centroid x {cx:.2f} -> moment {m_tail:.1f} g*mm")
    lo, hi = 0.5, 60.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if m_tail + counterweight_moment(mid) > 0: hi = mid
        else: lo = mid
    L = round((lo + hi) / 2, 1)
    x0 = X_HOLDER
    print(f"  brass D8 length for balance: {L} mm")
    s = S.sketch("S4 counterweight boom D3", polys=[rect(5.0, Z_BOOM, x0 + 0.5, Z_BOOM + 1.5)])
    S.revolve("R3 counterweight boom", s, bax, "ADD")
    s = S.sketch(f"S5 holder D10 for brass D8x{L}", polys=[rect(x0, Z_BOOM, x0 + L + 1, Z_BOOM + 5.0)])
    S.revolve("R4 counterweight holder", s, bax, "ADD")
    s = S.sketch("S6 brass bore D8.2 (open end)", polys=[rect(x0 + 1, Z_BOOM, x0 + L + 2, Z_BOOM + 4.1)])
    S.revolve("R5 brass bore", s, bax, "REMOVE")
    S.check()
    C.setdefault("revC3", {})["brass_length"] = L
    o.save(C)
    P = F.Studio(ST["Head purchased"])
    old = next(f["name"] for f in P.features() if f["name"].startswith("Brass counterweight"))
    name = f"Brass counterweight D8x{L} (vane)"
    P.update_sketch("_Axis brass", construction=[((2, Z_BOOM), (60, Z_BOOM))])
    P.update_sketch("S " + old, new_name="S " + name, polys=[rect(x0 + 1, Z_BOOM, x0 + 1 + L, Z_BOOM + 4.0)])
    P.set_params(old, new_name=name)
    F.name_feature_part(P, P.feature(name)["featureId"], name, C)
    v, cx, cy = vane_moment(S)
    bv, bc, _ = P.body_info(P.feature(name)["featureId"])
    mx = RHO_PRINT * v * cx + RHO_BRASS * bv * bc[0]
    m = RHO_PRINT * v + RHO_BRASS * bv
    print(f"  vane printed {RHO_PRINT * v:.2f} g + brass {RHO_BRASS * bv:.2f} g = {m:.2f} g;"
          f" centre of mass x = {mx / m:+.3f} mm")
    # rough inertia about the axis (printed vane + brass), g*mm2
    r = S.eval('function(context is Context, queries) { var b = qAllModifiableSolidBodies();'
               ' var p = evApproximateMassProperties(context, {"entities": b, "density": 1 * kilogram / meter ^ 3});'
               ' return p.inertia[8] / (kilogram * meter ^ 2); }')
    try:
        Izz = r["value"] * 1e9 * RHO_PRINT / 1e-6 * 1e-6   # kg m2 at 1 kg/m3 -> g mm2 at RHO_PRINT
        print(f"  printed vane Izz ~ {Izz:.0f} g*mm2 (+ brass {RHO_BRASS * bv * (bc[0] ** 2 + 4):.0f})")
    except Exception as e:
        print("  inertia n/a", e, r)


def assembly():
    dw = o.dw(C)
    A = f"/api/v9/assemblies/{dw}/e/{C['assemblies']['Head assembly']}"
    q = lambda s: u.quote(s, safe="")
    asm = o.call("GET", A)["rootAssembly"]
    for i in asm["instances"]:
        if i["type"] == "Part" and not i.get("partId"):
            o.CLIENT.request("DELETE", f"{A}/instance/nodeid/{q(i['id'])}"); print("  - broken instance", i["name"])
    for f in reversed(o.call("GET", A + "/features")["features"]):
        o.CLIENT.request("DELETE", f"{A}/features/featureid/{q(f['featureId'])}")
    # insert purchased parts that are not instanced yet
    have = {i.get("partId") for i in o.call("GET", A)["rootAssembly"]["instances"] if i.get("elementId") == ST["Head purchased"]}
    for p in o.call("GET", f"/api/v9/parts/{dw}/e/{ST['Head purchased']}"):
        if p["partId"] not in have:
            o.call("POST", A + "/instances", {"documentId": C["document"], "elementId": ST["Head purchased"],
                                              "partId": p["partId"], "isWholePartStudio": False})
            print("  + instance", p["name"])
    for oc in o.call("GET", A)["rootAssembly"]["occurrences"]:
        tr = oc["transform"]
        if any(abs(tr[i]) > 1e-9 for i in (3, 7, 11)):
            o.call("POST", A + "/occurrencetransforms", {"occurrences": [{"path": oc["path"]}], "isRelative": True,
                   "transform": [1, 0, 0, -tr[3], 0, 1, 0, -tr[7], 0, 0, 1, -tr[11], 0, 0, 0, 1]})
    inst = {i["name"].rsplit(" <", 1)[0]: i["id"] for i in o.call("GET", A)["rootAssembly"]["instances"]}
    pick = lambda key: [i for n, i in inst.items() if key in n]
    groups = {"Body group (static)": ["P-01 Body", "Spindle tube", "Pivot pin", "Thrust washer", "PCB-01", "TMAG5273",
                                      "PCB-05", "DRV5032", "PCB-04", "E73", "Rotor shaft"],
              "Rotor group": ["P-03 Rotor", "(rotor)"],
              "Vane group": ["P-02 Vane", "(vane)"]}
    for g, keys in groups.items():
        ids = sorted({i for k in keys for i in pick(k)})
        f = {"btType": "BTMMateGroup-65", "featureType": "mateGroup", "name": g, "suppressed": False,
             "parameters": [{"btType": "BTMParameterQueryWithOccurrenceList-67", "parameterId": "occurrencesQuery",
                             "queries": [{"btType": "BTMIndividualOccurrenceQuery-626", "path": [i]} for i in ids]}]}
        names = sorted(n for n, i in inst.items() if i in ids)
        print(f"  {g}: {o.call('POST', A + '/features', {'feature': f})['featureState']['featureStatus']}  {names}")

    def face_up(studio, z):
        S = F.Studio(ST[studio])
        r = S.eval('function(context is Context, queries) { var out = [];'
                   ' for (var f in evaluateQuery(context, qGeometry(qOwnedByBody(qAllModifiableSolidBodies(), EntityType.FACE), GeometryType.PLANE))) {'
                   '  var p = evPlane(context, {"face": f}); var b = evBox3d(context, {"topology": f});'
                   '  if (p.normal[2] > 0.99 && abs(p.origin[2] - %f * millimeter) < 1e-6 * meter'
                   '      && abs(b.minCorner[0] + b.maxCorner[0]) < 1e-6 * meter && abs(b.minCorner[1] + b.maxCorner[1]) < 1e-6 * meter)'
                   '   out = append(out, transientQueriesToStrings(f)); } return out; }' % z)
        ids = [v["value"] for v in r["value"]]
        assert len(ids) == 1, (studio, z, ids)
        return ids[0]

    def mc(name, path, face, dz):
        p = [{"btType": "BTMParameterEnum-145", "parameterId": "originType", "enumName": "Origin type", "value": "ON_ENTITY"},
             {"btType": "BTMParameterQueryWithOccurrenceList-67", "parameterId": "originQuery",
              "queries": [{"btType": "BTMInferenceQueryWithOccurrence-1083", "inferenceType": "CENTROID", "path": [path],
                           "deterministicIds": [face]}]}]
        if dz:
            p += [{"btType": "BTMParameterBoolean-144", "parameterId": "transform", "value": True},
                  {"btType": "BTMParameterQuantity-147", "parameterId": "translationZ", "expression": f"{dz} mm"}]
        r = o.call("POST", A + "/features", {"feature": {"btType": "BTMMateConnector-66", "featureType": "mateConnector",
                                                         "name": name, "suppressed": False, "parameters": p}})
        print(" ", name, r["featureState"]["featureStatus"]); return r["feature"]["featureId"]

    def mate(name, m1, m2):
        f = {"btType": "BTMMate-64", "featureType": "mate", "name": name, "suppressed": False, "parameters": [
            {"btType": "BTMParameterEnum-145", "parameterId": "mateType", "enumName": "Mate type", "value": "REVOLUTE"},
            {"btType": "BTMParameterQueryWithOccurrenceList-67", "parameterId": "mateConnectorsQuery", "queries": [
                {"btType": "BTMFeatureQueryWithOccurrence-157", "featureId": m1, "path": [], "queryData": ""},
                {"btType": "BTMFeatureQueryWithOccurrence-157", "featureId": m2, "path": [], "queryData": ""}]}]}
        print(" ", name, o.call("POST", A + "/features", {"feature": f})["featureState"]["featureStatus"])

    body_top = face_up("P-01 Body", 0.0)
    B = inst["P-01 Body"]
    mate("Rotor on shaft (revolute)", mc("MC rotor jewel seat", inst["P-03 Rotor"], face_up("P-03 Rotor", Z_ROTOR_REF), 0),
         mc(f"MC body axis z{Z_ROTOR_REF}", B, body_top, Z_ROTOR_REF))
    mate("Vane on spindle (revolute)", mc("MC vane top", inst["P-02 Vane"], face_up("P-02 Vane", Z_VANE_TOP), 0),
         mc(f"MC body axis z{Z_VANE_TOP}", B, body_top, Z_VANE_TOP))
    moved = [oc["path"] for oc in o.call("GET", A)["rootAssembly"]["occurrences"]
             if any(abs(oc["transform"][i] - (1 if i in (0, 5, 10, 15) else 0)) > 1e-6 for i in range(16))]
    print("  moved occurrences:", moved, " instances:", len(inst))


if __name__ == "__main__":
    for stage in sys.argv[1:]:
        print(f"== {stage}")
        globals()[stage]()
