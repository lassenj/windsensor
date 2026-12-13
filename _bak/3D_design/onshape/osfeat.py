"""Native Onshape features through the REST API (sketch polygons in mm, revolve about a sketch line,
rename elements, evaluate FeatureScript). Used by the build scripts in this folder.

Default-plane ids: Front "JCC" (sketch x = world X, sketch y = world Z), Top "JDC" (x = X, y = Y),
Right "JEC" (x = Y, y = Z).
"""
import math
import onshape_sync as o

PLANE = {"Front": "JCC", "Top": "JDC", "Right": "JEC"}
MM = 0.001


class Studio:
    def __init__(self, element_id, cfg=None):
        self.c = cfg or o.cfg()
        self.e = element_id
        self.base = f"/api/v9/partstudios/{o.dw(self.c)}/e/{element_id}"

    # ---------- low level ----------
    def add(self, feature):
        r = o.call("POST", self.base + "/features", {"btType": "BTFeatureDefinitionCall-1406", "feature": feature})
        st = r.get("featureState", {}).get("featureStatus")
        fid = r["feature"]["featureId"]
        print(f"  {feature['name']:<38} {fid}  {st}")
        if st not in ("OK", "INFO"):
            raise RuntimeError(f"feature {feature['name']} -> {st}")
        return fid

    def eval(self, script):
        return o.call("POST", self.base + "/featurescript", {"script": script, "queries": {}})["result"]

    def features(self):
        return o.call("GET", self.base + "/features")["features"]

    def delete(self, fid):
        o.call("DELETE", f"{self.base}/features/featureid/{fid}")

    # ---------- sketch ----------
    @staticmethod
    def _line(eid, p, q, construction=False):
        (x0, y0), (x1, y1) = [(a * MM, b * MM) for a, b in (p, q)]
        L = math.hypot(x1 - x0, y1 - y0)
        return {"btType": "BTMSketchCurveSegment-155", "entityId": eid, "startPointId": eid + ".start",
                "endPointId": eid + ".end", "startParam": 0.0, "endParam": L,
                "geometry": {"btType": "BTCurveGeometryLine-117", "pntX": x0, "pntY": y0,
                             "dirX": (x1 - x0) / L, "dirY": (y1 - y0) / L},
                "isConstruction": construction}

    @staticmethod
    def _circle(eid, c, r):
        return {"btType": "BTMSketchCurve-4", "entityId": eid, "centerId": eid + ".center",
                "geometry": {"btType": "BTCurveGeometryCircle-115", "radius": r * MM, "xCenter": c[0] * MM,
                             "yCenter": c[1] * MM, "xDir": 1.0, "yDir": 0.0, "clockwise": False},
                "isConstruction": False}

    def _entities(self, polys=(), circles=(), lines=(), construction=()):
        ents, k = [], 0
        for poly in polys:
            for i in range(len(poly)):
                ents.append(self._line(f"p{k}l{i}", poly[i], poly[(i + 1) % len(poly)]))
            k += 1
        for i, (c, r) in enumerate(circles):
            ents.append(self._circle(f"c{i}", c, r))
        for i, (p, q) in enumerate(lines):
            ents.append(self._line(f"l{i}", p, q))
        for i, (p, q) in enumerate(construction):
            ents.append(self._line(f"x{i}", p, q, True))
        return ents

    def sketch(self, name, plane="Front", polys=(), circles=(), lines=(), construction=()):
        """polys: closed point lists (mm); circles: (centre, r); lines/construction: (p, q)."""
        ents = self._entities(polys, circles, lines, construction)
        f = {"btType": "BTMSketch-151", "featureType": "newSketch", "name": name, "suppressed": False,
             "parameters": [{"btType": "BTMParameterQueryList-148", "parameterId": "sketchPlane",
                             "queries": [{"btType": "BTMIndividualQuery-138", "deterministicIds": [PLANE[plane]]}]}],
             "entities": ents, "constraints": []}
        return self.add(f)

    def edges_of(self, feature_id):
        r = self.eval("function(context is Context, queries) { return transientQueriesToStrings(evaluateQuery(context, "
                      f'qCreatedBy(makeId("{feature_id}"), EntityType.EDGE))); }}')
        return [v["value"] for v in r["value"]]

    def axis(self, name, p, q, plane="Front"):
        """construction line in its own sketch -> deterministic edge id usable as a revolve axis"""
        sid = self.sketch(name, plane, construction=[(p, q)])
        return self.edges_of(sid)[0]

    # ---------- features ----------
    def revolve(self, name, sketch_id, axis_edge, op="ADD"):
        f = {"btType": "BTMFeature-134", "featureType": "revolve", "name": name, "suppressed": False, "namespace": "",
             "parameters": [
                 {"btType": "BTMParameterEnum-145", "enumName": "ExtendedToolBodyType", "value": "SOLID", "parameterId": "bodyType"},
                 {"btType": "BTMParameterEnum-145", "enumName": "NewBodyOperationType", "value": op, "parameterId": "operationType"},
                 {"btType": "BTMParameterQueryList-148", "parameterId": "entities",
                  "queries": [{"btType": "BTMIndividualSketchRegionQuery-140", "featureId": sketch_id, "filterInnerLoops": True}]},
                 {"btType": "BTMParameterQueryList-148", "parameterId": "axis",
                  "queries": [{"btType": "BTMIndividualQuery-138", "deterministicIds": [axis_edge]}]},
                 {"btType": "BTMParameterBoolean-144", "value": True, "parameterId": "fullRevolve"}]}
        return self.add(f)

    def extrude(self, name, sketch_id, depth_mm, op="REMOVE", symmetric=False, opposite=False, start_offset=None):
        f = {"btType": "BTMFeature-134", "featureType": "extrude", "name": name, "suppressed": False, "namespace": "",
             "parameters": [
                 {"btType": "BTMParameterEnum-145", "enumName": "ExtendedToolBodyType", "value": "SOLID", "parameterId": "bodyType"},
                 {"btType": "BTMParameterEnum-145", "enumName": "NewBodyOperationType", "value": op, "parameterId": "operationType"},
                 {"btType": "BTMParameterQueryList-148", "parameterId": "entities",
                  "queries": [{"btType": "BTMIndividualSketchRegionQuery-140", "featureId": sketch_id, "filterInnerLoops": True}]},
                 {"btType": "BTMParameterEnum-145", "enumName": "BoundingType", "value": "BLIND", "parameterId": "endBound"},
                 {"btType": "BTMParameterQuantity-147", "expression": f"{depth_mm} mm", "parameterId": "depth"},
                 {"btType": "BTMParameterBoolean-144", "value": symmetric, "parameterId": "symmetric"},
                 {"btType": "BTMParameterBoolean-144", "value": opposite, "parameterId": "oppositeDirection"}]}
        if start_offset:   # offset the start plane along the extrude direction
            f["parameters"] += [
                {"btType": "BTMParameterBoolean-144", "value": True, "parameterId": "startOffset"},
                {"btType": "BTMParameterEnum-145", "enumName": "StartOffsetType", "value": "BLIND", "parameterId": "startOffsetBound"},
                {"btType": "BTMParameterQuantity-147", "expression": f"{start_offset} mm", "parameterId": "startOffsetDistance"},
                {"btType": "BTMParameterBoolean-144", "value": opposite, "parameterId": "startOffsetOppositeDirection"}]
        return self.add(f)

    # ---------- in-place edits (keep feature and part identity) ----------
    def feature(self, name_or_id):
        for f in self.features():
            if name_or_id in (f["featureId"], f["name"]):
                return f
        raise KeyError(name_or_id)

    def update(self, f):
        r = o.call("POST", f"{self.base}/features/featureid/{f['featureId']}",
                   {"btType": "BTFeatureDefinitionCall-1406", "feature": f})
        st = r.get("featureState", {}).get("featureStatus")
        print(f"  ~ {f['name']:<36} {st}")
        if st not in ("OK", "INFO"):
            raise RuntimeError(f"update {f['name']} -> {st}")
        return r

    def update_sketch(self, name_or_id, new_name=None, **geom):
        f = self.feature(name_or_id)
        f["entities"] = self._entities(**geom)
        f["constraints"] = []
        if new_name:
            f["name"] = new_name
        return self.update(f)

    def set_params(self, name_or_id, new_name=None, **values):
        """values: parameterId -> 'expr mm' string, bool or enum string; adds missing booleans/quantities"""
        f = self.feature(name_or_id)
        have = {p["parameterId"]: p for p in f["parameters"]}
        for k, v in values.items():
            if k in have:
                p = have[k]
                if isinstance(v, bool): p["value"] = v
                elif p["btType"].startswith("BTMParameterQuantity"): p["expression"] = v
                else: p["value"] = v
            elif isinstance(v, bool):
                f["parameters"].append({"btType": "BTMParameterBoolean-144", "parameterId": k, "value": v})
            else:
                f["parameters"].append({"btType": "BTMParameterQuantity-147", "parameterId": k, "expression": v})
        if new_name:
            f["name"] = new_name
        return self.update(f)

    def body_info(self, feature_id):
        """volume (mm3), centroid (mm) and bbox (mm) of the body created by feature_id"""
        r = self.eval('function(context is Context, queries) { var b = qCreatedBy(makeId("%s"), EntityType.BODY);'
                      ' var c = evApproximateCentroid(context, {"entities": b}); var x = evBox3d(context, {"topology": b});'
                      ' return [evVolume(context, {"entities": b}) / (millimeter ^ 3), c[0] / millimeter, c[1] / millimeter, c[2] / millimeter,'
                      ' x.minCorner[0] / millimeter, x.minCorner[1] / millimeter, x.minCorner[2] / millimeter,'
                      ' x.maxCorner[0] / millimeter, x.maxCorner[1] / millimeter, x.maxCorner[2] / millimeter]; }' % feature_id)
        v = [x["value"] for x in r["value"]]
        return v[0], v[1:4], (v[4:7], v[7:10])

    def check(self):
        r = self.eval("function(context is Context, queries) { var b = qAllModifiableSolidBodies(); "
                      "return [size(evaluateQuery(context, b)), evVolume(context, { 'entities' : b }) / (millimeter ^ 3)]; }"
                      .replace("'", '"'))
        n, v = [x["value"] for x in r["value"]]
        print(f"  -> parts {n:.0f}, volume {v:.1f} mm3")
        return n, v


def name_feature_part(studio, feature_id, name, cfg=None):
    """name the body created by feature_id (part metadata Name)"""
    c = cfg or o.cfg()
    r = studio.eval("function(context is Context, queries) { return transientQueriesToStrings(evaluateQuery(context, "
                    f'qCreatedBy(makeId("{feature_id}"), EntityType.BODY))); }}')
    pid = r["value"][0]["value"]
    o.call("POST", f"/api/v9/metadata/{o.dw(c)}/e/{studio.e}/p/{pid}",
           {"properties": [{"propertyId": "57f3fb8efa3416c06701d60d", "value": name}]})
    return pid


def rename_element(element_id, name, cfg=None):
    c = cfg or o.cfg()
    o.call("POST", f"/api/v9/metadata/{o.dw(c)}/e/{element_id}",
           {"properties": [{"propertyId": "57f3fb8efa3416c06701d60d", "value": name}]})   # Name property


def rod_pt(s, off, joint_z=-28.0, ang=30.0):
    """point (X, Z) on the rod axis at distance s from the joint, shifted off along the normal"""
    c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return (-c * s - sn * off, joint_z - sn * s + c * off)
