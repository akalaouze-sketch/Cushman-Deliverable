import sys, json, re, numpy as np, shapefile
from shapely.geometry import LineString, MultiLineString, box, shape
from shapely.ops import linemerge, unary_union, transform
from pyproj import Transformer
polys = json.load(open(sys.argv[1])); out = sys.argv[2]
U = unary_union([shape(g) for g in polys.values()]); x0, y0, x1, y1 = U.bounds
bb = box(x0 - .03, y0 - .03, x1 + .03, y1 + .03)
F = Transformer.from_crs(4326, 32614, always_xy=True).transform; B = Transformer.from_crs(32614, 4326, always_xy=True).transform
sf = shapefile.Reader("/tmp/claude-0/s/947209051298/scratchpad/tiger/tl_2024_48_prisecroads.shp")
by = {}
for sr in sf.iterShapeRecords():
    r = sr.record
    if r["MTFCC"] != "S1100": continue
    ls = LineString(sr.shape.points)
    if not ls.intersects(bb): continue
    by.setdefault((r["RTTYP"], r["FULLNAME"]), []).append(transform(F, ls.intersection(bb)))
pri = {"I": 0, "U": 1, "S": 2}
kept = []; cover = None
for (rt, nm), parts in sorted(by.items(), key=lambda kv: (pri.get(kv[0][0], 3), -sum(p.length for p in kv[1]))):
    u = unary_union(parts); m = linemerge(u) if u.geom_type == "MultiLineString" else u; segs = [g for g in getattr(m, "geoms", [m]) if g.geom_type == "LineString"]
    for s in sorted(segs, key=lambda s: -s.length):
        if s.length < 400: continue
        if cover is not None:
            s = s.difference(cover)          # drop the twin carriageway / alias already drawn
        for q in getattr(s, "geoms", [s]):
            if q.geom_type != "LineString" or q.length < 5000: continue
            kept.append((rt, nm, q)); 
            cover = q.buffer(110) if cover is None else cover.union(q.buffer(110))
rows = {}
for rt, nm, q in kept:
    q = transform(B, q.simplify(45))
    rows.setdefault(nm, []).append([[round(x, 4), round(y, 4)] for x, y in q.coords])
json.dump(rows, open(out, "w"), separators=(",", ":"))
import os; print(os.path.getsize(out)); print(sorted((round(sum(LineString(l).length for l in v)*100), k) for k, v in rows.items())[::-1])
