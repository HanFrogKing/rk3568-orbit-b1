from schematic import nat
from design import *
import xml.etree.ElementTree as ET
import hashlib

p = Path("records")
p.mkdir(exist_ok=True)


def emit(file, head, tab):
    with (p / file).open("w", newline="", encoding="utf-8-sig") as f:
        wr = csv.writer(f)
        wr.writerow(head.split("|"))
        wr.writerows(tab)


d = json.load(open("view.json", encoding="utf8"))
hd = hashlib.sha256(Path("build/RK3568_Orbit_B1.kicad_pcb").read_bytes()).hexdigest()
assert hd == d["sha256"]
assert len(d["pad"]) == 1580 and len(d["fp"]) == 213 and len(d["zone"]) == 14
rawsch = ET.parse("net.xml")
sch = {i.get("name"): {a.get("ref") + "." + a.get("pin") for a in i} for i in rawsch.iter("net")}
bb = defaultdict(set)
pads = {}
padlist = []
for n, r, k, x, y, w, h, l, s in d["pad"]:
    key = r + "." + k
    if r.startswith("H"):
        continue
    exp = pd[key]
    assert (
        exp[0] == n
        and math.dist([x, y], exp[1:3]) < 0.000004
        and exp[5] == l
        and max(abs(a - b) for a, b in zip(exp[3:5], (w, h))) < 0.00001
    ), (key, exp, n, x, y, w, h, l)
    exact = n or d["nc"][key]
    bb[exact].add(key)
    pads[key] = (n, x, y, l)
    padlist.append([r, k, n or "NC", s, l, round(x + 28, 6), round(y + 18, 6), w, h, exact])
assert bb == sch and len(pads) == 1576 and set(pads) == set(pd)
assert all(set(v) == bb[n] and len(v) > 1 for n, v in allnets.items())
assert len(d["nc"]) == 329
assert all(d["fp"][r][0] == f[0] for r, f in fp.items())
assert len(rawsch.findall(".//comp")) == len(fp) == 209
emit(
    "pads.csv",
    "Ref|Pin|Net_or_NC|PinFunction|Layer|X_from_left_mm|Y_from_top_mm|Width_mm|Height_mm|KiCad_net",
    sorted(padlist, key=lambda p: (nat(p[0]), nat(p[1]))),
)
emit(
    "symbol_pcb_match.csv",
    "Net|Type|PCB_N|SCH_N|Symmetric_difference|Status|Nodes",
    [
        [
            n,
            "NC" if n.startswith("unconnected-(") else "circuit",
            len(bb[n]),
            len(sch[n]),
            len(bb[n] ^ sch[n]),
            "PASS",
            " ".join(sorted(bb[n], key=nat)),
        ]
        for n in sorted(bb, key=nat)
    ],
)
tab = defaultdict(list)
for r, (v, x, y, w, h, t, l, a) in fp.items():
    if r[0] not in "JT":
        tab[(r[0], v, t)].append(r)
