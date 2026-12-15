"""Label raster -> smooth, topology-consistent polygons (pixel coords GeoJSON for mapshaper)."""
import sys, json, numpy as np, cv2
from shapely.geometry import box, mapping
from shapely.ops import unary_union
lab = np.load(sys.argv[1]).astype(np.int32); out = sys.argv[2]; sigma = float(sys.argv[3])
H, W = lab.shape; n = lab.max() + 1
# smooth the label field: blur each label's mask, take the strongest (background competes too)
best = cv2.GaussianBlur((lab < 0).astype(np.float32), (0, 0), sigma); sm = np.full((H, W), -1, np.int32)
for l in range(n):
    b = cv2.GaussianBlur((lab == l).astype(np.float32), (0, 0), sigma)
    m = b > best; sm[m] = l; best[m] = b[m]
# drop specks: components under 150 px go to background
for l in range(n):
    k, cc, st, _ = cv2.connectedComponentsWithStats((sm == l).astype(np.uint8), connectivity=4)
    for i in range(1, k):
        if st[i, 4] < 150: sm[cc == i] = -1
np.save(out + "_lab.npy", sm)
feats = []
for l in range(n):
    m = sm == l; boxes = []
    for y in np.where(m.any(1))[0]:
        r = np.flatnonzero(np.diff(np.r_[0, m[y].astype(np.int8), 0]))
        boxes += [box(a, y, b, y + 1) for a, b in zip(r[::2], r[1::2])]
    feats.append({"type": "Feature", "properties": {"i": l}, "geometry": mapping(unary_union(boxes))})
json.dump({"type": "FeatureCollection", "features": feats}, open(out + "_px.geojson", "w"))
print("ok", n)
