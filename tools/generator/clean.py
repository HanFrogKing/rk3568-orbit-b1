from pathlib import Path
from collections import defaultdict
import json, math

p = Path("wide.json")
tr, via = json.loads(p.read_text())
points = defaultdict(set)
clean = {}
count = 0


# Keep split points where another endpoint lands on a segment. De-duplicate same-net common trunks exactly in nm.
def nm(x, y):
    return (round(x * 1e6), round(y * 1e6))


for n, l, x, y, u, v, w in tr:
    points[n, l].update((nm(x, y), nm(u, v)))
for n, x, y, w, h in via:
    for l in [1, 3, 10, 12]:
        points[n, l].add(nm(x, y))
for t in tr:
    n, l, x, y, u, v, w = t
    a = nm(x, y)
    b = nm(u, v)
    i, j = a
    dx, dy = b[0] - i, b[1] - j
    pts = sorted(
        q
        for q in points[n, l]
        if min(i, b[0]) <= q[0] <= max(i, b[0])
        and min(j, b[1]) <= q[1] <= max(j, b[1])
        and dx * (q[1] - j) == dy * (q[0] - i)
    )
    assert len(pts) > 1
    for r, s in zip(pts, pts[1:]):
        k = n, l, r, s
        if k in clean:
            count += 1
            assert clean[k][-1] == w
            continue
        clean[k] = [n, l, *(x / 1e6 for x in r + s), w]
print(len(tr), len(clean), "common pieces", count)
p.write_text(json.dumps([list(clean.values()), via]))
