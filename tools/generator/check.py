from geom import *
from collections import Counter, defaultdict
from itertools import combinations

base = Path("records")
base.mkdir(exist_ok=True)
d = json.load(open("readback.json", encoding="utf8"))
D = math.dist
pad = {(r, b): (n, (x, y), l, w) for n, r, b, x, y, w, h, l, s in d["pad"]}
assert len(pad) == 1580
for f, balls in [("U1", U), ("U2", M)]:
    for k, pos in balls.items():
        assert D(pos, pad[f, k][1]) < 0.000003
    assert len(balls) == sum(r == f for r, k in pad)


def emit(file, head, rows):
    with (base / file).open("w", newline="", encoding="utf-8-sig") as f:
        wr = csv.writer(f)
        wr.writerow(head.split("|"))
        wr.writerows(rows)


# Independent reading of Micron Fig.6 rows, top view. Lower channel is vertically mirrored.
chart = [
    "- - G V2 ZQ0 ZQ1 V2 G - -",
    "- DQ0 Q DQ7 Q Q DQ15 Q DQ8 -",
    "G DQ1 DM0 DQ6 G G DQ14 DM1 DQ9 G",
    "Q G DQS0P G Q Q G DQS1P G Q",
    "G DQ2 DQS0N DQ5 G G DQ13 DQS1N DQ10 G",
    "V1 DQ3 Q DQ4 V2 V2 DQ12 Q DQ11 V1",
    "G ODT0_CA G V1 G G V1 G - G",
    "V2 A0 CS1N CS0N V2 V2 A2 A3 A4 V2",
    "G A1 G CKE0 CKE1 CLKP CLKN G A5 G",
    "V2 G V2 G - - G V2 G V2",
]
phys = {
    "G": "GND",
    "V1": "DDR_VDD1_1V8",
    "V2": "DDR_VDD2_1V1",
    "Q": "DDR_VDDQ_0V6",
    "-": "",
    "ZQ0": "ZQ0",
    "ZQ1": "ZQ1",
    "RESETN": "RESETN",
}
ball = []
for i, row in enumerate(chart):
    for ch, r in [("A", rows[i]), ("B", rows[21 - i])]:
        for col, fn in zip([1, 2, 3, 4, 5, 8, 9, 10, 11, 12], row.split()):
            key = r + str(col)
            fn = {"AB5": "G", "AB8": "G", "T11": "RESETN"}.get(key, fn)
            expected = phys.get(fn, fn + "_" + ch)
            assert pad["U2", key][0] == expected, (key, expected, pad["U2", key])
            ball.append([key, expected or "NC/DNU", pad["U2", key][0], "PASS"])
assert len(ball) == 200
emit("U2_ball_audit.csv", "U2球号|Micron图6归一名|PCB网络|匹配", ball)
# Compare logical endpoints against both schematic inputs, then reconstruct topology from copper, without solver path data.
Z = {1: 0, 3: 0.1995, 10: 1.3655, 12: 1.565}
gnd = [(x, y) for n, x, y, *_ in d["via"] if n == "GND"]
metrics = {}
ofst = []
retn = []
for n0, u, v, w, pl, _ in raw:
    n = n0[7:]
    assert v == w and set(k for k, data in pad.items() if data[0] == n) == {("U1", u), ("U2", v)}
    vi = [(x, y) for t, x, y, *_ in d["via"] if t == n]
    assert len(vi) in (0, 2)
    adj = defaultdict(list)
    pts = []
    layers = defaultdict(float)

    def node(p, l):
        for r, k in [("U1", u), ("U2", v)]:
            _, ctr, layer, diam = pad[r, k]
            if l == layer and D(p, ctr) < diam / 2:
                return r
        if p in vi:
            return ("V", p)
        return (l, p)

    for s, l, x, y, X, Y, w0 in d["seg"]:
        if n != s:
            continue
        p = (x, y)
        q = (X, Y)
        a = node(p, l)
        b = node(q, l)
        layers[l] += D(p, q)
        if a == b:
            continue
        adj[a].append(b)
        adj[b].append(a)
    for key, ch in adj.items():
        assert len(ch) == (1 if key in ["U1", "U2"] else 2), (key, n, ch)
    seen = set()
    visit = ["U1"]
    while visit:
        key = visit.pop()
        if key not in seen:
            seen.add(key)
            visit += adj[key]
    assert "U2" in seen and len(adj) == len(seen) and all(("V", p) in seen for p in vi)
    for p in vi:
        retn.append([n, *p, round(min(D(p, q) for q in gnd), 6)])
    j = max(layers)
    xy = sum(layers.values())
    dz = 2 * Z[j]
    pkg = float(pl) * 0.0254
    metrics[n] = dict(
        u=u,
        v=v,
        xy=round(xy, 6),
        z=round(dz, 6),
        pkg=round(pkg, 6),
        total=round(xy + pkg + dz, 6),
        vias=len(vi),
        ly=j,
    )
