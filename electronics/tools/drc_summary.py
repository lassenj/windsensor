"""print a short summary of a kicad-cli DRC JSON report: drc_summary.py drc.json"""
import collections
import json
import sys

d = json.load(open(sys.argv[1], encoding="utf-8"))
c = collections.defaultdict(list)
for v in d["violations"]:
    c[v["type"]].append(v)
for t, vs in c.items():
    print("==", t, len(vs))
    for v in vs[:4]:
        print("   ", v["description"][:90], "|", [(i["description"][:45], i["pos"]) for i in v["items"]][:2])
for v in d["unconnected_items"][:15]:
    print("  unconnected", [(i["description"][:45], i["pos"]) for i in v["items"]])
print("parity", len(d["schematic_parity"]), [p["description"] for p in d["schematic_parity"][:5]])
