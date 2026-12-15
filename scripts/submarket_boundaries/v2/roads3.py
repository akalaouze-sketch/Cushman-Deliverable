"""Named main highways for the Dallas map, in two tiers, each running to another highway or the data edge.
tier 1 = interstates, tier 2 = main US/state highways and tollways. Twin carriageways and aliases dropped."""
import sys, json, re, numpy as np, shapefile, shapely
from shapely.geometry import LineString, Point, box
from shapely.ops import linemerge, unary_union, nearest_points
from pyproj import Transformer
shp, out = sys.argv[1], sys.argv[2]
BOX = (-97.48, 32.54, -96.42, 33.25)                      # data edge (lon/lat)
tr = Transformer.from_crs(4326, 32614, always_xy=True); inv = Transformer.from_crs(32614, 4326, always_xy=True)
F = lambda g: shapely.transform(g, lambda c: np.c_[tr.transform(c[:, 0], c[:, 1])])
B = lambda g: shapely.transform(g, lambda c: np.c_[inv.transform(c[:, 0], c[:, 1])])
bb = box(*BOX); frame = F(bb); inner = frame.buffer(-1500)
T1 = {"I- 20": "20", "I- 30": "30", "I- 35 E": "35E", "I- 35 W": "35W", "I- 35": "35", "I- 45": "45", "I- 635": "635", "I- 820": "820"}
T2 = {"US Hwy 75": "75", "Dallas North Tollway": "DNT", "President George Bush Tpke": "PGBT", "State Hwy 190": "PGBT", "State Hwy 161": "PGBT",
      "N President George Bush Hwy": "PGBT", "President George Bush Hwy": "PGBT", "State Hwy 121": "121", "Sam Rayburn Fwy": "121", "S State Hwy 121": "121", "N State Hwy 121": "121",
      "State Hwy 183": "183", "State Hwy 114": "114", "E State Hwy 114": "114", "W State Hwy 114": "114", "State Hwy 360": "360",
      "US Hwy 67": "67", "US Hwy 175": "175", "US Hwy 80": "80"}
prim = {}; sec = {}
for sr in shapefile.Reader(shp).iterShapeRecords():
    r = sr.record; nm = r["FULLNAME"]
    if nm not in T1 and nm not in T2: continue
    ls = LineString(sr.shape.points)
    if not ls.intersects(bb): continue
    g = F(ls).intersection(frame)
    if g.is_empty: continue
    key = (1, T1[nm]) if nm in T1 else (2, T2[nm])
    (prim if r["MTFCC"] == "S1100" else sec).setdefault(key, []).append(g)
def pieces(parts):
    u = unary_union(parts); m = linemerge(u) if u.geom_type == "MultiLineString" else u
    return [g for g in getattr(m, "geoms", [m]) if g.geom_type == "LineString"]
kept = []; cover = None
for key, parts in sorted(prim.items(), key=lambda kv: (kv[0][0], -sum(p.length for p in kv[1]))):
    for s in sorted(pieces(parts), key=lambda s: -s.length):
        if s.length < 300: continue
        if cover is not None:
            s2 = s.difference(cover)                       # keep only what no kept line already covers
            for q in getattr(s2, "geoms", [s2]):
                if q.geom_type == "LineString" and q.length > 900: kept.append([key, q])
            cover = cover.union(s.buffer(130))
        else:
            kept.append([key, s]); cover = s.buffer(130)
def dangling(lines):
    res = []
    for i, (k, s) in enumerate(lines):
        others = unary_union([t for j, (_, t) in enumerate(lines) if j != i])
        for end in (0, -1):
            p = Point(s.coords[end])
            if inner.contains(p) and others.distance(p) > 60: res.append((i, end, k, p, others))
    return res
# same-named surface continuation, then join near misses
secp = {k: pieces(v) for k, v in sec.items()}
for rnd in range(5):
    added = 0
    for i, end, k, p, others in dangling(kept):
        cand = [s for s in secp.get(k, []) if s.distance(p) < 250 and s.length > 500]
        if not cand: continue
        s = max(cand, key=lambda s: s.length); secp[k].remove(s)
        q = s.difference(cover)
        for g in getattr(q, "geoms", [q]):
            if g.geom_type == "LineString" and g.length > 500: kept.append([k, g]); added += 1
        cover = cover.union(s.buffer(130))
    if not added: break
for rnd in range(600):
    d = dangling(kept)
    d = [x for x in d if x[4].distance(x[3]) < 2500]
    if not d: break
    i, end, k, p, others = d[0]; q = nearest_points(p, others)[1]; c = list(kept[i][1].coords)
    kept[i][1] = LineString(c + [q.coords[0]] if end == -1 else [q.coords[0]] + c)
# an end still open close to the data edge runs straight on to the edge
for i, end, k, p, others in dangling(kept):
    c = list(kept[i][1].coords); a = np.array(c[end]); b = np.array(c[end - 1 if end == -1 else 8 if len(c) > 8 else 1]) if False else np.array(c[-6 if end == -1 and len(c) > 6 else (5 if end == 0 and len(c) > 6 else (0 if end == -1 else -1))])
    v = a - b; v = v / (np.hypot(*v) + 1e-9); far = a + v * 9000
    hit = LineString([a, far]).intersection(frame.exterior)
    if hit.is_empty: continue
    q = hit if hit.geom_type == "Point" else list(hit.geoms)[0]
    kept[i][1] = LineString(c + [q.coords[0]] if end == -1 else [q.coords[0]] + c)
# short leftovers that touch nothing at either end are dropped
kept = [[k, s] for k, s in kept if s.length > 1500 or unary_union([t for _, t in kept if t is not s]).distance(s) < 60]
# merge per route
rows = []
for key in sorted({k for k, _ in kept}):
    m = pieces([s for k, s in kept if k == key])
    for s in m:
        if s.length > 400: rows.append({"t": key[0], "n": key[1], "c": [[round(x, 4), round(y, 4)] for x, y in B(s.simplify(35)).coords]})
left = [(k, [round(v, 3) for v in B(p).coords[0]]) for i, end, k, p, o in dangling(kept)]
json.dump({"box": BOX, "roads": rows}, open(out, "w"), separators=(",", ":"))
import os; print("bytes", os.path.getsize(out), "lines", len(rows), "open ends:", left)
