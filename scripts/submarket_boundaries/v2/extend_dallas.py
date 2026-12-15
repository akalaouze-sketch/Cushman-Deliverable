"""Dallas view only: a rectangular frame (straight top, I-30 bottom, sides at the outermost submarkets) that the
Dallas submarkets fill edge to edge. Gaps along the frame are handed to the nearest Dallas submarket by growing
each one outward in small steps; airports and Southwest Dallas stay as they are. Original shapes ('p') are kept
for the DFW view; the Dallas-view shapes go in 'pd', the frame in 'frame'."""
import json, sys, math, numpy as np
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
from shapely import affinity
d = json.load(open(sys.argv[1])); S = d["subs"]; cut = d["cut"]; K = math.cos(math.radians(32.9))
sc = lambda g: affinity.scale(g, K, 1, origin=(0, 0)); un = lambda g: affinity.scale(g, 1 / K, 1, origin=(0, 0))
G = {s["n"]: sc(unary_union([Polygon(p[0], p[1:]) for p in s["p"]]).buffer(0)) for s in S}
DAL = [s["n"] for s in S if s["d"]]; U = unary_union([G[n] for n in DAL])
xL, _, xR, _ = U.bounds
tops = []
for x in np.linspace(xL, xR, 300)[3:-3]:
    i = LineString([(x, cut), (x, 34)]).intersection(U)
    if not i.is_empty: tops.append(i.bounds[3])
yT = float(np.median(tops)); R = box(xL, cut, xR, yT); RB = R.buffer(0.002, join_style=2)
metro = unary_union(list(G.values()))
holes = [Polygon(h) for p in getattr(metro, "geoms", [metro]) for h in p.interiors if Polygon(h).area > 2e-5]
gap = RB.difference(U).difference(G["Southwest Dallas"])
for h in holes: gap = gap.difference(h)
edge = RB.exterior.buffer(0.004)
fill = unary_union([c for c in getattr(gap, "geoms", [gap]) if c.intersects(edge) and c.area > 1e-7])
print("frame top %.4f, fill %.0f sq km" % (yT, fill.area * 111 ** 2))
grow = {n: G[n] for n in DAL}; rem = fill
for k in range(400):
    if rem.is_empty or rem.area < 1e-8: break
    took = False
    for n in DAL:
        piece = grow[n].buffer(0.0015, join_style=2).intersection(rem)
        if piece.is_empty or piece.area < 1e-10: continue
        grow[n] = unary_union([grow[n], piece]).buffer(0); rem = rem.difference(piece); took = True
    if not took: break
rnd = lambda r: [[round(x, 4), round(y, 4)] for x, y in r.coords]
# straighten the new borders with shared topology (mapshaper), so neighbours keep one identical line
import subprocess, os
from shapely.geometry import mapping, shape
fc = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"n": n}, "geometry": mapping(un(grow[n].intersection(RB).buffer(0)))} for n in DAL]}
json.dump(fc, open("_grow.json", "w"))
subprocess.run("npx -y mapshaper -i _grow.json snap snap-interval=0.0006 -simplify dp interval=250 keep-shapes -o format=geojson _grow_s.json", shell=True, check=True, capture_output=True)
GS = {f["properties"]["n"]: sc(shape(f["geometry"]).buffer(0)).buffer(0.0004, join_style=2).buffer(-0.0008, join_style=2).buffer(0.0004, join_style=2) for f in json.load(open("_grow_s.json"))["features"]}   # heal hairline slits, drop thin spikes
for s in S:
    if not s["d"]: continue
    g = GS[s["n"]]
    ps = [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 3e-4]
    s["pd"] = [[rnd(r) for r in [p.exterior] + list(p.interiors)] for p in (un(p) for p in ps)]
u = un(unary_union([GS[n] for n in DAL]).buffer(0.0004).buffer(-0.0004))
d["od"] = [[rnd(r) for r in [p.exterior] + [h for h in p.interiors if Polygon(h).area > 1e-5]] for p in getattr(u, "geoms", [u]) if p.area > 1e-4]
d["frame"] = [round(xL / K, 4), cut, round(xR / K, 4), round(yT, 4)]
json.dump(d, open(sys.argv[2], "w"), separators=(",", ":")); print("frame", d["frame"], "left unfilled sq km %.2f" % (rem.area * 111 ** 2))
