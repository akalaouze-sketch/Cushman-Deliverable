"""Highway network where every line ends at another highway or the edge of the metro.
1) limited-access roads (TIGER S1100), twin carriageways dropped whole (never cut mid-line)
2) a freeway that stops being limited-access is continued along the same-named road (S1200)
3) any stub still ending in open space is trimmed back to its last junction"""
import sys, json, numpy as np, shapefile, shapely
from shapely.geometry import LineString, Point, box, shape
from shapely.ops import linemerge, unary_union
from pyproj import Transformer
polys = json.load(open(sys.argv[1])); out = sys.argv[2]
tr = Transformer.from_crs(4326, 32614, always_xy=True); inv = Transformer.from_crs(32614, 4326, always_xy=True)
F = lambda g: shapely.transform(g, lambda c: np.c_[tr.transform(c[:, 0], c[:, 1])])
B = lambda g: shapely.transform(g, lambda c: np.c_[inv.transform(c[:, 0], c[:, 1])])
U = unary_union([shape(g) for g in polys.values()])
outline = unary_union([shapely.Polygon(p.exterior) for p in getattr(U, "geoms", [U])])   # airports filled
Um = F(outline); inner = Um.buffer(-700); frame = Um.buffer(1500)
x0, y0, x1, y1 = outline.bounds; bb = box(x0 - .05, y0 - .05, x1 + .05, y1 + .05)
sf = shapefile.Reader("/tmp/claude-0/s/947209051298/scratchpad/tiger/tl_2024_48_prisecroads.shp")
prim, sec = {}, {}
for sr in sf.iterShapeRecords():
    r = sr.record; ls = LineString(sr.shape.points)
    if not ls.intersects(bb): continue
    g = F(ls).intersection(frame)
    if g.is_empty: continue
    (prim if r["MTFCC"] == "S1100" else sec).setdefault((r["RTTYP"], r["FULLNAME"]), []).append(g)
def pieces(parts):
    u = unary_union(parts); m = linemerge(u) if u.geom_type == "MultiLineString" else u
    return [g for g in getattr(m, "geoms", [m]) if g.geom_type == "LineString"]
pri = {"I": 0, "U": 1, "S": 2}
kept = []; cover = None
for (rt, nm), parts in sorted(prim.items(), key=lambda kv: (pri.get(kv[0][0], 3), -sum(p.length for p in kv[1]))):
    for s in sorted(pieces(parts), key=lambda s: -s.length):
        if s.length < 300: continue
        if cover is not None and s.intersection(cover).length > 0.85 * s.length: continue   # twin / alias
        kept.append([nm, s]); cover = s.buffer(120) if cover is None else cover.union(s.buffer(120))
def dangling(lines):
    res = []
    for i, (nm, s) in enumerate(lines):
        others = unary_union([t for j, (_, t) in enumerate(lines) if j != i])
        for end in (0, -1):
            p = Point(s.coords[end])
            if not inner.contains(p): continue            # reaches the edge of the metro: fine
            if others.distance(p) < 260: continue         # meets another highway: fine
            res.append((i, end, nm, p))
    return res
# 2) continue along the same-named surface road
secp = {nm: pieces(v) for (rt, nm), v in sec.items()}
for rnd in range(4):
    added = 0
    for i, end, nm, p in dangling(kept):
        cand = [s for s in secp.get(nm, []) if s.distance(p) < 200 and s.length > 500]
        if not cand: continue
        s = max(cand, key=lambda s: s.length)
        if s.intersection(cover).length > 0.6 * s.length: continue
        kept.append([nm, s]); cover = cover.union(s.buffer(120)); secp[nm].remove(s); added += 1
    if not added: break
# 3) trim stubs that still end in open space, back to the junction
net = unary_union([s for _, s in kept])                    # noded
segs = list(getattr(net, "geoms", [net]))
def key(c): return (round(c[0] / 40), round(c[1] / 40))
changed = True
while changed:
    changed = False; deg = {}
    for s in segs:
        for c in (s.coords[0], s.coords[-1]): deg[key(c)] = deg.get(key(c), 0) + 1
    keep = []
    for s in segs:
        dead = [c for c in (s.coords[0], s.coords[-1]) if deg[key(c)] == 1 and inner.contains(Point(c))]
        if dead and s.length < 9000: changed = True; continue
        keep.append(s)
    segs = keep
m = linemerge(unary_union(segs)); lines = [g for g in getattr(m, "geoms", [m])]
# 4) what is left: join an end that stops just short of a highway; drop a line that leads nowhere
from shapely.ops import nearest_points
for _ in range(6):
    fixed = False
    for k, s in enumerate(lines):
        if s.is_ring: continue
        rest = unary_union([t for t in lines if t is not s])
        for end in (0, -1):
            p = Point(s.coords[end])
            if not inner.contains(p) or rest.distance(p) <= 60: continue
            if rest.distance(p) < 1500:
                q = nearest_points(p, rest)[1]; c = list(s.coords)
                lines[k] = LineString(c + [q.coords[0]] if end == -1 else [q.coords[0]] + c)
            else:
                lines[k] = None
            fixed = True; break
        if fixed: break
    lines = [l for l in lines if l is not None]
    if not fixed: break
left = []
for s in lines:
    rest = unary_union([t for t in lines if t is not s])
    for end in (0, -1):
        p = Point(s.coords[end])
        if inner.contains(p) and rest.distance(p) > 60 and not s.is_ring: left.append([round(v, 4) for v in B(p).coords[0]])
rows = [[[round(x, 4), round(y, 4)] for x, y in B(s.simplify(40)).coords] for s in lines if s.length > 200]
oc = [[[round(x, 4), round(y, 4)] for x, y in p.exterior.coords] for p in getattr(outline, "geoms", [outline])]
json.dump({"roads": rows, "outline": oc, "open_ends": left}, open(out, "w"), separators=(",", ":"))
import os; print("bytes", os.path.getsize(out), "lines", len(rows), "ends still open:", left)
