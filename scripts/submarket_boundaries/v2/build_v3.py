"""Page data for the DFW / Dallas map: 20 submarkets, blue shade per submarket, label anchors, outlines, tiered highways, shield points."""
import json, sys, random, numpy as np
from shapely.geometry import shape, LineString
from shapely.ops import polylabel, unary_union
ll, R, names_src, out = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), json.load(open(sys.argv[3])), sys.argv[4]
NAMES = [f["properties"]["submarket"] for f in names_src["features"]]
# Dallas view: HPI report order (CBD first, then north), MarketBeat names. The rest are only on the DFW map.
DALLAS = ["Dallas CBD", "Uptown/Turtle Creek", "North Central Expressway", "Preston Center", "Far North Dallas", "LBJ Freeway", "Richardson/Plano",
          "Legacy/Frisco", "Las Colinas", "West Love Field", "Lewisville/Carrollton", "Southlake/Westlake", "Deep Ellum/East Dallas"]
OTHER = ["Southwest Dallas", "Mid Cities", "Fort Worth CBD", "North Fort Worth", "East Fort Worth", "West Fort Worth", "South Fort Worth"]
ORDER = DALLAS + OTHER
CUT = 32.742                                              # Dallas view shows nothing south of I-30
SHORT = {"Dallas CBD": "CBD", "Uptown/Turtle Creek": "Uptown", "North Central Expressway": "North Central|Expressway", "Far North Dallas": "Far North|Dallas",
         "LBJ Freeway": "LBJ", "Legacy/Frisco": "Legacy /|Frisco", "Lewisville/Carrollton": "Lewisville /|Carrollton", "Southlake/Westlake": "Southlake /|Westlake",
         "Deep Ellum/East Dallas": "Deep Ellum /|East Dallas", "Southwest Dallas": "Southwest|Dallas", "West Love Field": "West|Love Field", "Richardson/Plano": "Richardson /|Plano",
         "Preston Center": "Preston|Center", "North Fort Worth": "North|Fort Worth", "East Fort Worth": "East|Fort Worth", "West Fort Worth": "West|Fort Worth",
         "South Fort Worth": "South|Fort Worth", "Fort Worth CBD": "Fort Worth|CBD"}
MOBILE = {"North Central Expressway": "N. Central|Expy", "Deep Ellum/East Dallas": "East Dallas", "Lewisville/Carrollton": "Lewisville", "Southlake/Westlake": "Southlake",
          "Legacy/Frisco": "Legacy/Frisco", "Richardson/Plano": "Richardson/|Plano", "Southwest Dallas": "SW Dallas", "West Love Field": "W. Love|Field",
          "North Fort Worth": "N. Fort Worth", "East Fort Worth": "E. Fort Worth", "West Fort Worth": "W. Fort Worth", "South Fort Worth": "S. Fort Worth", "Fort Worth CBD": "FW CBD"}
HINT = {"Dallas CBD": "SW", "Uptown/Turtle Creek": "E", "North Central Expressway": "E", "LBJ Freeway": "E", "West Love Field": "W", "Fort Worth CBD": "W"}
G = {NAMES[int(k)]: shape(v) for k, v in ll.items()}; G = {n: G[n] for n in ORDER}
# shades: look-alike blues are pushed as far apart on the map as possible (every pair scored by colour difference x closeness)
PAL = ["#e8f0fa", "#d3e3f5", "#bfd5ee", "#a6cbe3", "#b5c1e8", "#94b6e0", "#7fa8cc", "#6f9ad6", "#5687c6", "#3f74b5"]
NS = len(PAL); rgb = [np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float) for c in PAL]
dE = [[float(np.linalg.norm(rgb[i] - rgb[j])) for j in range(NS)] for i in range(NS)]
adj = {a: [b for b in ORDER if b != a and G[a].buffer(0.002).intersects(G[b])] for a in ORDER}
km = lambda a, b: G[a].distance(G[b]) * 100
# cost = sum over pairs of (how alike the two blues are) x (how close the two submarkets are); two submarkets per shade.
n = len(ORDER); P = np.zeros((n, n)); S = np.array([[max(0.0, 1 - dE[i][j] / 75) ** 2 for j in range(NS)] for i in range(NS)])
for i, a in enumerate(ORDER):
    for j, b in enumerate(ORDER):
        if i != j: P[i, j] = 50 if b in adj[a] else 50 / (1 + km(a, b) / 3) ** 2
def cost(sh): return float((P * S[np.ix_(sh, sh)]).sum()) / 2
random.seed(5); best = None
for rs in range(40):
    sh = np.array(random.sample([k % NS for k in range(n)], n)); cur = cost(sh); T = 20.0
    for it in range(6000):
        i, j = random.sample(range(n), 2)
        if sh[i] == sh[j]: continue
        sh[i], sh[j] = sh[j], sh[i]; c = cost(sh)
        if c < cur or random.random() < np.exp((cur - c) / T): cur = c
        else: sh[i], sh[j] = sh[j], sh[i]
        T = max(0.05, T * 0.9988)
    if best is None or cur < best[0]: best = (cur, sh.copy())
shade = {a: int(best[1][i]) for i, a in enumerate(ORDER)}; used = [list(shade.values()).count(k) for k in range(NS)]
pairs = [(round(dE[shade[a]][shade[b]]), round(km(a, b)), a, b) for i, a in enumerate(ORDER) for b in ORDER[i + 1:]]
print("least colour difference between neighbours:", min(p for p in pairs if p[1] == 0)[:1], "| same-shade pairs (km apart):", sorted([(p[1], p[2], p[3]) for p in pairs if p[0] == 0]))
rnd = lambda r: [[round(x, 4), round(y, 4)] for x, y in r.coords]
subs = []
for n in ORDER:
    g = G[n]; parts = sorted(getattr(g, "geoms", [g]), key=lambda p: -p.area); a = polylabel(parts[0], tolerance=0.001)
    subs.append({"n": n, "l": SHORT.get(n, n), "m": MOBILE.get(n, ""), "s": shade[n], "d": int(n in DALLAS), "a": [round(a.x, 4), round(a.y, 4)], "h": HINT.get(n, ""),
                 "p": [[rnd(r) for r in [p.exterior] + list(p.interiors)] for p in parts]})
def outline(ns):
    u = unary_union([G[n].buffer(0.0004) for n in ns]).buffer(-0.0004)
    return [[rnd(r) for r in [p.exterior] + [h for h in p.interiors if shape({"type": "Polygon", "coordinates": [list(h.coords)]}).area > 1e-4]] for p in getattr(u, "geoms", [u]) if p.area > 1e-4]
roads = []; shields = {}
for r in R["roads"]:
    c = r["c"]
    if r["n"] == "360": c = [p for p in c if p[1] >= 32.676]          # south of I-20 it is frontage fragments
    if len(c) < 2: continue
    roads.append({"t": r["t"], "c": c})
    if r["n"] == "PGBT": continue                                      # no shield for the turnpike
    L = LineString(c); step = 0.045
    if L.length > step: shields.setdefault(r["n"], [r["t"], []])[1].extend([[round(L.interpolate(d).x, 4), round(L.interpolate(d).y, 4)] for d in np.arange(step / 2, L.length, step)])
json.dump({"box": R["box"], "cut": CUT, "pal": PAL, "subs": subs, "oa": outline(ORDER), "od": outline(DALLAS), "roads": roads, "shields": [[k, v[0], v[1]] for k, v in shields.items()]}, open(out, "w"), separators=(",", ":"))
import os; print(os.path.getsize(out), used)
