import sys, json, numpy as np, cv2
sys.path.insert(0, "/tmp/claude-0/s/947209051298/scratchpad/work")
from vectorize import grow, to_geojson
from pyproj import Transformer
def clean_small(lab, minpx):
    """Reassign tiny islands (letter counters, label halos) to the label that surrounds them."""
    out = lab.copy()
    for l in np.unique(lab[lab >= 0]):
        n, cc, st, _ = cv2.connectedComponentsWithStats((lab == l).astype(np.uint8), connectivity=4)
        for i in range(1, n):
            if st[i, 4] >= minpx: continue
            m = cc == i
            ring = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~m
            v = lab[ring]; v = v[(v >= 0) & (v != l)]
            out[m] = np.bincount(v).argmax() if len(v) else -1
    return out
P = np.load("dfw_pieces.npy"); info = json.load(open("dfw_pieces.json"))
NAMES = [["Legacy/Frisco"],["Richardson/Plano"],["Lewisville/Carrollton"],["Far North Dallas"],["Las Colinas"],
 ["North Fort Worth"],["Southlake/Westlake"],["LBJ Freeway"],["Preston Center"],["North Central Expressway"],
 ["West Love Field"],["Uptown/Turtle Creek"],["CBD Core","Arts District","West End"],["Deep Ellum/East Dallas"],
 ["East Fort Worth"],["Mid Cities"],["Fort Worth CBD"],["West Fort Worth"],["South Fort Worth"],["Southwest Dallas"]]
ix = {n[0]: i for i, n in enumerate(NAMES)}; ix["CBD"] = ix["CBD Core"]
A = {0:"North Fort Worth",1:"Far North Dallas",2:"Las Colinas",3:"North Central Expressway",4:"North Central Expressway",
 5:"Southwest Dallas",6:"South Fort Worth",7:"Legacy/Frisco",8:"Southlake/Westlake",9:"Deep Ellum/East Dallas",
 10:"Preston Center",11:"East Fort Worth",12:"CBD",13:"West Fort Worth",
 **{k:"Lewisville/Carrollton" for k in (14,15,16,17,18,19,20,50,64)},
 **{k:"LBJ Freeway" for k in (21,22,23,24,25,26,27,28,29,30,31,66,68)},
 **{k:"Mid Cities" for k in (32,33,34,35,36,37,38,41,42,43,44,45,72,73,74,76,77,78,79,80,81)},
 39:"Uptown/Turtle Creek",40:"Uptown/Turtle Creek",57:"Richardson/Plano",58:"Legacy/Frisco",62:"Legacy/Frisco",63:"Legacy/Frisco",
 71:"Fort Worth CBD",75:"Fort Worth CBD"}
# 67 (pale) = West Love Field west of I-35E, Uptown/Turtle Creek east of it
H, W = P.shape; lab = np.full((H, W), -1, np.int16)
for pid, nm in A.items(): lab[P == pid] = ix[nm]
geo = json.load(open("dfw_georef.json")); T = Transformer.from_crs(4326, 3857, always_xy=True)
import shapefile
sf = shapefile.Reader("/tmp/claude-0/s/947209051298/scratchpad/tiger/tl_2024_48_prisecroads.shp")
cut = np.zeros((H, W), np.uint8)
for sr in sf.iterShapeRecords():
    if sr.record["FULLNAME"].replace(" ", "") == "I-35E":
        pts = np.array(sr.shape.points)
        if not ((pts[:,1] > 32.76) & (pts[:,1] < 32.86) & (pts[:,0] > -96.88) & (pts[:,0] < -96.79)).any(): continue
        X, Y = T.transform(pts[:,0], pts[:,1])
        p = np.c_[(X - geo["X0"]) * geo["a"], (geo["Y0"] - Y) * geo["a"]].astype(np.int32)
        cv2.polylines(cut, [p], False, 1, 3)
