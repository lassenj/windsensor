"""Rev C1 -> rev C2 migration of the Onshape head (vane on top, cup rotor below).

Edits features in place wherever a part already exists, so part ids and assembly
instances survive. Run stage by stage:  python build_revC2.py body|purchased|rotor|vane|assembly

Rev C2 layout (z = 0 at the top of the body, spindle axis = Z):
  spindle tube 5x4 (1.4301)          z -3.5 .. 29.0, sensor strip PCB-02 inside
  thrust washer 5.2/10x0.8           z  0   .. 0.8
  P-03 rotor hub D13                 z  0.8 .. 16.8, sleeves 5x7x4 at 0.8 and 12.8, arms/cups at z 10.8
  P-02 vane hub D15/D11              z 17.8 .. 33.5, ring magnet 12x6x3 at 18.8, sleeve at 23, jewel at 30.5
  pivot pin D4 with cone tip         z 25.0 .. 31.1
  TMAG5273 on the strip at z 20.3 (ring-magnet bore field, X-Z angle); DRV5032 at z 7.8 (speed magnet)
"""
import json
import math
import sys

import onshape_sync as o
import osfeat as F

C = o.cfg()
ST = C["studios"]
RHO_PRINT = 1.27e-3   # g/mm3, PETG solid (ASA 1.07)
RHO_BRASS = 8.47e-3   # g/mm3, CuZn39Pb3

# ---------------------------------------------------------------- geometry (mm)
Z_ROTOR0, Z_ROTOR1 = 0.8, 16.8
Z_ARM = 10.8
Z_SPEED = 7.8
Z_VANE0, Z_VANE1 = 17.8, 33.5
Z_MAG0, Z_MAG1 = 18.8, 21.8
Z_BOOM = 28.5
FIN = (-88.0, -38.0, 27.0, 51.0)          # x0, x1, z0, z1  (50 x 24, 1.2 thick)
X_HOLDER = 12.0                            # start of the counterweight holder


