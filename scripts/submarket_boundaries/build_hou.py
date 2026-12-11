import sys, json, numpy as np, cv2
sys.path.insert(0, "/tmp/claude-0/s/947209051298/scratchpad/work")
from vectorize import grow, to_geojson
from build_common import clean_small, drop_slivers
P = np.load("hou_pieces.npy")
G = {
 "Far Northwest": [0,1,2,3,4,5,6,7,8,9,11,101,102,103,105,106,108],
 "The Woodlands/Spring": [50,51,52,53],
 "North Belt/Greenspoint": [54,127],
 "Kingwood/Humble": [58,59,60,61,62,63,64,65,66,67,68,69,70,73,75,104,107],
 "North Loop/Northwest": [10,12,13,14,15,16,109,110,111],
 "West Belt": [71,72,74,76,77,79,80,82],
 "Katy/Grand Parkway West": [55],
 "Katy Freeway West": [42,43],
 "Katy Freeway East": [56,57],
 "Westchase": [91,92,93,95,96,98,99],
 "West Loop/Galleria": [112,113,114,115,116],
 "Inner Loop": [87,88,89,90,94],
 "Central Business District": [125],
 "Greenway": [126],
 "South Main/Medical Center": [17,18,19,20,21,22,23,24,25,117,118,119],
 "Southwest": [46],
 "Sugar Land": [26,27,29,30,31,32,34,36,38,39,120,122,124],
 "East/Southeast": [40,41,44,45,47,48,49,78,81,83,84,85,86,97,100],
 "NASA/Clear Lake": [28,33,35,37,121,123],
}
NAMES = [[k] for k in G]
H, W = P.shape; lab = np.full((H, W), -1, np.int16)
for i, (k, ids) in enumerate(G.items()):
    for pid in ids: lab[P == pid] = i
used = {p for v in G.values() for p in v}
info = json.load(open("hou_pieces.json"))
print("unassigned pieces:", [(p["id"], p["area"], p["pt"]) for p in info if p["id"] not in used])
foot = cv2.morphologyEx((lab >= 0).astype(np.uint8), cv2.MORPH_CLOSE,
                        cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))).astype(bool)
cs, _ = cv2.findContours(foot.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
foot = np.zeros((H, W), np.uint8); cv2.drawContours(foot, cs, -1, 1, -1); foot = foot.astype(bool)
lab = grow(lab, foot, 120)
lab = clean_small(lab, 400); lab = drop_slivers(lab, 0.02)
np.save("hou_final_lab.npy", lab)
rgb = cv2.imread("../mb/dl/hou-002.jpg")
rng = np.random.default_rng(5); pal = rng.integers(30, 240, (len(NAMES), 3))
ov = rgb.copy(); m = lab >= 0; ov[m] = (0.45 * rgb[m] + 0.55 * pal[lab[m]]).astype(np.uint8)
e = np.zeros(lab.shape, bool); e[:, 1:] |= lab[:, 1:] != lab[:, :-1]; e[1:] |= lab[1:] != lab[:-1]; ov[e] = 0
cv2.imwrite("hou_final_preview.png", ov)
to_geojson(lab, NAMES, json.load(open("hou_georef.json")), "houston_office_submarkets.geojson", "Houston",
  "Cushman & Wakefield MarketBeat Houston Office Q3 2026, submarket map (p.4)")
