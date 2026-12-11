"""Label each submarket region on a georeferenced MarketBeat raster and write GeoJSON.
Seeds: (x, y) on the raster + submarket name(s). Pixels join a seed's region by geodesic BFS
through pixels whose colour is within TOL of that seed's fill colour; road/label gaps are then
filled by nearest-label growth confined to the shaded metro footprint."""
import sys, json, numpy as np, cv2
from collections import deque
from shapely.geometry import Polygon, MultiPolygon, mapping
from shapely.ops import unary_union
from pyproj import Transformer

def label(img, seeds, tol, shaded):
    H, W = shaded.shape
    lab = np.full((H, W), -1, np.int16)
    f = img.astype(np.int16)
    dq = deque()
    cols = []
    for i, (x, y) in enumerate(seeds):
        patch = f[y-3:y+4, x-3:x+4].reshape(-1, 3)
        c = np.median(patch, 0); cols.append(c)
        lab[y, x] = i; dq.append((x, y))
    cols = np.array(cols)
    while dq:
        x, y = dq.popleft(); l = lab[y, x]; c = cols[l]
        for nx, ny in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if 0 <= nx < W and 0 <= ny < H and lab[ny, nx] < 0 and shaded[ny, nx] \
               and np.abs(f[ny, nx] - c).max() <= tol:
                lab[ny, nx] = l; dq.append((nx, ny))
    return lab

def grow(lab, mask, iters):
    lab = lab.copy()
    for _ in range(iters):
        un = (lab < 0) & mask
        if not un.any(): break
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            nb = np.roll(np.roll(lab, dy, 0), dx, 1)
            m = un & (nb >= 0) & (lab < 0)
            lab[m] = nb[m]
    return lab

def to_geojson(lab, names, geo, out, market, src, simplify_px=1.5):
    T = Transformer.from_crs(3857, 4326, always_xy=True)
    a, X0, Y0 = geo["a"], geo["X0"], geo["Y0"]
    feats = []
    for i, nm in enumerate(names):
        m = (lab == i).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        cs, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        polys = []
        for k, c in enumerate(cs):
            if hier[0][k][3] != -1 or cv2.contourArea(c) < 40: continue
            holes = [cs[j][:, 0, :] for j in range(len(cs)) if hier[0][j][3] == k and cv2.contourArea(cs[j]) > 2500]
            p = Polygon(c[:, 0, :] + .5, [h + .5 for h in holes]).buffer(0).simplify(simplify_px)
            polys.append(p)
        if not polys: print("EMPTY", nm); continue
        g = unary_union(polys)
        def tr(poly):
            def ring(r):
                xs, ys = np.array(r.coords).T
                lon, lat = T.transform(X0 + xs / a, Y0 - ys / a)
                return [(round(x, 6), round(y, 6)) for x, y in zip(lon, lat)]
            return Polygon(ring(poly.exterior), [ring(r) for r in poly.interiors])
        gg = unary_union([tr(p) for p in (g.geoms if hasattr(g, "geoms") else [g])])
        nm_list = nm if isinstance(nm, list) else [nm]
        feats.append({"type": "Feature", "properties": {
            "market": market, "sector": "Office", "submarket": nm_list[0],
            "marketbeat_submarkets": nm_list, "source": src,
            "method": "traced from MarketBeat map raster, georeferenced to TIGER 2024 interstates",
            "approx_accuracy_m": round(1 / a * 2)}, "geometry": mapping(gg)})
    json.dump({"type": "FeatureCollection", "features": feats}, open(out, "w"))
    print("wrote", out, len(feats))
