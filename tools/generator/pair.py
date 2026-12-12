from design import *
import itertools

tr = []
vv = []
nets = []


def route(n, start, ly, a, b, split):
    # start arrays, split index: initial/last via. B.Cu at land.
    end = tuple(pd[allnets[n][-1]][1:3])
    dest = (end[0], 33.24)
    sx, sy = start[-1]
    path = start + [
        (sx, a),
        (b, a + abs(b - sx)),
        (b, 32.1),
        (dest[0], 32.1 + abs(dest[0] - b)),
        dest,
        end,
    ]
    nets.append(n)
    for i, (p, q) in enumerate(zip(path, path[1:])):
        if math.dist(p, q) < 0.0001:
            continue
        tr.append([n, 1 if i < split else 12 if i == len(path) - 2 else ly, *p, *q, 0.09])
    for p in (start[split], dest):
        vv.append([n, *p, 0.25, 0.12])
    print(n, sum(math.dist(p, q) for p, q in zip(path, path[1:])), start)


for i, (L, R) in enumerate(
    [("CK_P", "CK_N"), ("D0_N", "D0_P"), ("D1_N", "D1_P"), ("D2_N", "D2_P"), ("DM", "DP")]
):
    usb = i == 4
    pre = "USB_" if usb else "HDMI_"
    left, right = pre + L, pre + R
    ly = 3 if i % 2 == 0 else 10
    centre = [-7.25, -6.22, -5.19, -4.16, 9.25][i]
    end = (pd[allnets[left][-1]][1] + pd[allnets[right][-1]][1]) / 2
    for j, n in enumerate((left, right)):
        k = 1 if j else -1
        x, y = pd[allnets[n][0]][1:3]
        a = centre + k * 0.18
        b = end + k * 0.18
        sign = 1 if usb else -1
        dx = abs(a - x)
        u = 24.28 if not usb else 23.6
        if j == 0:
            h = 1.37 if usb else 0.85
            f = 0.54 if not usb else 0.67
            g = max(0, dx - h - f)
            path = [
                (x, y),
                (x + sign * f, y + f),
                (x + sign * (f + h), y + f),
                (a, y + f + g),
                (a, u),
            ]
            split = 4
        else:
            path = [(x, y), (a, y + dx), (a, u)]
            split = 0
        route(n, path, ly, 24.92 if not usb else 24.05, b, split)
json.dump([nets, tr, vv], open("pre.json", "w"))
