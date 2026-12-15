"""Where a drawn highway runs inside a submarket within ~200 m of its edge, the thin strip between highway and edge
goes to the neighbour, so the border sits on the highway (fixes the CBD showing past I-345/US 75 when selected)."""
import json, sys
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union, linemerge
from shapely import set_precision
d = json.load(open(sys.argv[1])); S = d["subs"]; M2 = 111000 * 93000
G = {s["n"]: unary_union([Polygon(p[0], p[1:]) for p in s["p"]]).buffer(0) for s in S}
ROADS = [LineString(r["c"]) for r in d["roads"] if r["t"] == 1 or r["n"] in ("75", "DNT")]
moved = []
for n in list(G):
    for L in ROADS:
        inside = L.intersection(G[n])
        for seg in [x for x in getattr(inside, "geoms", [inside]) if x.geom_type == "LineString" and x.length * 111000 > 300]:
            for side in (1, -1):
                strip = seg.buffer(side * 0.002, single_sided=True).intersection(G[n])
                for pc in getattr(strip, "geoms", [strip]):
                    if pc.geom_type != "Polygon" or pc.area * M2 < 500: continue
                    # a thin strip whose far side is a neighbour's border: it is the sliver between highway and border
                    width = pc.area / max(seg.length, 1e-9) * 111000
                    others = unary_union([G[m] for m in G if m != n]).buffer(3e-5)
                    contact = pc.boundary.intersection(others).length
                    if width > 120 or contact < seg.length * .6: continue
                    nb = max((m for m in G if m != n), key=lambda m: G[m].buffer(3e-5).intersection(pc.boundary).length)
                    np_ = lambda g: len([q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area * M2 > 2000])
                    after = G[n].difference(pc.buffer(1e-7)).buffer(0)
                    if np_(after) > np_(G[n]): continue          # never cut a submarket in two
                    G[n] = after; G[nb] = unary_union([G[nb], pc]).buffer(0)
                    moved.append((n, nb, round(pc.area * M2), round(width)))
print("strips moved:", moved)
G = {k: set_precision(v, 1e-4) for k, v in G.items()}
rnd = lambda r: [[round(x, 4), round(y, 4)] for x, y in r.coords]
for s in S:
    g = G[s["n"]]; ps = sorted([p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area * M2 > 5000], key=lambda p: -p.area)
    s["p"] = [[rnd(r) for r in [p.exterior] + list(p.interiors)] for p in ps]
json.dump(d, open(sys.argv[2], "w"), separators=(",", ":"))
