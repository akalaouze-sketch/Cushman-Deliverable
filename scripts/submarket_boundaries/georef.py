"""Register a MarketBeat map raster to Web Mercator by matching its highway lines
against TIGER primary roads (interstates/US highways). Model: px = a*(X-X0), py = -a*(Y-Y0)
(Web Mercator meters; north-up, uniform scale -- what a Mapbox basemap export is)."""
import sys, json, numpy as np, cv2, shapefile
from pyproj import Transformer
img_path, out, lon0, lon1, lat0, lat1 = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7])
T = Transformer.from_crs(4326, 3857, always_xy=True)
im = cv2.imread(img_path); H, W = im.shape[:2]
g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
th = cv2.morphologyEx(g, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21)))
road = (th > 10).astype(np.uint8)
cv2.imwrite(out + "_roadmask.png", road * 255)
# TIGER interstates (S1100 primary) within a generous bbox
sf = shapefile.Reader("/tmp/claude-0/s/947209051298/scratchpad/tiger/tl_2024_48_prisecroads.shp")
lines = []
for sr in sf.iterShapeRecords():
    if sr.record["MTFCC"] != "S1100": continue
    pts = np.array(sr.shape.points)
    if pts[:, 0].max() < lon0 - .5 or pts[:, 0].min() > lon1 + .5 or pts[:, 1].max() < lat0 - .5 or pts[:, 1].min() > lat1 + .5: continue
    X, Y = T.transform(pts[:, 0], pts[:, 1]); lines.append(np.c_[X, Y])
allp = np.vstack(lines)
# distance transform of image roads -> smooth score
dist = cv2.distanceTransform(1 - road, cv2.DIST_L2, 5)
score_img = np.exp(-dist / 4.0).astype(np.float32)
xa, ya = T.transform([lon0, lon1], [lat0, lat1])
best = None
a_guess = W / (xa[1] - xa[0])
for a in a_guess * np.linspace(0.7, 1.4, 57):
    # render roads at scale a into a canvas big enough, then FFT-correlate for translation
    Xmin, Ymax = allp[:, 0].min(), allp[:, 1].max()
    cw = int((allp[:, 0].max() - Xmin) * a) + 4; ch = int((Ymax - allp[:, 1].min()) * a) + 4
    if cw > 6000 or ch > 6000: continue
    can = np.zeros((ch, cw), np.float32)
    for L in lines:
        p = np.c_[(L[:, 0] - Xmin) * a, (Ymax - L[:, 1]) * a].astype(np.int32)
        cv2.polylines(can, [p], False, 1.0, 2)
    res = cv2.matchTemplate(can, score_img, cv2.TM_CCORR) if (ch >= H and cw >= W) else None
    if res is None: continue
    # template = image inside canvas: offset (ox,oy) means image px(0,0) at canvas (ox,oy)
    _, mv, _, loc = cv2.minMaxLoc(res)
    if best is None or mv > best[0]:
        best = (mv, a, loc, Xmin, Ymax)
mv, a, (ox, oy), Xmin, Ymax = best
X0 = Xmin + ox / a; Y0 = Ymax - oy / a
print("score", mv, "a", a, "m/px", 1 / a)
inv = Transformer.from_crs(3857, 4326, always_xy=True)
corners = [inv.transform(X0 + px / a, Y0 - py / a) for px, py in [(0, 0), (W, 0), (W, H), (0, H)]]
print("corners lon/lat", corners)
json.dump({"a": a, "X0": X0, "Y0": Y0, "W": W, "H": H, "score": mv}, open(out + "_georef.json", "w"))
# overlay check
ov = im.copy()
for L in lines:
    p = np.c_[(L[:, 0] - X0) * a, (Y0 - L[:, 1]) * a].astype(np.int32)
    cv2.polylines(ov, [p], False, (0, 0, 255), 2)
cv2.imwrite(out + "_overlay.png", ov)
