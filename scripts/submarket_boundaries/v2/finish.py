"""TopoJSON arcs -> Chaikin-smoothed (junctions fixed) -> lon/lat polygons."""
import sys, json, numpy as np
from shapely.geometry import Polygon, MultiPolygon, mapping, shape
from shapely.ops import unary_union
from pyproj import Transformer
topo, georef, out, iters = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), sys.argv[3], int(sys.argv[4])
def chaikin(p, closed):
    p = np.asarray(p, float)
    for _ in range(iters):
        if closed:
            q = p[:-1]; nx = np.roll(q, -1, 0)
            r = np.empty((2 * len(q), 2)); r[0::2] = .75 * q + .25 * nx; r[1::2] = .25 * q + .75 * nx
            p = np.vstack([r, r[:1]])
        else:
            a, b = p[:-1], p[1:]
            r = np.empty((2 * len(a), 2)); r[0::2] = .75 * a + .25 * b; r[1::2] = .25 * a + .75 * b
            p = np.vstack([p[:1], r, p[-1:]])
    return p
arcs = []
for a in topo["arcs"]:
    a = np.asarray(a, float); closed = len(a) > 3 and np.allclose(a[0], a[-1])
    if len(a) > 2:
        from shapely.geometry import LineString
        a = np.array(LineString(chaikin(a, closed)).simplify(0.22).coords)
    arcs.append(a)
T = Transformer.from_crs(3857, 4326, always_xy=True); g = georef
def ring(idx):
    pts = []
    for i in idx:
        a = arcs[i] if i >= 0 else arcs[~i][::-1]
        pts.extend(a[(1 if pts else 0):])
    xs, ys = np.array(pts).T
    lon, lat = T.transform(g["X0"] + xs / g["a"], g["Y0"] - ys / g["a"])
    return [(round(float(x), 5), round(float(y), 5)) for x, y in zip(lon, lat)]
res = {}
obj = list(topo["objects"].values())[0]
for geo in obj["geometries"]:
    polys = [geo["arcs"]] if geo["type"] == "Polygon" else geo["arcs"]
    ps = [Polygon(ring(p[0]), [ring(h) for h in p[1:]]).buffer(0) for p in polys]
    res[geo["properties"]["i"]] = unary_union(ps)
json.dump({str(k): mapping(v) for k, v in res.items()}, open(out, "w"))
print({k: (v.geom_type, len(getattr(v, "geoms", [v])), sum(len(p.exterior.coords) for p in getattr(v, "geoms", [v]))) for k, v in res.items()})
