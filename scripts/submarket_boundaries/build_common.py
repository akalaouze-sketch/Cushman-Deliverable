import numpy as np, cv2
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

def drop_slivers(lab, frac):
    for l in np.unique(lab[lab >= 0]):
        n, cc, st, _ = cv2.connectedComponentsWithStats((lab == l).astype(np.uint8), connectivity=4)
        big = st[1:, 4].max()
        for i in range(1, n):
            if st[i, 4] < frac * big: lab[cc == i] = -1
    return lab