def rect(x0, z0, x1, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def delete_after(S, keep_ids):
    """delete every feature not in keep_ids (reverse order)"""
    for f in reversed(S.features()):
        if f["featureId"] not in keep_ids:
            S.delete(f["featureId"])
            print("  - deleted", f["name"])


# ---------------------------------------------------------------- stages
def body():
    S = F.Studio(ST["P-01 Body"])
    prof = [(2.5, 0), (6, 0), (6, -9), (8.5, -11.5), (8.5, -36.5), (0, -36.5), (0, -35), (7.3, -35), (7.3, -13),
            (4.8, -13), (4.8, -5.65), (4.2, -5.65), (4.2, -4), (1.8, -4), (1.8, -3.5), (2.5, -3.5)]
    S.update_sketch("S1 body half-profile (r,z) mm", polys=[prof])
    S.set_params("R0 body revolve (cavities, stop ring, tube seat, 45deg step)",
                 new_name="R0 body revolve (tube seat D5, strip hole D3.6, stop ring, 45deg step)")
    for f in reversed(S.features()):   # wire slot and channel: the sensor strip now runs inside the tube
        if f["name"].startswith(("S12 wire slot", "X1 wire slot", "_Axis wire channel", "S13 wire channel", "R5 wire channel")):
            S.delete(f["featureId"]); print("  - deleted", f["name"])
    S.check()


def purchased():
    S = F.Studio(ST["Head purchased"])

    def rev(sk, rv, name, poly):
        S.update_sketch(sk, new_name="S " + name, polys=[poly])
        S.set_params(rv, new_name=name)
        F.name_feature_part(S, S.feature(name)["featureId"], name, C)

    rev("S Spindle tube 4x2.5x32.5 (1.4401)", "Spindle tube 4x2.5x32.5 (1.4401)", "Spindle tube 5x4x32.5 (1.4301)",
        rect(2.0, -3.5, 2.5, 29.0))
    rev("S Pivot pin", "Pivot pin 2.5x5 cone tip", "Pivot pin D4x6.1 cone tip",
        [(0, 25.0), (2.0, 25.0), (2.0, 29.0), (0.05, 31.1), (0, 31.1)])
    rev("S Jewel", "Jewel 3x1.5 sapphire", "Jewel 3x1.5 sapphire (vane)",
        [(0, 32.0), (0, 31.1), (0.9, 30.5), (1.5, 30.5), (1.5, 32.0)])
    for i, (z, who) in enumerate([(Z_ROTOR0, "rotor"), (Z_ROTOR1 - 4, "rotor"), (23.0, "vane")]):
        rev(f"S Sleeve iglidur 4x5.5x4 #{i+1}", f"Sleeve iglidur 4x5.5x4 #{i+1}",
            f"Sleeve iglidur 5x7x4 #{i+1} ({who})", rect(2.5, z, 3.5, z + 4))
    for f in reversed(S.features()):
        if f["name"] in ("S Sleeve iglidur 4x5.5x4 #4", "Sleeve iglidur 4x5.5x4 #4"):
            S.delete(f["featureId"]); print("  - deleted", f["name"])
    rev("S Thrust washer iglidur 4.2/8x0.8", "Thrust washer iglidur 4.2/8x0.8", "Thrust washer iglidur 5.2/10x0.8",
        rect(2.6, 0, 5.0, 0.8))
    rev("S Ring magnet 10x5x3 diametric", "Ring magnet 10x5x3 diametric", "Ring magnet 12x6x3 diametric (vane)",
        rect(3.0, Z_MAG0, 6.0, Z_MAG1))
    S.update_sketch("_Axis speed magnet", construction=[((2, Z_SPEED), (8, Z_SPEED))])
    rev("S Speed magnet", "Speed magnet D2x2 N52", "Speed magnet D2x2 N52 (rotor)",
        rect(3.6, Z_SPEED, 5.6, Z_SPEED + 1.0))

    # flat parts on the Front plane (sketch x = X, y = Z); the strip is centred on y = 0, the chips sit on +Y
    def flat(sk, ex, name, poly, depth, sym, opp, offset):
        S.update_sketch(sk, new_name="S " + name, polys=[poly])
        f = S.feature(ex)
        f["name"] = name
        f["parameters"] = [p for p in f["parameters"] if not p["parameterId"].startswith("startOffset")]
        for p in f["parameters"]:
            if p["parameterId"] == "depth": p["expression"] = f"{depth} mm"
            if p["parameterId"] == "symmetric": p["value"] = sym
            if p["parameterId"] == "oppositeDirection": p["value"] = opp
        if offset:
            f["parameters"] += [
                {"btType": "BTMParameterBoolean-144", "value": True, "parameterId": "startOffset"},
                {"btType": "BTMParameterEnum-145", "enumName": "StartOffsetType", "value": "BLIND", "parameterId": "startOffsetBound"},
                {"btType": "BTMParameterQuantity-147", "expression": f"{offset} mm", "parameterId": "startOffsetDistance"},
                {"btType": "BTMParameterBoolean-144", "value": opp, "parameterId": "startOffsetOppositeDirection"}]
        S.update(f)
        fid = S.feature(name)["featureId"]
        F.name_feature_part(S, fid, name, C)
        v, cg, (lo, hi) = S.body_info(fid)
        print(f"    {name}: y {lo[1]:.2f}..{hi[1]:.2f}  x {lo[0]:.2f}..{hi[0]:.2f}  z {lo[2]:.2f}..{hi[2]:.2f}")

    flat("S PCB-02 Hall strip 2x3.2x0.4", "PCB-02 Hall strip 2x3.2x0.4", "PCB-02 sensor strip 3.2x0.6x29.65",
         rect(-1.6, -5.65, 1.6, 24.0), 0.6, True, False, None)
    flat("S TMAG5273 SOT-23-6", "TMAG5273 SOT-23-6", "TMAG5273A2 SOT-23-6 (vane angle)",
         rect(-0.8, 20.3 - 1.45, 0.8, 20.3 + 1.45), 1.1, False, True, 0.3)
    flat("S DRV5032 X2SON", "DRV5032 X2SON", "DRV5032 X2SON (rotor speed)",
         rect(-0.55, Z_SPEED - 0.7, 0.55, Z_SPEED + 0.7), 0.4, False, True, 0.3)
    S.check()


def rotor():
    """everything edited in place: hub profile, magnet hole, arm, cup and the circular pattern stay the same features"""
    S = F.Studio(ST["P-03 Rotor"])
    hub = [(3.5, Z_ROTOR0), (6.5, Z_ROTOR0), (6.5, Z_ROTOR1), (3.5, Z_ROTOR1), (3.5, Z_ROTOR1 - 4), (2.8, Z_ROTOR1 - 4),
           (2.8, Z_ROTOR0 + 4), (3.5, Z_ROTOR0 + 4)]
    S.update_sketch("S1 hub profile", polys=[hub])
    S.set_params(next(f["featureId"] for f in S.features() if f["name"].startswith("R1 hub")),
                 new_name="R1 hub D13 (sleeve seats 7 H7 from both ends, bore 5.6)")
    S.update_sketch("_Axis speed magnet z22.5", new_name="_Axis speed magnet z7.8",
                    construction=[((2, Z_SPEED), (8, Z_SPEED))])
    S.update_sketch("S2 speed magnet hole D2", polys=[rect(3.6, Z_SPEED, 6.5, Z_SPEED + 1.0)])
    S.update_sketch("_Axis arm z26", new_name="_Axis arm z10.8", construction=[((4, Z_ARM), (46, Z_ARM))])
    S.update_sketch("S3 arm D2.5", polys=[rect(5, Z_ARM, 25.6, Z_ARM + 1.25)])
    N = 24
    arc = lambda r, a0, a1: [(34 + r * math.cos(math.radians(a0 + (a1 - a0) * i / N)),
                              Z_ARM + r * math.sin(math.radians(a0 + (a1 - a0) * i / N))) for i in range(N + 1)]
    S.update_sketch("S4 cup shell S18 wall 0.8", polys=[arc(9.0, 0, 180) + arc(8.2, 180, 0)])
    S.update_sketch("S5 cup opening cut", polys=[rect(25.0, Z_ARM - 9.5, 43.5, Z_ARM + 9.5)])
    st = o.call("GET", S.base + "/features")["featureStates"]
    print("  not OK:", {k: v["featureStatus"] for k, v in st.items() if v["featureStatus"] not in ("OK", "INFO")})
    S.check()
    v, c, (lo, hi) = S.body_info(next(f["featureId"] for f in S.features() if f["name"].startswith("R1 hub")))
    print(f"  rotor bbox z {lo[2]:.2f}..{hi[2]:.2f}, r max {max(abs(x) for x in lo[:2] + hi[:2]):.1f}")


def vane_moment(S):
    r = S.eval('function(context is Context, queries) { var b = qAllModifiableSolidBodies();'
               ' var c = evApproximateCentroid(context, {"entities": b});'
               ' return [evVolume(context, {"entities": b}) / (millimeter ^ 3), c[0] / millimeter, c[1] / millimeter]; }')
    v, cx, cy = [x["value"] for x in r["value"]]
    return v, cx, cy


def counterweight_moment(L, x0=X_HOLDER):
    """first moment (g*mm about Z, along X) of CW boom + holder (printed) + brass for brass length L"""
    a_out, a_bore, a_brass = math.pi * 5.0 ** 2, math.pi * 4.1 ** 2, math.pi * 4.0 ** 2
    boom = math.pi * 1.5 ** 2 * (x0 - 5.5) * (x0 + 5.5) / 2
    holder = a_out * (L + 1) * (x0 + (L + 1) / 2) - a_bore * (L + 1) * (x0 + 1 + (L + 1) / 2)
    brass = a_brass * L * (x0 + 1 + L / 2)
    return RHO_PRINT * (boom + holder) + RHO_BRASS * brass


def vane():
    S = F.Studio(ST["P-02 Vane"])
    fs = S.features()
    keep = {f["featureId"] for f in fs if f["name"] in ("_Axis Z", "S1 hub profile") or f["name"].startswith("R1 hub")}
    delete_after(S, keep)
    hub = [(3.5, Z_VANE0), (7.5, Z_VANE0), (7.5, 22.8), (5.5, 24.8), (5.5, Z_VANE1), (0, Z_VANE1), (0, 32.0),
           (1.5, 32.0), (1.5, 30.5), (2.8, 30.5), (2.8, 27.0), (3.5, 27.0), (3.5, Z_MAG1), (6.1, Z_MAG1),
           (6.1, Z_MAG0), (3.5, Z_MAG0)]
    S.update_sketch("S1 hub profile", polys=[hub])
    S.set_params(next(f["featureId"] for f in S.features() if f["name"].startswith("R1 hub")),
                 new_name="R1 hub (sleeve 7 H7 from below, magnet pocket 12.2 - print pause, jewel 3 H7)")
    bax = S.axis("_Axis booms z28.5", (-95, Z_BOOM), (60, Z_BOOM))
    s = S.sketch("S2 tail boom D3", polys=[rect(FIN[0], Z_BOOM, -5.0, Z_BOOM + 1.5)])
    S.revolve("R2 tail boom", s, bax, "ADD")
    s = S.sketch("S3 fin 50x24", polys=[rect(FIN[0], FIN[2], FIN[1], FIN[3])])
    S.extrude("X1 fin 1.2 (sym.)", s, 1.2, "ADD", symmetric=True)
    v, cx, cy = vane_moment(S)
    m_tail = RHO_PRINT * v * cx
    print(f"  without counterweight: {v:.0f} mm3, {RHO_PRINT * v:.2f} g, centroid x {cx:.2f} -> moment {m_tail:.1f} g*mm")
    lo, hi = 1.0, 60.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if m_tail + counterweight_moment(mid) > 0: hi = mid
        else: lo = mid
    L = round((lo + hi) / 2, 1)
    print(f"  brass D8 length for balance: {L} mm ({RHO_BRASS * math.pi * 16 * L:.2f} g)")
    x0 = X_HOLDER
    s = S.sketch("S4 counterweight boom D3", polys=[rect(5.0, Z_BOOM, x0 + 0.5, Z_BOOM + 1.5)])
    S.revolve("R3 counterweight boom", s, bax, "ADD")
    s = S.sketch(f"S5 holder D10 for brass D8x{L}", polys=[rect(x0, Z_BOOM, x0 + L + 1, Z_BOOM + 5.0)])
    S.revolve("R4 counterweight holder", s, bax, "ADD")
    s = S.sketch("S6 brass bore D8.2 (open end)", polys=[rect(x0 + 1, Z_BOOM, x0 + L + 2, Z_BOOM + 4.1)])
    S.revolve("R5 brass bore", s, bax, "REMOVE")
    S.check()
    C.setdefault("revC2", {})["brass_length"] = L
    o.save(C)
    # brass part in the purchased studio (in place)
    P = F.Studio(ST["Head purchased"])
    P.update_sketch("_Axis brass", construction=[((5, Z_BOOM), (60, Z_BOOM))])
    name = f"Brass counterweight D8x{L} (vane)"
    P.update_sketch("S Brass", new_name="S " + name, polys=[rect(x0 + 1, Z_BOOM, x0 + 1 + L, Z_BOOM + 4.0)])
    P.set_params("Brass counterweight D8x12", new_name=name)
    F.name_feature_part(P, P.feature(name)["featureId"], name, C)
    # balance check from the model
    v, cx, cy = vane_moment(S)
    bv, bc, _ = P.body_info(P.feature(name)["featureId"])
    mx = RHO_PRINT * v * cx + RHO_BRASS * bv * bc[0]
    m = RHO_PRINT * v + RHO_BRASS * bv
    print(f"  vane printed {RHO_PRINT * v:.2f} g + brass {RHO_BRASS * bv:.2f} g = {m:.2f} g;"
          f" centre of mass x = {mx / m:+.3f} mm, y = {RHO_PRINT * v * cy / m:+.3f} mm (magnet, sleeve, jewel on axis)")


def assembly():
    import urllib.parse as u
    dw = o.dw(C)
    A = f"/api/v9/assemblies/{dw}/e/{C['assemblies']['Head assembly']}"
    q = lambda s: u.quote(s, safe="")
    # broken instances (parts that no longer exist) and the old mates/groups go
    asm = o.call("GET", A)["rootAssembly"]
    for i in asm["instances"]:
        if i["type"] == "Part" and not i.get("partId"):
            o.CLIENT.request("DELETE", f"{A}/instance/nodeid/{q(i['id'])}"); print("  - instance", i["name"])
    for f in reversed(o.call("GET", A + "/features")["features"]):
        o.CLIENT.request("DELETE", f"{A}/features/featureid/{q(f['featureId'])}"); print("  - feature", f["name"])
    # every part is modelled in head coordinates: put all occurrences back to identity before grouping
    for oc in o.call("GET", A)["rootAssembly"]["occurrences"]:
        tr = oc["transform"]
        assert all(abs(tr[i] - (1 if i in (0, 5, 10) else 0)) < 1e-9 for i in (0, 1, 2, 4, 5, 6, 8, 9, 10)), "rotated"
        if any(abs(tr[i]) > 1e-9 for i in (3, 7, 11)):
            o.call("POST", A + "/occurrencetransforms", {"occurrences": [{"path": oc["path"]}], "isRelative": True,
                   "transform": [1, 0, 0, -tr[3], 0, 1, 0, -tr[7], 0, 0, 1, -tr[11], 0, 0, 0, 1]})
            print("  reset", oc["path"], [round(tr[i] * 1000, 2) for i in (3, 7, 11)], "mm")
    inst = {i["name"].rsplit(" <", 1)[0]: i["id"] for i in o.call("GET", A)["rootAssembly"]["instances"]}
    print("  instances:", sorted(inst))
    pick = lambda key: [i for n, i in inst.items() if key in n]
    groups = {
        "Body group (static)": ["P-01 Body", "Spindle tube", "Pivot pin", "Thrust washer", "PCB-01", "TMAG5273",
                                "PCB-02", "DRV5032", "PCB-04", "E73"],
        "Rotor group": ["P-03 Rotor", "(rotor)"],
        "Vane group": ["P-02 Vane", "(vane)"]}
    for g, keys in groups.items():
        ids = sorted({i for k in keys for i in pick(k)})
        f = {"btType": "BTMMateGroup-65", "featureType": "mateGroup", "name": g, "suppressed": False,
             "parameters": [{"btType": "BTMParameterQueryWithOccurrenceList-67", "parameterId": "occurrencesQuery",
                             "queries": [{"btType": "BTMIndividualOccurrenceQuery-626", "path": [i]} for i in ids]}]}
        print(f"  {g} ({len(ids)})", o.call("POST", A + "/features", {"feature": f})["featureState"]["featureStatus"])

    def top_face(studio, z):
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

    body_top = top_face("P-01 Body", 0.0)
    B = inst["P-01 Body"]
    mate("Rotor on spindle (revolute)", mc("MC rotor top", inst["P-03 Rotor"], top_face("P-03 Rotor", Z_ROTOR1), 0),
         mc(f"MC body axis z{Z_ROTOR1}", B, body_top, Z_ROTOR1))
    mate("Vane on spindle (revolute)", mc("MC vane top", inst["P-02 Vane"], top_face("P-02 Vane", Z_VANE1), 0),
         mc(f"MC body axis z{Z_VANE1}", B, body_top, Z_VANE1))
    moved = [oc["path"] for oc in o.call("GET", A)["rootAssembly"]["occurrences"]
             if any(abs(oc["transform"][i] - (1 if i in (0, 5, 10, 15) else 0)) > 1e-6 for i in range(16))]
    print("  moved occurrences:", moved)


if __name__ == "__main__":
    for stage in sys.argv[1:]:
        print(f"== {stage}")
        globals()[stage]()