emit(
    "BOM_study.csv",
    "Type|Nominal value or part|Package|Count|Refs",
    [[*k, len(v), " ".join(sorted(v, key=nat))] for k, v in sorted(tab.items())],
)
print("BOM", sum(map(len, tab.values())))
labels = {
    G: "地",
    VI: "底板稳压输入 3.3 V；非 5 V",
    IO: "模块开关 3.3 V，未核载流",
    V1: "共享 1.8 V；仅作电平参考",
    "OTG_VBUSDET": "底板需做检测电平适配；非 USB 供电脚",
    "HOST_EN": "GPIO0_A6 预留使能，需软件配置",
    "SD_CLK": "经 R36 接 U1.H28",
    "PWR_KEY_N": "PMIC 开机键",
    "RESET_N": "系统复位",
    "RTC_32K": "PMIC 32 kHz",
    "ADC1": "模拟输入，量程待核",
    "RECOVERY": "启动选择 ADC，与 TP1 不同",
    "SD_CARD_3V3": "PMIC SWOUT2；负载待核",
}
ptable = []
for key, n in js.items():
    _, x, y, l = pads[key]
    r, num = key.split(".")
    ic = [k for k in allnets[n] if k.startswith("U")]
    desc = labels.get(n, "")
    balls = " / ".join(ic) if n not in planes else ""
    fn = " / ".join(pd[k][-1] for k in ic) if n not in planes else ""
    if n.startswith("CAN"):
        desc = "逻辑信号；需外接 CAN 收发器"
    if n.startswith("ETH"):
        desc = "GMAC1；需外接 PHY"
    if n.startswith("USB_"):
        desc = "USB3_OTG0 的 USB 2.0 线对"
    if n.startswith("HDMI"):
        desc = "HDMI TX；底板负责接口适配与保护"
    if n == "SD_CLK":
        balls = "U1.H28 via R36"
        fn = pd["U1.H28"][-1]
    ptable.append([r, num, n, round(28 + x, 4), round(18 + y, 4), "B.Cu", balls, fn, desc])
assert len(ptable) == 100
emit(
    "Pinout_100.csv",
    "接口|脚号|网络|顶视距板左边_mm|顶视距板上边_mm|焊盘面|芯片焊盘|球位复用功能|说明",
    ptable,
)
emit(
    "Probe_9.csv",
    "TP|Net|X_from_left_mm|Y_from_top_mm|Layer",
    [
        [k, v[0], round(v[1] + 28, 5), round(v[2] + 18, 5), v[3]]
        for k, v in sorted(pads.items())
        if k.startswith("TP")
    ],
)
# Retain original names as extracted from copper, no inferred length from ratsnest.
length = Counter()
lyr = defaultdict(set)
widths = defaultdict(set)
nv = Counter(x[0] for x in d["via"])
seg = Counter()
gnd = [v[1:3] for v in d["via"] if v[0] == G]
for n, l, x, y, u, v, w in d["seg"]:
    length[n] += math.hypot(x - u, y - v)
    lyr[n].add(l)
    widths[n].add(w)
    seg[n] += 1
assert not (set(length) | set(nv)) - set(allnets)
emit(
    "net_summary.csv",
    "Network|PadCount|ViaCount|Segments|Summed_XY_mm_incl_branches|Track_layers|MinWidth_mm|MaxWidth_mm|Nodes",
    [
        [
            n,
            len(bb[n]),
            nv[n],
            seg[n],
            round(length[n], 6),
            "/".join(map(str, sorted(lyr[n]))),
            min(widths[n], default=""),
            max(widths[n], default=""),
            " ".join(sorted(bb[n], key=nat)),
        ]
        for n in sorted(allnets, key=nat)
    ],
)
d["data"] = {
    n: dict(
        xy=round(length[n], 6),
        ll=sorted(lyr[n]),
        ly=max(
            lyr[n] or {1},
            key=lambda i: sum(
                math.hypot(x - u, y - v) for a, l, x, y, u, v, w in d["seg"] if a == n and l == i
            ),
        ),
        via=nv[n],
        k=sorted(bb[n], key=nat),
    )
    for n in sorted(allnets, key=nat)
}
d["power"] = [*planes, PM, AV, AI, AP, SD, AC, IM9, IMG, "SD_CARD_3V3", "PM_A", "PM_D", "EMMC_VDDI"]
for name in ["HDMI_CK", "HDMI_D0", "HDMI_D1", "HDMI_D2", "USB"]:
    a, b = (name + "_P", name + "_N") if name != "USB" else ("USB_DP", "USB_DM")
    assert len(bb[a]) == len(bb[b]) == nv[a] == nv[b] == 2
    d["pairs"].append([name, a, b, None, round(abs(length[a] - length[b]), 6), None])
