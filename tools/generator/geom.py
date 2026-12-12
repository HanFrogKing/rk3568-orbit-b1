from pathlib import Path
import sys, csv, math, json, re

proj = Path(__file__).resolve().parent
rows = list("ABCDEFGHJKLMNPRTUVWY") + ["A" + s for s in "ABCDEFGH"]
read = lambda k: list(csv.reader(next(proj.glob("*" + k + "*.csv")).open(encoding="utf-8-sig")))[1:]
raw = read("ddr71")
soctab = read("soc636")
pins = {n[7:]: (u, v, float(pl) * 0.0254) for n, u, v, w, pl, _ in raw}


def rc(p):
    return rows.index(re.match("[A-Z]+", p)[0]), int(re.search("[0-9]+", p)[0]) - 1


S = 0.65 / 2**0.5
Y = -7.3


def cpu(r, c):
    return (round((c - r) * S, 6), round((c + r) * S, 6))


def mem(r, c):
    return (round(1.3 + (r - 10.5) * 0.65, 6), round(Y - (c - 5.5) * 0.8, 6))


U = {k: cpu(*rc(k)) for k, *_ in soctab}
M = {
    rows[r] + str(c + 1): mem(r, c)
    for r in list(range(10)) + list(range(12, 22))
    for c in (0, 1, 2, 3, 4, 7, 8, 9, 10, 11)
}
if __name__ == "__main__":
    for n, (u, v, h) in sorted(
        pins.items(), key=lambda p: (p[0][-1], M[p[1][1]][0], M[p[1][1]][1])
    ):
        a, b = U[u]
        x, y = M[v]
        print(f"{n:10} {u:4} {a:6.2f},{b:5.2f}    {v:4} {x:6.2f},{y:6.2f}    {h:5.2f}")
