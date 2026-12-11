import json, sys
a = json.load(open(sys.argv[1], encoding="utf-8")); b = json.load(open(sys.argv[2], encoding="utf-8"))
for path in sorted(set(a["paths"]) | set(b["paths"])):
    pa, pb = a["paths"].get(path), b["paths"].get(path)
    if pa == pb: continue
    for m in sorted(set(pa or {}) | set(pb or {})):
        x, y = (pa or {}).get(m), (pb or {}).get(m)
        if x == y: continue
        keys = sorted(k for k in set(x or {}) | set(y or {}) if (x or {}).get(k) != (y or {}).get(k))
        print(m.upper(), path, "->", keys)
        if "responses" in keys:
            for code in sorted(set(x["responses"]) | set(y["responses"])):
                if x["responses"].get(code) != y["responses"].get(code):
                    print("   ", code, json.dumps(x["responses"].get(code))[:110], "=>", json.dumps(y["responses"].get(code))[:150])
ca, cb = a["components"]["schemas"], b["components"]["schemas"]
print("components added:", sorted(set(cb) - set(ca)))
print("components removed:", sorted(set(ca) - set(cb)))
print("components changed:", sorted(k for k in set(ca) & set(cb) if ca[k] != cb[k]))
