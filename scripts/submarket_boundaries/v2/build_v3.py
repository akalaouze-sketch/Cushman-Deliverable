"""Page data for the Dallas-only map: 14 submarkets, blue shade per submarket, label anchors, tiered highways, shield points."""
import json, sys, numpy as np
from shapely.geometry import shape, LineString, mapping
from shapely.ops import polylabel, unary_union
ll, R, names_src, out = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), json.load(open(sys.argv[3])), sys.argv[4]
NAMES = [f["properties"]["submarket"] for f in names_src["features"]]
# HPI report order (CBD first, then north), C&W names; the two south/east ones HPI does not cover go last
ORDER = ["Dallas CBD", "Uptown/Turtle Creek", "North Central Expressway", "Preston Center", "Far North Dallas", "LBJ Freeway", "Richardson/Plano",
         "Legacy/Frisco", "Las Colinas", "West Love Field", "Lewisville/Carrollton", "Southlake/Westlake", "Deep Ellum/East Dallas", "Southwest Dallas"]
SHORT = {"Dallas CBD": "CBD", "Uptown/Turtle Creek": "Uptown", "North Central Expressway": "North Central|Expressway", "Far North Dallas": "Far North|Dallas",
         "LBJ Freeway": "LBJ", "Legacy/Frisco": "Legacy /|Frisco", "Lewisville/Carrollton": "Lewisville /|Carrollton", "Southlake/Westlake": "Southlake /|Westlake",
         "Deep Ellum/East Dallas": "Deep Ellum /|East Dallas", "Southwest Dallas": "Southwest|Dallas", "West Love Field": "West|Love Field", "Richardson/Plano": "Richardson /|Plano", "Preston Center": "Preston|Center"}
MOBILE = {"North Central Expressway": "N. Central|Expy", "Deep Ellum/East Dallas": "East Dallas", "Lewisville/Carrollton": "Lewisville", "Southlake/Westlake": "Southlake", "Uptown/Turtle Creek": "Uptown", "Legacy/Frisco": "Legacy/Frisco", "Richardson/Plano": "Richardson/|Plano", "Southwest Dallas": "SW Dallas", "West Love Field": "W. Love|Field"}
HINT = {"Dallas CBD": "SW", "Uptown/Turtle Creek": "E", "North Central Expressway": "E", "LBJ Freeway": "E", "West Love Field": "W", "Preston Center": "C"}
G = {NAMES[int(k)]: shape(v) for k, v in ll.items()}
G = {n: G[n] for n in ORDER}
# shades: neighbours never share one, and are pushed apart on the ramp
# shades: 9 blues (darkest is the cap). Look-alike shades are pushed as far apart on the map as possible:
# every pair is scored by colour difference weighted by closeness, neighbours hardest of all.
PAL = ["#e1ecf9", "#cfe0f4", "#bdd4ee", "#a5c9e4", "#b3c2e6", "#92b4df", "#7da7cd", "#6b97d1", "#4f82c0"]
NS = len(PAL); rgb = [np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float) for c in PAL]
dE = [[float(np.linalg.norm(rgb[i] - rgb[j])) for j in range(NS)] for i in range(NS)]
adj = {a: [b for b in ORDER if b != a and G[a].buffer(0.002).intersects(G[b])] for a in ORDER}
km = lambda a, b: G[a].distance(G[b]) * 100
W = {(a, b): (60 if b in adj[a] else min(60, 1500 / (km(a, b) + 3) ** 2)) for a in ORDER for b in ORDER if a < b}
import random
random.seed(11); best = None
def score(sh):
    used = [list(sh.values()).count(k) for k in range(NS)]
    return sum(w * min(dE[sh[a]][sh[b]], 70) for (a, b), w in W.items()) - 4000 * sum(dE[sh[a]][sh[b]] < 28 for a in ORDER for b in adj[a] if a < b) - 5000 * sum(max(0, u - 2) for u in used) - 300 * sum(u == 0 for u in used), used
for rs in range(400):
    sh = {n: random.randrange(NS) for n in ORDER}; cur = score(sh)[0]; moved = True
    while moved:
        moved = False
        for n in ORDER:
            for k in range(NS):
                old = sh[n]; sh[n] = k; v = score(sh)[0]
                if v > cur + 1e-9: cur = v; moved = True
                else: sh[n] = old
    if best is None or cur > best[0]: best = (cur, dict(sh), score(sh)[1])
shade, used = best[1], best[2]
print("closest look-alikes:", sorted([(round(dE[shade[a]][shade[b]]), round(km(a, b)), a, b) for (a, b) in W if dE[shade[a]][shade[b]] < 30])[:8])
subs = []
for n in ORDER:
    g = G[n]; parts = sorted(getattr(g, "geoms", [g]), key=lambda p: -p.area)
    a = polylabel(parts[0], tolerance=0.001)
    subs.append({"n": n, "l": SHORT.get(n, n), "s": shade[n], "a": [round(a.x, 4), round(a.y, 4)], "h": HINT.get(n, ""), "m": MOBILE.get(n, ""),
                 "p": [[[[round(x, 4), round(y, 4)] for x, y in r.coords] for r in [p.exterior] + list(p.interiors)] for p in parts]})
roads = []; shields = {}
for r in R["roads"]:
    c = r["c"]
    if r["n"] == "360": c = [p for p in c if p[1] >= 32.676]          # south of I-20 it is frontage fragments
    if len(c) < 2: continue
    roads.append({"t": r["t"], "c": c})
    L = LineString(c); step = 0.045
    if L.length > step: shields.setdefault(r["n"] if r["n"] != "35" else "35", [r["t"], []])[1].extend([[round(L.interpolate(d).x, 4), round(L.interpolate(d).y, 4)] for d in np.arange(step / 2, L.length, step)])
json.dump({"box": R["box"], "subs": subs, "roads": roads, "shields": [[k, v[0], v[1]] for k, v in shields.items()]}, open(out, "w"), separators=(",", ":"))
import os; print(os.path.getsize(out), {n: shade[n] for n in ORDER}, used)