emit(
    "pairs_11.csv",
    "P|N|P_XY_mm|N_XY_mm|Abs_Delta_XY_mm|P_vias|N_vias|Longest_layer_P|Longest_layer_N",
    [
        [
            a,
            b,
            round(length[a], 6),
            round(length[b], 6),
            diff,
            nv[a],
            nv[b],
            d["data"][a]["ly"],
            d["data"][b]["ly"],
        ]
        for label, a, b, lim, diff, total in d["pairs"]
    ],
)
print("pairs", d["pairs"][-5:])


# Recover the routed path between two pad centers. Each segment is counted once; arbitrary point contacts in the pad are merged.
def pathlen(n, ref1, ref2):
    import heapq

    links = defaultdict(list)
    vias = [(x, y) for s, x, y, *_ in d["via"] if s == n]
    kk = bb[n]

    def resolve(pt, l):
        for k in kk:
            _, x, y, ll = pads[k]
            if ll == l and math.dist(pt, (x, y)) < 0.036:
                return k
        return str((0 if pt in vias else l, *pt))

    for s, l, x, y, X, Y, w in d["seg"]:
        if n != s:
            continue
        a = resolve((x, y), l)
        b = resolve((X, Y), l)
        z = math.hypot(X - x, Y - y)
        links[a].append((b, z))
        links[b].append((a, z))
    for pt in vias:
        a = resolve(pt, 1)
        b = resolve(pt, 12)
        links[a].append((b, 0))
        links[b].append((a, 0))
    q = [(0, ref1)]
    seen = set()
    while q:
        z, k = heapq.heappop(q)
        if k == ref2:
            return z
        if k in seen:
            continue
        seen.add(k)
        for v, t in links[k]:
            heapq.heappush(q, (z + t, v))
    raise ValueError((n, ref1, ref2, str(links)))


results = []
emlen = {}
for suffix in ["CLK", "DS", "CMD"] + ["D" + str(i) for i in range(8)] + ["RST_N"]:
    n = "EMMC_" + suffix
    na = "EMMC_CLK_SRC" if suffix == "CLK" else n
    nb = "EMMC_DS_SRC" if suffix == "DS" else n
    a = next(k for k in bb[na] if k.startswith("U1"))
    b = next(k for k in bb[nb] if k.startswith("U3"))
    r = {"CLK": "R4", "DS": "R5"}.get(suffix, "")
    xy = pathlen(na, a, r + ".1") + pathlen(nb, r + ".2", b) if r else pathlen(n, a, b)
    emlen[suffix] = xy
    results.append(
        [
            suffix,
            a,
            b,
            r,
            round(xy, 6),
            round(sum(length[v] for v in {na, nb}) - xy, 6),
            round(abs(xy - emlen["CLK"]), 6),
            round(abs(xy - emlen.get("DS", xy)), 6),
        ]
    )
results[0][-1] = results[1][-2]
emit(
    "eMMC_paths.csv",
    "Signal|SoC|eMMC|SeriesPart_excluded|Main_XY_mm|Other_copper_mm|Delta_CLK_mm|Delta_DS_mm",
    results,
)
print("eMMC", results)
print(
    "nets",
    len(allnets),
    "pads",
    len(pads),
    "vias",
    len(d["via"]),
    "tracks",
    len(d["seg"]),
    "track mm",
    sum(length.values()),
    "layers",
    Counter(t[1] for t in d["seg"]),
    "via types",
    Counter(tuple(t[3:]) for t in d["via"]),
)
print(
    "DDR nearest",
    max((min(math.dist(v[1:3], g) for g in gnd), v[0]) for v in d["via"] if v[0] in pins),
)
print(
    "GND gap sample total",
    sum(
        float(r[1])
        for r in list(csv.reader((p / "plane_projection.csv").open(encoding="utf-8-sig")))[1:]
    ),
)
print("board hash", hd)
print("version", d["version"])
Path("viewer.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), "utf8")
