"""Remove bleed between submarkets: strip spikes and hairline tails, give every overlap to one side, make each
submarket one piece, and fill the small gaps between submarkets (airports stay as holes).
Rewrites 'p' (all 20 shapes) and the all-metro outline 'oa'. Run before and after road_wedges.py."""
import json, sys
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import set_precision
d = json.load(open(sys.argv[1])); S = d["subs"]; M2 = 111000 * 93000
G = {s["n"]: unary_union([Polygon(p[0], p[1:]) for p in s["p"]]).buffer(0) for s in S}
N = list(G)

def resolve(G, grid=1e-4):
    """snap every shape to one ~10 m grid, then give each overlap to the smaller shape"""
    G = {n: set_precision(g, grid) for n, g in G.items()}
    for i, a in enumerate(N):
        for b in N[i + 1:]:
            if not G[a].intersects(G[b]): continue
            o = G[a].intersection(G[b])
            if o.area == 0: continue
            big = a if G[a].area > G[b].area else b
            G[big] = set_precision(G[big].difference(o), grid)
    return G

def nparts(g): return len([q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area * M2 > 2000])

def fill_holes(G):
    U = unary_union(list(G.values()))
    for p in getattr(U, "geoms", [U]):
        for h in p.interiors:
            hp = Polygon(h)
            if hp.area * M2 > 1e6: continue                     # DFW Airport and Love Field stay open
            best = max(N, key=lambda m: G[m].buffer(1e-5).intersection(hp.exterior).length)
            G[best] = unary_union([G[best], hp.buffer(1e-6)]).buffer(0)
    return G

# 1) spikes and tails thinner than about 100 m
E = 0.0005
for n in N:
    g = G[n].buffer(-E, join_style=2).buffer(E, join_style=2)
    keep = [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area * M2 > 5000]
    if keep: G[n] = unary_union(keep)
# 2) overlaps, 3) gaps
G = resolve(G); G = fill_holes(G); G = resolve(G)
# 4) each submarket is one piece: a stray bit goes to the neighbour it shares the most border with
for n in N:
    parts = sorted([p for p in getattr(G[n], "geoms", [G[n]]) if p.geom_type == "Polygon"], key=lambda p: -p.area)
    for pc in parts[1:]:
        nb = max((m for m in N if m != n), key=lambda m: G[m].buffer(3e-5).intersection(pc.boundary).length)
        if G[nb].buffer(3e-5).intersection(pc.boundary).length == 0: continue
        G[n] = G[n].difference(pc.buffer(1e-7)).buffer(0); G[nb] = unary_union([G[nb], pc]).buffer(0)
G = resolve(G); G = fill_holes(G); G = resolve(G)

rnd = lambda r: [[round(x, 4), round(y, 4)] for x, y in r.coords]
for s in S:
    g = G[s["n"]]
    ps = sorted([p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area * M2 > 5000], key=lambda p: -p.area)
    s["p"] = [[rnd(r) for r in [p.exterior] + list(p.interiors)] for p in ps]
u = unary_union(list(G.values())).buffer(0.0004).buffer(-0.0004)
d["oa"] = [[rnd(r) for r in [p.exterior] + [h for h in p.interiors if Polygon(h).area > 1e-4]] for p in getattr(u, "geoms", [u]) if p.area > 1e-4]
G2 = {s["n"]: unary_union([Polygon(p[0], p[1:]) for p in s["p"]]).buffer(0) for s in S}
ov = sum(G2[a].intersection(G2[b]).area for i, a in enumerate(N) for b in N[i + 1:]) * M2
U2 = unary_union(list(G2.values())); holes = sorted([round(Polygon(h).area * M2) for p in getattr(U2, "geoms", [U2]) for h in p.interiors], reverse=True)
print("overlap left (sq m): %.0f | holes (sq m): %s | multi-part: %s" % (ov, holes[:5], {n: nparts(g) for n, g in G2.items() if nparts(g) > 1}))
json.dump(d, open(sys.argv[2], "w"), separators=(",", ":"))
