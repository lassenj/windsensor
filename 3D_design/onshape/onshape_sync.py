"""Push the Tern FeatureScript to the public Onshape document and insert / refresh its features.

Keys: ONSHAPE_ACCESS_KEY / ONSHAPE_SECRET_KEY from the environment, or from the .env file named by
ONSHAPE_ENV (default: ~/mcp/onshape-mcp/.env, the onshape-mcp install). Keys never go into this repo.

usage:
  python onshape_sync.py info                    document elements
  python onshape_sync.py create-fs NAME          create a Feature Studio, store its id in onshape.json
  python onshape_sync.py push                    upload tern.fs, report compile notices
  python onshape_sync.py features                (re)insert the features listed in onshape.json into the Part Studio
  python onshape_sync.py status                  feature states of the Part Studio
"""
import json, os, sys, time
from pathlib import Path
import httpx

HERE = Path(__file__).resolve().parent
CFG = HERE / "onshape.json"
BASE = "https://cad.onshape.com"


def keys():
    ak, sk = os.getenv("ONSHAPE_ACCESS_KEY"), os.getenv("ONSHAPE_SECRET_KEY")
    if not (ak and sk):
        env = Path(os.getenv("ONSHAPE_ENV", Path.home() / "mcp" / "onshape-mcp" / ".env"))
        for line in env.read_text(encoding="utf-8").splitlines():
            k, _, v = line.partition("=")
            v = v.strip().strip('"').strip("'")
            if k.strip() == "ONSHAPE_ACCESS_KEY": ak = v
            if k.strip() == "ONSHAPE_SECRET_KEY": sk = v
    if not (ak and sk):
        sys.exit("Onshape keys not found")
    return ak, sk


CLIENT = httpx.Client(base_url=BASE, auth=keys(), timeout=120,
                      headers={"Accept": "application/json;charset=UTF-8; qs=0.09"})


def call(method, path, body=None, **params):
    for attempt in range(8):            # Onshape rate limit: wait and retry
        r = CLIENT.request(method, path, json=body, params=params or None)
        if r.status_code != 429:
            break
        wait = min(int(r.headers.get("Retry-After", "10") or 10), 60)
        print(f"  (rate limited, waiting {wait} s)", file=sys.stderr)
        time.sleep(wait)
    if r.status_code >= 400:
        sys.exit(f"{method} {path} -> {r.status_code}: {r.text[:1500]}")
    return r.json() if r.content else {}


def cfg():
    return json.loads(CFG.read_text(encoding="utf-8"))


def save(c):
    CFG.write_text(json.dumps(c, indent=2) + "\n", encoding="utf-8")


def dw(c):
    return f"d/{c['document']}/w/{c['workspace']}"


def elements(c):
    return call("GET", f"/api/v9/documents/{dw(c)}/elements")


def main():
    c = cfg(); cmd = sys.argv[1] if len(sys.argv) > 1 else "info"
    if cmd == "info":
        for e in elements(c):
            print(e["elementType"], e["id"], e["name"], e.get("microversionId"))
    elif cmd == "create-fs":
        r = call("POST", f"/api/v9/featurestudios/{dw(c)}", {"name": sys.argv[2]})
        c["featurestudio"] = r["id"]; save(c)
        r = call("GET", f"/api/v9/featurestudios/{dw(c)}/e/{c['featurestudio']}")
        print(r["contents"][:400])
    elif cmd == "push":
        path = f"/api/v9/featurestudios/{dw(c)}/e/{c['featurestudio']}"
        cur = call("GET", path)
        src = (HERE / c["source"]).read_text(encoding="utf-8")
        r = call("POST", path, {"contents": src, "serializationVersion": cur["serializationVersion"],
                                "sourceMicroversion": cur["sourceMicroversion"], "rejectMicroversionSkew": False})
        notices = r.get("notices") or []
        for n in notices:
            m = n.get("message", {})
            print(n.get("level"), m.get("message", m) if isinstance(m, dict) else m)
        print("pushed,", len(notices), "notices; microversion", r.get("microversionId", r.get("sourceMicroversion")))
    elif cmd == "features":
        mv = {e["id"]: e["microversionId"] for e in elements(c)}[c["featurestudio"]]
        ps = f"/api/v9/partstudios/{dw(c)}/e/{c['partstudio']}/features"
        have = {f["name"]: f for f in call("GET", ps)["features"]}
        for f in c["features"]:
            feat = {"btType": "BTMFeature-134", "featureType": f["type"], "name": f["name"],
                    "namespace": f"e{c['featurestudio']}::m{mv}", "parameters": f.get("parameters", [])}
            if f["name"] in have:
                fid = have[f["name"]]["featureId"]; feat["featureId"] = fid
                r = call("POST", f"{ps}/featureid/{fid}", {"btType": "BTFeatureDefinitionCall-1406", "feature": feat})
            else:
                r = call("POST", ps, {"btType": "BTFeatureDefinitionCall-1406", "feature": feat})
            st = r.get("featureState", {})
            print(f["name"], st.get("featureStatus"), st.get("inactive", ""))
    elif cmd == "status":
        r = call("GET", f"/api/v9/partstudios/{dw(c)}/e/{c['partstudio']}/features")
        names = {f["featureId"]: f["name"] for f in r["features"]}
        fs = r.get("featureStates", {})
        items = fs.items() if isinstance(fs, dict) else [(x["key"], x["value"]) for x in fs]
        for fid, st in items:
            print(names.get(fid, fid), st.get("featureStatus"))
        for p in call("GET", f"/api/v9/parts/{dw(c)}/e/{c['partstudio']}"):
            print("  part:", p["name"])
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
