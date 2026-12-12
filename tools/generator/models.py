import os
from design import *
from PIL import Image, ImageDraw, ImageFont

models = Path("build/models")
models.mkdir(exist_ok=True, parents=True)


def n(z):
    return ("%.6f" % (z / 2.54)).rstrip("0").rstrip(".") or "0"


def emit(verts, faces, col):
    pts = ", ".join(" ".join(map(n, p)) for p in verts)
    ix = ", ".join(" ".join(map(str, v)) + " -1" for v in faces)
    codes.append(
        "Shape { appearance Appearance { material Material { diffuseColor "
        + col
        + " specularColor .12 .12 .12 shininess .28 } } geometry IndexedFaceSet { solid FALSE coord Coordinate { point [ "
        + pts
        + " ] } coordIndex [ "
        + ix
        + " ] } }"
    )


def rect(x, y, w, h, c):
    return [
        (x + u, y + v)
        for u, v in [
            (-w / 2 + c, -h / 2),
            (w / 2 - c, -h / 2),
            (w / 2, -h / 2 + c),
            (w / 2, h / 2 - c),
            (w / 2 - c, h / 2),
            (-w / 2 + c, h / 2),
            (-w / 2, h / 2 - c),
            (-w / 2, -h / 2 + c),
        ]
    ]


def obj(x, y, w, h, z0, z1, col, cut=0.03, bevel=0.006):
    mesh = []
    faces = [list(reversed(range(8)))]
    for idx, (qu, z) in enumerate([(bevel, z0), (0, z0 + bevel), (0, z1 - bevel), (bevel, z1)]):
        mesh.extend((u, v, z) for u, v in rect(x, y, w - 2 * qu, h - 2 * qu, cut))
        if idx:
            for j in range(8):
                i = 8 * (idx - 1)
                t = (j + 1) % 8
                faces.append([i + j, i + t, i + t + 8, i + j + 8])
    faces.append(list(range(24, 32)))
    emit(mesh, faces, col)


def mark(s, x, y, z, w, col):
    f = ImageFont.truetype(os.environ.get("ORBIT_FONT", "consolab.ttf"), 41)
    bb = f.getbbox(s)
    u, v = bb[2] - bb[0], bb[3] - bb[1]
    im = Image.new("L", (u, v))
    ImageDraw.Draw(im).text((-bb[0], -bb[1]), s, font=f, fill=255)
    sz = w / u
    mesh = []
    faces = []
    for j in range(v):
        run = -1
        for i in range(u + 1):
            ok = i < u and im.getpixel((i, j)) > 114
            if ok and run < 0:
                run = i
            if not ok and run >= 0:
                k = len(mesh)
                mesh.extend(
                    (x + (a - u / 2) * sz, y + (v / 2 - b) * sz, z)
                    for a, b in [(run, j + 1), (i, j + 1), (i, j), (run, j)]
                )
                faces.append([k, k + 1, k + 2, k + 3])
                run = -1
    emit(mesh, faces, col)


metal = ".64 .66 .68"
body = ".072 .081 .092"
blue = ".085 .114 .139"
ink = ".565 .60 .61"
light = ".34 .40 .41"
green = ".052 .185 .164"
for key in ["U1", "U2", "R04", "C04", "C02", "R02"]:
    codes = ["#VRML V2.0 utf8", "# Approximate envelope only. mm / 2.54 per WRL unit. ORBIT B1"]
    if key in ("U1", "U2"):
        cpu1 = key == "U1"
        w, h, z = (19, 19, 1.32) if cpu1 else (10, 14.5, 1.08)
        balls = U if cpu1 else M
        mesh = []
        faces = []
        for k in balls:
            r, c = rc(k)
            x, y = (
                ((c - 13.5) * 0.65, (13.5 - r) * 0.65)
                if cpu1
                else ((c - 5.5) * 0.8, (10.5 - r) * 0.65)
            )
            q = 0.18 if cpu1 else 0.205
            for it, (diam, t) in enumerate([(0.62, 0), (0.97, 0.075), (1, 0.145), (0.68, 0.253)]):
                j = len(mesh)
                mesh.extend(
                    (
                        x + math.cos(i * math.pi / 4) * q * diam,
                        y + math.sin(i * math.pi / 4) * q * diam,
                        t,
                    )
                    for i in range(8)
                )
                if it:
                    for a in range(8):
                        b = (a + 1) % 8
                        faces.append([j + a - 8, j + b - 8, j + b, j + a])
        emit(mesh, faces, metal)
        obj(0, 0, w, h, 0.246, 0.46, green, 0.125, 0.025)
        obj(0, 0, w - 0.17, h - 0.17, 0.455, z, body if cpu1 else blue, 0.19, 0.063)
        zz = z + 0.004
        emit(
            [
                (
                    -w / 2 + 0.91 + 0.26 * math.cos(i * 0.19634954),
                    h / 2 - 0.91 + 0.26 * math.sin(i * 0.19634954),
                    zz,
                )
                for i in range(32)
            ],
            [list(range(32))],
            ink,
        )
        if cpu1:
            mark("RK3568", 0, 1.42, zz, 9.7, ink)
            mark("FCBGA 636", 0, -1.35, zz, 6.6, light)
            mark("ORBIT / B1", 0, -2.65, zz, 5.4, light)
        else:
            mark("LPDDR4X", 0, 1.26, zz, 6.9, ink)
            mark("MT53E1G32", 0, -0.45, zz, 6.0, light)
            mark("32G / FW", 0, -1.57, zz, 4.9, light)
    else:
        ca = key.startswith("C")
        s = key.endswith("04")
        w, h, z, e = (
            (1, 0.5, 0.5 if ca else 0.34, 0.18) if s else (0.6, 0.3, 0.28 if ca else 0.225, 0.12)
        )
        obj(
            0,
            0,
            w - e * 1.8,
            h - 0.02,
            0.02,
            z - 0.015,
            ".58 .36 .18" if ca else ".11 .12 .13",
            0.022,
            0.016,
        )
        for sign in (-1, 1):
            obj(sign * (w - e) / 2, 0, e, h, 0.0, z, metal, 0.013, 0.012)
    (models / (key + ".wrl")).write_text("\n".join(codes), "ascii")


