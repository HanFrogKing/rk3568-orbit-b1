from geom import *
import pcbnew as k
from collections import Counter

p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("build/RK3568_Orbit_B1.kicad_pcb")
b = k.LoadBoard(str(p))
d = json.load(open("readback.json", encoding="utf8"))
zones = {z.GetLayer(): z for z in b.Zones() if z.GetNetname() == "GND"}
results = []
holes = []
for n in sorted(
    set(pins)
    | {
        s
        for s, *_ in d["seg"]
        if s.startswith(("HDMI_CK_", "HDMI_D", "USB_D", "ETH_", "EMMC_", "SD_"))
    }
):
    vi = [(x, y) for tag, x, y, w, o in d["via"] if tag == n]
    all_len = 0
    skipped = 0
    missing = 0
    flag = 0
    for tag, l, x, y, X, Y, w in d["seg"]:
        if tag != n:
            continue
        ly = k.In1_Cu if l in (1, 3) else k.In10_Cu
        z = zones[ly]
        L = math.hypot(X - x, Y - y)
        steps = math.ceil(L / 0.025)
        s = L / steps
        all_len += L
        for i in range(steps):
            a = (i + 0.5) / steps
            u = x + (X - x) * a
            v = y + (Y - y) * a
            if any(math.hypot(u - t, v - r) < 0.33 for t, r in vi):
                skipped += s
                continue
            if not z.HitTestFilledArea(
                ly, k.VECTOR2I(round((u + 145) * 1e6), round((v + 95) * 1e6))
            ):
                missing += s
                flag += 1
                holes.append((n, l, round(u, 5), round(v, 5)))
    results.append((n, round(all_len, 6), round(skipped, 6), round(missing, 6), flag))
print(
    "off-reference samples",
    len(holes),
    "total unref",
    sum(v[3] for v in results),
    "excluded",
    sum(v[2] for v in results),
    "outliers",
    sorted(results, key=lambda a: -a[3])[:6],
)
print(holes[:8])
Path("records").mkdir(exist_ok=True)
with open("records/plane_projection.csv", "w", newline="", encoding="utf-8-sig") as out:
    wr = csv.writer(out)
    wr.writerow(
        ["Net", "XY_mm", "OwnVia_excluded_mm", "NoGND_projection_est_mm", "Uncovered_samples"]
    )
    wr.writerows(results)
