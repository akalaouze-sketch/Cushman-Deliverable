import numpy as np, cv2, sys, json
sys.path.insert(0, "../work"); from vectorize import grow
src, out, keep_pts = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
lab = np.load(src).astype(np.int32); H, W = lab.shape
n, cc, st, _ = cv2.connectedComponentsWithStats((lab < 0).astype(np.uint8), connectivity=4)
keep = {cc[y, x] for x, y in keep_pts if lab[y, x] < 0}
print("kept holes:", [(int(i), int(st[i, 4])) for i in keep])
fill = np.zeros((H, W), bool)
for i in range(1, n):
    x, y, w, h, a = st[i]
    if i in keep or x == 0 or y == 0 or x + w == W or y + h == H: continue
    fill |= cc == i
print("filled px", int(fill.sum()))
np.save(out, grow(lab.astype(np.int16), (lab >= 0) | fill, 80))