def dot(x, y, z, r=0.15):
    emit(
        [
            (x + r * math.cos(i * math.pi / 16), y + r * math.sin(i * math.pi / 16), z)
            for i in range(32)
        ],
        [list(range(32))],
        ink,
    )


for key in ["U3", "U4", "U5", "U6", "Y1", "Y2", "C0603", "C0805", "L2520", "L3030"]:
    codes = ["#VRML V2.0 utf8", "# ORBIT B1 : schematic envelope, not a vendor model"]
    if key in ("U3", "U6"):
        u = key == "U3"
        _, cx, cy, w, h, *_ = fp[key]
        z = 1.0 if u else 0.57
        e = 0.19 if u else 0.14
        for k, (_, x, y, a, b, *__) in pd.items():
            if k.startswith(key + "."):
                obj(x - cx, cy - y, a, b, 0, e, metal, a * 0.28, 0.02)
        obj(0, 0, w, h, e, e + 0.105, green if u else blue, 0.08, 0.02)
        obj(0, 0, w - 0.08, h - 0.08, e + 0.105, z, body, 0.09, 0.04)
        dot(-w * 0.417, h * 0.417, z + 0.006, 0.19 if u else 0.067)
        if u:
            mark("eMMC", 0, 1.07, z + 0.005, 5.1, ink)
            mark("32 GB", 0, -0.5, z + 0.006, 3.52, ink)
            mark("KLMBG2JETD", 0, -1.68, z + 0.006, 5.2, light)
        else:
            mark("CPU", 0, 0, z + 0.007, 0.88, ink)
    elif key == "U4":
        obj(0, 0, 6.94, 6.94, 0.05, 0.87, blue, 0.11, 0.03)
        dot(-2.9, 2.9, 0.878)
        mark("RK809", 0, 0.54, 0.876, 4.6, ink)
        mark("PMIC  /  5", 0, -0.71, 0.876, 4.3, light)
        for i in range(17):
            for s in [-1, 1]:
                obj(3.39 * s, (i - 8) * 0.35, 0.29, 0.165, 0, 0.17, metal)
                obj((i - 8) * 0.35, 3.39 * s, 0.165, 0.29, 0, 0.17, metal)
    elif key == "U5":
        for x, y in [(-1, -0.95), (-1, 0), (-1, 0.95), (1, 0.95), (1, -0.95)]:
            obj(x, y, 0.75, 0.35, 0, 0.24, metal)
        obj(0, 0, 1.62, 2.9, 0.11, 1.11, body, 0.055, 0.065)
        dot(-0.49, 1.13, 1.118, 0.099)
    elif key.startswith("Y"):
        h = 2.50 if key == "Y1" else 1.5
        obj(0, 0, 3.2, h, 0.02, 0.36, body, 0.17, 0.03)
        obj(0, 0, 3.1, h - 0.1, 0.36, 0.65, metal, 0.2, 0.03)
        obj(0, 0, 2.82, h - 0.38, 0.644, 0.71, ".44 .49 .53", 0.19, 0.018)
        mark("24.0" if key == "Y1" else "32K", 0, 0, 0.715, 1.83, body)
    elif key.startswith("C"):
        w, h, z, e = (1.6, 0.8, 0.82, 0.3) if key == "C0603" else (2, 1.25, 1.14, 0.34)
        obj(0, 0, w - e * 1.8, h - 0.02, 0.02, z - 0.015, ".59 .37 .20", 0.04, 0.028)
        for sign in (-1, 1):
            obj(sign * (w - e) / 2, 0, e, h, 0.0, z, metal, 0.035, 0.022)
    else:
        small = key == "L2520"
        w, h, z = (2.5, 2, 1.16) if small else (3, 3, 1.34)
        for sign in (-1, 1):
            obj(sign * (w - 0.57) / 2, 0, 0.63, h - 0.15, 0, 0.36, metal)
        obj(0, 0, w, h, 0.09, z, ".185 .20 .208", 0.144, 0.055)
        mark("R47" if small else "3030", 0, 0, z + 0.005, 1.58, ".46 .47 .48")
    (models / (key + ".wrl")).write_text("\n".join(codes), "ascii")
