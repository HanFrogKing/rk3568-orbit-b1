import json, math
from collections import defaultdict

lines = defaultdict(list)
tr, vi = json.load(open("wide.json"))
for i, (n, l, x, y, X, Y, w) in enumerate(tr):
    a, b = X - x, Y - y
    d = math.hypot(a, b)
    a, b = (a / d, b / d) if a > 0 or a == 0 and b > 0 else (-a / d, -b / d)
    k = (n, l, round(a, 6), round(b, 6), round(x * b - y * a, 6))
    p, q = sorted([x * a + y * b, X * a + Y * b])
    for c, e, j in lines[k]:
        if min(q, e) - max(p, c) > 0.00001:
            print(round(min(q, e) - max(p, c), 4), tr[j], tr[i])
    lines[k].append((p, q, i))
