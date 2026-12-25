# Ubah data peta menjadi scene.json dalam meter lokal (x = timur, n = utara), pusat di kolam Bundaran HI.
import json, math, hashlib
d = json.load(open("data/city.json"))
pool = next(w for w in d["water"] if w["class"] == "water" and w["geometry"]["type"] == "Polygon")
ring = pool["geometry"]["coordinates"][0]
LON0 = sum(p[0] for p in ring) / len(ring); LAT0 = sum(p[1] for p in ring) / len(ring)
KX = 111320 * math.cos(math.radians(LAT0)); KY = 110574
P = lambda p: [round((p[0] - LON0) * KX, 2), round((p[1] - LAT0) * KY, 2)]
def area(r): return abs(sum(r[i][0]*r[i+1][1] - r[i+1][0]*r[i][1] for i in range(len(r)-1))) / 2
def rnd(s): return int(hashlib.md5(s.encode()).hexdigest()[:8], 16) / 0xffffffff
out = {"origin": [LON0, LAT0], "buildings": [], "roads": [], "parks": [], "pool": [P(p) for p in ring]}
est = 0
for b in d["buildings"]:
    r = [P(p) for p in b["geometry"]["coordinates"][0]]
    a = area(r)
    if a < 12: continue
    k = rnd(b["id"])
    if b["height"]: h = b["height"]
    elif b["num_floors"]: h = b["num_floors"] * 3.4
    else:  # perkiraan tetap dari id bangunan dan luas tapak
        est += 1
        h = 4 + k * 6 if a < 200 else (8 + k * 14 if a < 1200 else 18 + k * 45)
    out["buildings"].append({"r": r, "h": round(h, 1), "k": round(k, 3)})
W = {"primary": 14, "secondary": 10, "tertiary": 8, "residential": 6, "living_street": 4, "service": 4, "unclassified": 6}
for s in d["segments"]:
    if s["subtype"] != "road" or s["class"] not in W or s["geometry"]["type"] != "LineString": continue
    out["roads"].append({"p": [P(p) for p in s["geometry"]["coordinates"]], "w": W[s["class"]], "c": s["class"], "n": s["name"]})
for l in d["land_use"]:
    if l["geometry"]["type"] == "Polygon" and l["class"] in ("park", "grass", "garden", "pitch", "recreation_ground", "forest"):
        out["parks"].append([P(p) for p in l["geometry"]["coordinates"][0]])
# Jalur tokoh: Jalan M.H. Thamrin arah selatan, lalu masuk bundaran.
th = [s for s in d["segments"] if s["name"] and "Thamrin" in s["name"]]
main = next(s for s in th if len(s["geometry"]["coordinates"]) == 24)["geometry"]["coordinates"]
arc = next(s for s in th if len(s["geometry"]["coordinates"]) == 5)["geometry"]["coordinates"]
out["path"] = [P(p) for p in main + arc[1:]]
out["other"] = [P(p) for p in next(s for s in th if len(s["geometry"]["coordinates"]) == 27)["geometry"]["coordinates"]]
json.dump(out, open("data/scene.json", "w"))
pr = out["pool"]; rad = max(math.hypot(*p) for p in pr)
print(len(out["buildings"]), "bangunan,", est, "tinggi perkiraan;", len(out["roads"]), "jalan;", len(out["parks"]), "taman; radius kolam", round(rad, 1))
print("path", out["path"][0], out["path"][-6:], "landuse classes", set(l["class"] for l in d["land_use"]))
