"""Topo arcs -> borders snapped onto nearby highways, the rest straightened -> lon/lat polygons."""
import sys, json, numpy as np
from shapely.geometry import Polygon, LineString, MultiLineString, Point, mapping
from shapely.ops import unary_union
from shapely import STRtree
from pyproj import Transformer
topo, g, hw, out = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), json.load(open(sys.argv[3])), sys.argv[4]
D0 = D = float(sys.argv[5]); MINRUN, TOL = float(sys.argv[6]), float(sys.argv[7]); TOL0 = TOL
F = Transformer.from_crs(4326, 3857, always_xy=True); T = Transformer.from_crs(3857, 4326, always_xy=True)
def topx(l):
    x, y = F.transform(*np.array(l).T); return np.c_[(x - g["X0"]) * g["a"], (g["Y0"] - y) * g["a"]]
roads = [LineString(topx(l)) for l in hw["roads"] if len(l) > 1]
tree = STRtree(roads)
def near(p):
    pt = Point(p); i = tree.nearest(pt); r = roads[i]; q = r.interpolate(r.project(pt)); return pt.distance(q), (q.x, q.y)
def snapnode(p):
    d, q = near(p); return q if d <= D0 else tuple(p)
def clean(a):
    a = np.asarray(a, float); closed = len(a) > 3 and np.allclose(a[0], a[-1])
    L = LineString(a)
    if closed or L.length < 3:
        if closed: return np.array(Polygon(a).simplify(min(TOL, 2.5)).exterior.coords)
        return np.array([snapnode(a[0]), snapnode(a[-1])])
    n = max(2, int(L.length)); pts = [L.interpolate(i / n, normalized=True) for i in range(n + 1)]
    P = np.array([(p.x, p.y) for p in pts]); nr = [near(p) for p in P]
    on = np.array([d <= D for d, _ in nr])
    # close short gaps, drop short runs
    def runs(m):
        e = np.flatnonzero(np.diff(np.r_[0, m.astype(np.int8), 0])); return list(zip(e[::2], e[1::2]))
    for s, e in runs(~on):
        if e - s < 8 and s > 0 and e < len(on): on[s:e] = True
    for s, e in runs(on):
        if e - s < MINRUN: on[s:e] = False
    res = [snapnode(a[0])]
    segs = []; i = 0
    while i < len(on):
        j = i
        while j < len(on) and on[j] == on[i]: j += 1
        segs.append((on[i], i, j)); i = j
    for flag, s, e in segs:
        if flag:
            q = np.array([nr[k][1] for k in range(s, e)])
            # a projected run can hop between roads; keep it only where consecutive points stay close
            c = LineString(q).simplify(0.6) if len(q) > 1 else None
            res += list(c.coords) if c is not None else [tuple(q[0])]
        else:
            q = P[s:e]
            lead = [res[-1]]; 
            c = LineString(np.vstack([lead, q])).simplify(TOL) if len(q) else None
            if c is not None: res += list(c.coords)[1:]
    res.append(snapnode(a[-1]))
    # final pass: straighten the free parts joined to their neighbours, drop duplicate points
    o = [res[0]]
    for p in res[1:]:
        if np.hypot(p[0] - o[-1][0], p[1] - o[-1][1]) > 0.3: o.append(p)
    if len(o) < 2: o = [res[0], res[-1]]
    # remove spikes: an interior corner sharper than 40 degrees
    ch = True
    while ch and len(o) > 2:
        ch = False
        for i in range(1, len(o) - 1):
            u = np.subtract(o[i - 1], o[i]); v = np.subtract(o[i + 1], o[i])
            c = np.dot(u, v) / (np.hypot(*u) * np.hypot(*v) + 1e-9)
            if c > np.cos(np.radians(40)): del o[i]; ch = True; break
    return np.array(o)
use = {}
for geo in list(topo["objects"].values())[0]["geometries"]:
    for p in ([geo["arcs"]] if geo["type"] == "Polygon" else geo["arcs"]):
        for r in p:
            for i in r: use[i if i >= 0 else ~i] = use.get(i if i >= 0 else ~i, 0) + 1
D0 = D; arcs = []
for k, a in enumerate(topo["arcs"]):
    D = D0 if use.get(k, 0) > 1 else -1   # outer edge and airport edges: never snapped to a road
    aa = np.asarray(a, float); inner = aa[:, 0].min() > 80 and aa[:, 0].max() < g["W"] - 80 and aa[:, 1].min() > 190 and aa[:, 1].max() < g["H"] - 80
    TOL = TOL0 if (use.get(k, 0) > 1 or not inner) else 2.5   # airport edges keep their shape
    arcs.append(clean(a))
def ring(idx):
    pts = []
    for i in idx:
        a = arcs[i] if i >= 0 else arcs[~i][::-1]
        pts.extend(a[(1 if pts else 0):])
    return np.array(pts)
def ll(px):
    lon, lat = T.transform(g["X0"] + px[:, 0] / g["a"], g["Y0"] - px[:, 1] / g["a"])
    return [(round(float(x), 5), round(float(y), 5)) for x, y in zip(lon, lat)]
res = {}; pxres = {}
for geo in list(topo["objects"].values())[0]["geometries"]:
    polys = [geo["arcs"]] if geo["type"] == "Polygon" else geo["arcs"]
    ps = []
    for p in polys:
        rs = [ring(r) for r in p]; rs = [r for r in rs if len(r) >= 4]
        if rs: ps.append(Polygon(ll(rs[0]), [ll(h) for h in rs[1:]]).buffer(0))
    res[geo["properties"]["i"]] = unary_union(ps)
# no overlaps, and small gaps go to the neighbour they touch most
ks = sorted(res)
for a in ks:
    for b in ks:
        if b > a and res[a].intersects(res[b]): res[b] = res[b].difference(res[a]).buffer(0)
for k in ks:   # drop detached crumbs
    gs = [p for p in getattr(res[k], "geoms", [res[k]]) if p.area > 6e-5]
    res[k] = unary_union(gs)
U = unary_union(list(res.values()))
for P in getattr(U, "geoms", [U]):
    for h in P.interiors:
        hp = Polygon(h)
        if hp.area < 6e-5:
            b = max(ks, key=lambda k: res[k].buffer(1e-4).intersection(hp.exterior).length)
            res[b] = unary_union([res[b], hp.buffer(1e-6)]).buffer(0)
U = unary_union(list(res.values())); print("holes left:", [round(Polygon(h).area * 1e4, 2) for P in getattr(U, "geoms", [U]) for h in P.interiors])
json.dump({str(k): mapping(v) for k, v in res.items()}, open(out, "w"))
print({k: (v.geom_type, sum(len(p.exterior.coords) for p in getattr(v, "geoms", [v]))) for k, v in res.items()})
