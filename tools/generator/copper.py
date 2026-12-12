from design import *
from math import dist

ft, fv = json.load(open("fixed.json"))
tr = list(basetr) + ft
vi = list(basevia) + fv
tv = {tuple(x[1:3]) for x in vi}
tracks = {}
pg = defaultdict(list)
for line in Path("route.txt").read_text().splitlines():
    k, *path = line.split()
    n, a, b = k.split("@")
    ps = []
    for word in path:
        l, x, y = map(int, word.split(","))
        ps.append((layers[l], x / 20, y / 20))
    tracks[k] = ps
    for (l, x, y), (L, X, Y) in zip(ps, ps[1:]):
        if l != L:
            if (x, y) not in tv:
                vi.append([n, x, y, 0.25, 0.12])
                tv.add((x, y))
            if a == b:
                pg[n].append((x, y, a))
        else:
            tr.append([n, l, x, y, X, Y, 0.09])
if __name__ == "__main__":
    for n in (CPU, GPU, LO, NPU, IO, VA, V2, VQ):
        print(n, sorted(pg[n]))
    for k, p in tracks.items():
        if k.startswith("EMMC"):
            print(
                k,
                round(sum(dist(q[1:], r[1:]) for q, r in zip(p, p[1:])), 2),
                sum(q[0] != r[0] for q, r in zip(p, p[1:])),
            )
    print(len(vi), len(tr))
    print(
        "max via",
        sorted(
            [(sum(q[0] != r[0] for q, r in zip(p, p[1:])), k) for k, p in tracks.items()],
            reverse=True,
        )[:8],
    )