m67 = (P == 67).astype(np.uint8); m67[cut > 0] = 0
n, cc = cv2.connectedComponents(m67, connectivity=4)
for i in range(1, n):
    ys, xs = np.where(cc == i)
    if len(xs) < 30: continue
    # side test: the component's mean x vs the I-35E line at that y; east of the freeway = Uptown
    cy, cx = ys.mean(), xs.mean()
    row = np.where(cut[int(cy)] > 0)[0]
    east = len(row) and cx > row.mean() and cy > 990
    lab[cc == i] = ix["Uptown/Turtle Creek" if east else "West Love Field"]
    print("67 part", len(xs), int(cx), int(cy), "Uptown" if east else "WLF")
assigned = (lab >= 0).astype(np.uint8)
foot = cv2.morphologyEx(assigned, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))).astype(bool)
lab = grow(lab, foot, 20)
# I-35E is the WLF / Uptown line: a WLF pixel more than 2 px on the freeway's northeast side
# (rows 990-1130; north of Oak Lawn only where the map's Uptown edge is, x > 1445) is Uptown
segs = []
for sr in sf.iterShapeRecords():
    if sr.record["FULLNAME"].replace(" ", "") == "I-35E":
        pts = np.array(sr.shape.points); X, Y = T.transform(pts[:, 0], pts[:, 1])
        q = np.c_[(X - geo["X0"]) * geo["a"], (geo["Y0"] - Y) * geo["a"]]
        for i in range(len(q) - 1):
            if 1300 < q[i, 0] < 1600 and 950 < q[i, 1] < 1170: segs.append((q[i], q[i + 1]))
A = np.array([s0 for s0, _ in segs]); B = np.array([s1 for _, s1 in segs])
ys, xs = np.where((lab == ix["West Love Field"]))
sel = (ys >= 990) & (ys <= 1130) & (xs > 1380)
for y, x in zip(ys[sel], xs[sel]):
    p = np.array([x, y], float); d = B - A
    t = np.clip(((p - A) * d).sum(1) / (d * d).sum(1), 0, 1); c = A + d * t[:, None]
    k = np.argmin(((p - c) ** 2).sum(1)); dist = np.sqrt(((p - c[k]) ** 2).sum())
    # B-A points northwest->southeast or reverse; normalise so the normal points northeast
    dd = d[k] if d[k][0] > 0 else -d[k]
    side = dd[0] * (p[1] - c[k][1]) - dd[1] * (p[0] - c[k][0])   # <0: northeast in image coords
    if side < 0 and dist > 2 and (y >= 1065 or x > 1445): lab[y, x] = ix["Uptown/Turtle Creek"]
# pale shade ~= the grey basemap outside the metro: keep only pixels with teal chroma
rgbf = cv2.imread("../mb/p4-002.jpg").astype(np.float32)
chroma = cv2.blur(rgbf[..., 0] - rgbf[..., 2], (15, 15))  # BGR: blue - red
outside = chroma < 9
lab[outside & (lab >= 0)] = -1
lab = clean_small(lab, 400)
# drop detached slivers: keep each label's components >= 2% of its largest
for l in np.unique(lab[lab >= 0]):
    n, cc, st, _ = cv2.connectedComponentsWithStats((lab == l).astype(np.uint8), connectivity=4)
    big = st[1:, 4].max()
    for i in range(1, n):
        if st[i, 4] < 0.02 * big: lab[cc == i] = -1
np.save("dfw_final_lab.npy", lab)
rgb = cv2.imread("../mb/p4-002.jpg")
rng = np.random.default_rng(7); pal = rng.integers(30, 240, (len(NAMES), 3))
ov = rgb.copy(); m = lab >= 0; ov[m] = (0.45 * rgb[m] + 0.55 * pal[lab[m]]).astype(np.uint8)
e = np.zeros(lab.shape, bool); e[:, 1:] |= lab[:, 1:] != lab[:, :-1]; e[1:] |= lab[1:] != lab[:-1]; ov[e] = 0
cv2.imwrite("dfw_final_preview.png", ov)
to_geojson(lab, NAMES, geo, "dfw_office_submarkets.geojson", "Dallas/Fort Worth",
  "Cushman & Wakefield MarketBeat Dallas/Fort Worth Office Q3 2026, Office Submarkets map (p.4)")