emit(
    "signals_71.csv",
    "Net|U1|U2|XY_mm|via_Z_mm_est|SoC_pkg_mm|XY+Z+pkg_mm_proxy|Vias|Deepest_L|Topology",
    [[n, *v.values(), "PASS"] for n, v in metrics.items()],
)
emit(
    "return_vias.csv",
    "Net|X_mm_from_U1_A1|Y_mm_from_U1_A1|Nearest_GND_via_mm",
    sorted(retn, key=lambda r: -r[3]),
)
grp = []
pairs = []


def chk(label, n1, n2, maxmm):
    lst = lambda arg: arg if isinstance(arg, list) else [arg]
    res = [label, "/".join(lst(n1)), "/".join(lst(n2)), maxmm]
    for code in ["xy", "total"]:
        av = lambda a: sum(metrics[n][code] for n in lst(a)) / len(lst(a))
        res.append(round(abs(av(n1) - av(n2)), 6))
    grp.append(res + ["PASS" if max(res[-2:]) < maxmm else "REVIEW"])
    return res


for ch in "AB":
    pair = lambda name: [name + s + "_" + ch for s in "PN"]
    ck = pair("CLK")
    for name in ["CLK", "DQS0", "DQS1"]:
        p, m = pair(name)
        pairs.append(chk("PN", p, m, 0.3048))
        assert metrics[p]["ly"] == metrics[m]["ly"]
    for i in [0, 1]:
        dq = pair(f"DQS{i}")
        chk("DQS-CK", dq, ck, 30.48)
        for n in [f"DQ{b}" for b in range(i * 8, 8 * i + 8)] + [f"DM{i}"]:
            chk("Byte-DQS", n + "_" + ch, dq, 15.24)
    for n in ["A" + str(i) for i in range(6)] + ["CKE0", "CKE1", "CS0N", "CS1N", "ODT0_CA"]:
        chk("CA/CMD-CK", n + "_" + ch, ck, 12.7)
emit(
    "length_checks.csv",
    "规则|信号或均值|参照或均值|阈值_mm|绝对差XY_mm|绝对差XY+Z+封装_mm|筛查",
    grp,
)
for code in ["PN", "DQS-CK", "Byte-DQS", "CA/CMD-CK"]:
    for h in (4, 5):
        print(code, h, max((v[h], v[1]) for v in grp if v[0] == code))
print("FLAGGED", [v for v in grp if v[-1] != "PASS"])
print(pairs)
print(
    "XY",
    min((v["xy"], n) for n, v in metrics.items()),
    max((v["xy"], n) for n, v in metrics.items()),
    "Net layers",
    Counter(v["ly"] for v in metrics.values()),
)
print("Return", max(v[3] for v in retn), sum(v[3] <= 1 for v in retn))
print(
    "DRC pad/track",
    len([p for p in d["pad"] if p[0]]),
    Counter(p[0] for p in d["via"] if p[0] not in pins),
)
print("sig seg", Counter(p[1] for p in d["seg"] if p[0] in pins))


def sep(p, a, b):
    x, y = b[0] - a[0], b[1] - a[1]
    t = min(1, max(0, ((p[0] - a[0]) * x + (p[1] - a[1]) * y) / (x * x + y * y)))
    return D(p, (a[0] + t * x, a[1] + t * y))


def sdist(a, b, x, y):
    return min(sep(a, x, y), sep(b, x, y), sep(x, a, b), sep(y, a, b))


def kind(n):
    return (
        "CLK"
        if n.startswith("CLK")
        else (
            "DQS"
            if n.startswith("DQS")
            else "DQ" if n.startswith(("DQ", "DM")) else "RST" if n == "RESETN" else "CA"
        )
    )


byNet = {}
segs = [t for t in d["seg"] if t[0] in metrics]
for (n, l, x, y, X, Y, w), (m, h, a, b, A, B, o) in combinations(segs, 2):
    if l != h or n == m:
        continue
    types = {kind(n), kind(m)}
    req = 0.27 if "CLK" in types or types == {"DQS", "DQ"} else 0.18
    if n.replace("N_", "P_") == m.replace("N_", "P_"):
        continue
    g = round(sdist((x, y), (X, Y), (a, b), (A, B)) - (w + o) / 2, 6)
    k = (n, m, req)
    if k not in byNet or g < byNet[k][0]:
        byNet[k] = (g, l)
sp = [[n, m, r, g, l, "PASS" if g >= r else "REVIEW"] for (n, m, r), (g, l) in byNet.items()]
sp.sort(key=lambda a: a[3] - a[2])
print("spacing", len(sp), len([v for v in sp if v[-1] == "REVIEW"]), sp[:6])
emit("spacing_same_layer.csv", "Net_A|Net_B|Screen_mm|Min_edge_to_edge_mm|Layer|Result", sp)
emit(
    "footprints.csv",
    "Ref|Value|X_mm_from_U1_A1|Y_mm_from_U1_A1|Layer|KiCad_angle_deg|Assigned|Pads",
    [
        [r, *v, sum(p[1] == r and bool(p[0]) for p in d["pad"]), sum(p[1] == r for p in d["pad"])]
        for r, v in sorted(d["fp"].items())
    ],
)
d["nets"] = metrics
d["pairs"] = pairs
Path("view.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), "utf8")
