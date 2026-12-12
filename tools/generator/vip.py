from design import *
from pathlib import Path
import json, csv

d = json.load(open("readback.json"))
p = Path("records")
m = 0
rows = []
netvia = Counter()
for n, x, y, w, h in d["via"]:
    klist = []
    for k in allnets[n]:
        _, u, v, a, b, l, roundpad, _ = pd[k]
        dx = abs(x - u)
        dy = abs(y - v)
        rad = 0.14 * min(a, b)
        hit = (
            math.hypot(dx, dy) <= a / 2
            if roundpad
            else math.hypot(max(dx - a / 2 + rad, 0), max(dy - b / 2 + rad, 0)) <= rad
        )
        if hit:
            klist.append(k)
    if klist:
        m += 1
        netvia[n] += 1
    rows.append([n, round(x + 28, 6), round(y + 18, 6), w, h, " / ".join(klist)])
print("via center on pads:", m, "out of", len(rows), "GND", netvia["GND"])
print(
    "Count by ref: ", Counter(i.split(".")[0][0] for r in rows if r[-1] for i in r[-1].split(" / "))
)
with (p / "via_in_pad.csv").open("w", newline="", encoding="utf-8-sig") as f:
    wr = csv.writer(f)
    wr.writerow(
        [
            "Net",
            "X_from_left_mm",
            "Y_from_top_mm",
            "Diameter_mm",
            "Drill_mm",
            "Center_inside_SMD_land",
        ]
    )
    wr.writerows(rows)
print(
    "Plane projection",
    sum(
        float(r[1])
        for r in list(csv.reader((p / "plane_projection.csv").open(encoding="utf-8-sig")))[1:]
    ),
)
print("rotated capacitors", [(r, fp[r][7]) for r in ("C22", "C24")])
print("kicad build", d["version"])
print("A1", old.get("sha256"))
