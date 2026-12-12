from copper import *
import numpy as np
from itertools import product
from scipy.spatial import cKDTree
from math import hypot

TT = np.array([r[2:6] for r in tr])
A = TT[:, :2]
B = TT[:, 2:]
Bma = B - A
AB = (Bma**2).sum(1)
Pd = np.array([[x, y, w / 2, h / 2, c] for n, x, y, w, h, l, c, _ in pd.values()])
PC = Pd[:, :2]
PW = Pd[:, 2:4]
PR = Pd[:, 4] * Pd[:, 2]
PW[Pd[:, 4] == 1] = 0
VP = np.array([a[1:3] for a in vi])
VR = np.array([v[3] * 0.5 for v in vi])
PN = np.array([v[0] for v in pd.values()])
PS = np.array([v[5] for v in pd.values()])
TN = np.array([s[0] for s in tr])
TS = np.array([s[1] for s in tr])
VN = np.array([s[0] for s in vi])
TW = np.array([s[-1] for s in tr])
BGA = Counter()
threshold = 0.104


# Exact centre-to-segment distances. Bounding rectangles overestimate rounded pad copper.
def pt(p, a, b):
    u = p - a
    v = b - a
    t = np.clip((u * v).sum(-1) / (v * v).sum(-1), 0, 1)
    return np.linalg.norm(u - v * t[:, None], axis=-1)


def segdist(i):
    return np.minimum.reduce([pt(A[i], A, B), pt(B[i], A, B), pt(A, A[i], B[i]), pt(B, A[i], B[i])])


def pdist(i):
    a = A[i]
    b = B[i]
    g = np.minimum(
        np.linalg.norm(np.maximum(abs(a - PC) - PW, 0), axis=1),
        np.linalg.norm(np.maximum(abs(b - PC) - PW, 0), axis=1),
    )
    for k in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
        g = np.minimum(g, pt(PC + PW * k, a, b))
    return g - PR


for i in sorted(range(len(tr)), key=lambda i: not tr[i][0].startswith("SW_")):
    n, l, x, y, u, v, w = tr[i]
    if i < len(basetr) or n in pins:
        continue
    goal = (
        0.65
        if n.startswith("SW_")
        else (
            0.43
            if n in planes and (abs(x) > 12 or abs(y) > 24)
            else (
                0.19
                if n in planes
                else (
                    0.20
                    if n in [AV, PM, AP, AI, SD, AC, IMG, IM9, "SD_CARD_3V3", "EMMC_VDDI"]
                    else w
                )
            )
        )
    )
    if goal <= w:
        continue
    ds = segdist(i) - TW / 2
    ds[(TN == n) | (TS != l)] = 99
    dp = pdist(i)
    dp[(PN == n) | (PS != l)] = 99
    dv = pt(VP, A[i], B[i]) - VR
    dv[VN == n] = 99
    width = max(
        w, min(goal, math.floor(200 * (min(np.min(ds), np.min(dp), np.min(dv)) - threshold)) / 100)
    )
    tr[i][-1] = width
    TW[i] = width
print("SW widths", [(n, w) for n, l, x, y, u, v, w in tr if n.startswith("SW_")])
print("signal widening", sum(w > 0.09 for *_, w in tr))


def safe(x, y, n, rad, via=False):
    if (
        min(abs(x + 28), abs(x - 28), abs(y + 18), abs(y - 36)) < 0.65
        or min(hypot(x - u, y - v) for u, v in holes) < 1.98
    ):
        return False
    if any(
        (abs(u - x) < 0.6 and abs(v - y) < 0.6)
        and hypot(x - u, y - v) < max(0.405 if n == t else 0.11 + rad + w / 2, 0.36)
        for t, u, v, w, z in vi
    ):
        return False
    P = np.array([x, y])
    i = np.flatnonzero(np.max(abs(P - PC) - PW, axis=1) < 0.52)
    mask = (PN[i] != n) if via else np.ones(len(i), bool)
    if (
        np.linalg.norm(np.maximum(abs(P - PC[i]) - PW[i], 0), axis=1) - PR[i] < (rad + 0.112) * mask
    ).any():
        return False
    i = np.flatnonzero(
        ((P + (0.54) >= np.minimum(A, B)) & (P - (0.54) <= np.maximum(A, B))).all(axis=1)
        & (TN != n)
    )
    if (pt(P, A[i], B[i]) - TW[i] / 2 < rad + 0.115).any():
        return False
    return True


# Only copper-filled in-pad candidates permitted on same-net output land.
for i in range(1, 8):
    n, x, y, w, h, *_ = pd["L" + str(i) + ".2"]
    cand = [(x + u * w, y + v * h) for u, v in product([-0.27, 0, 0.27], repeat=2)]
    add = 0
    for X, Y in cand:
        if safe(X, Y, n, 0.15, True):
            vi.append([n, X, Y, 0.30, 0.15])
            add += 1
        if add >= 3:
            break
    print("parallel", i, n, add)
# Add release ground vias on both sides of signal launches if space permits.
refvia = [(x, y) for n, x, y, w, h in vi if n == G]
sv = [
    (x, y, n)
    for n, x, y, w, h in vi
    if n in pins or n.startswith(("EMMC", "HDMI", "USB_", "SD_", "ETH_"))
]
near = lambda x, y: min(hypot(x - p, y - q) for p, q in refvia)
for x, y, n in sorted(sv, key=lambda t: -near(*t[:2])):
    if near(x, y) < 1.04:
        continue
    ok = False
    for rad in [0.58, 0.75, 0.94, 1.14, 1.39]:
        if rad >= near(x, y) - 0.055:
            break
        for i in range(16):
            X = round(x + rad * math.cos(math.pi * i / 8), 3)
            Y = round(y + rad * math.sin(math.pi * i / 8), 3)
            if safe(X, Y, G, 0.13):
                vi.append([G, X, Y, 0.26, 0.12])
                refvia.append((X, Y))
                ok = True
                break
        if ok:
            break
# Fences along the outer profile, with a second row behind the LGA terminals.
for X, Y in (
    [(x, y) for x in range(-22, 23, 3) for y in (-16.9, 32.5)]
    + [(x, y) for x in (-25, 25) for y in range(-12, 31, 3)]
    + [(x, y) for x in (-11, 11) for y in range(-12, 26, 3)]
):
    if near(X, Y) > 1.18 and safe(X, Y, G, 0.15):
        vi.append([G, X, Y, 0.3, 0.15])
        refvia.append((X, Y))
# Mid-channel escape between FB_GPU and the GND via, stopping inside the L2.1 copper.
tr = [t for t in tr if t[0] != "SW_GPU"] + [
    ["SW_GPU", 1, -17.6, 11.3, -17.05, 11.3, 0.24],
    ["SW_GPU", 1, -17.05, 11.3, -16.25, 12.1, 0.24],
]
print(len(vi), len(tr))
json.dump([tr, vi], open("wide.json", "w"))
