"""Option A data: same page data, plus 'q' = one of 4 soft blues. Neighbours never share one; same-shade pairs pushed far apart."""
import json, sys, random, numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union
d = json.load(open(sys.argv[1])); S = d["subs"]; n = len(S)
G = [unary_union([Polygon(p[0], p[1:]) for p in s["p"]]).buffer(0) for s in S]
adj = np.array([[i != j and G[i].buffer(0.002).intersects(G[j]) for j in range(n)] for i in range(n)])
km = np.array([[G[i].distance(G[j]) * 100 for j in range(n)] for i in range(n)])
def cost(q):
    same = np.equal.outer(q, q) & ~np.eye(n, dtype=bool)
    return 1000 * (same & adj).sum() + (same * (30 / (km + 3))).sum()
random.seed(3); best = None
for r in range(60):
    q = np.array([random.randrange(4) for _ in range(n)]); c = cost(q); T = 5.0
    for it in range(4000):
        i = random.randrange(n); o = q[i]; q[i] = random.randrange(4); c2 = cost(q)
        if c2 < c or random.random() < np.exp((c - c2) / T): c = c2
        else: q[i] = o
        T = max(.02, T * .998)
    if best is None or c < best[0]: best = (c, q.copy())
q = best[1]
for s, v in zip(S, q): s["q"] = int(v)
print("neighbour clashes:", int((np.equal.outer(q, q) & adj).sum() // 2), "| counts:", [int((q == k).sum()) for k in range(4)])
json.dump(d, open(sys.argv[2], "w"), separators=(",", ":"))
