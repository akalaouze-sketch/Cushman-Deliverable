import sys, json, numpy as np, cv2
img, out, palette = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
minarea = int(sys.argv[4]) if len(sys.argv) > 4 else 250
rgb = cv2.cvtColor(cv2.imread(img), cv2.COLOR_BGR2RGB).astype(np.int32)
P = np.array(palette)
d = ((rgb[:, :, None, :] - P[None, None]) ** 2).sum(-1)
cls = d.argmin(-1); dmin = d.min(-1)
cls[dmin > 22 ** 2 * 3] = -1          # roads, labels, background noise
chroma = cv2.blur((rgb[..., 2] - rgb[..., 0]).astype(np.float32), (9, 9))
cls[chroma < 12] = -1                   # grey basemap outside every submarket
H, W = cls.shape
pieces = np.full((H, W), -1, np.int32); info = []
for k in range(len(P)):
    m = cv2.morphologyEx((cls == k).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, cc, st, cen = cv2.connectedComponentsWithStats(m, connectivity=4)
    for i in range(1, n):
        if st[i, 4] < minarea: continue
        pid = len(info); pieces[cc == i] = pid
        ys, xs = np.where(cc == i); j = len(xs) // 2
        # a representative interior point: the pixel farthest from the piece edge
        dt = cv2.distanceTransform((cc == i).astype(np.uint8), cv2.DIST_L2, 3)
        yy, xx = np.unravel_index(dt.argmax(), dt.shape)
        info.append({"id": pid, "tone": k, "area": int(st[i, 4]), "pt": [int(xx), int(yy)]})
np.save(out + "_pieces.npy", pieces); json.dump(info, open(out + "_pieces.json", "w"))
vis = cv2.imread(img)
rng = np.random.default_rng(1); pal = rng.integers(30, 250, (len(info) + 1, 3))
m = pieces >= 0; vis[m] = (0.4 * vis[m] + 0.6 * pal[pieces[m]]).astype(np.uint8)
for p in info:
    x, y = p["pt"]; s = str(p["id"])
    cv2.putText(vis, s, (x - 8, y + 5), 0, 0.55, (255, 255, 255), 4); cv2.putText(vis, s, (x - 8, y + 5), 0, 0.55, (0, 0, 0), 1)
cv2.imwrite(out + "_pieces.png", vis)
print(len(info), "pieces")
