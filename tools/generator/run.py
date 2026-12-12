from design import *
import subprocess, itertools, time

D = math.dist
ids = {n: i + 1 for i, n in enumerate(sorted(allnets))}
Path("ids.json").write_text(json.dumps(ids, indent=1))
fixed = set()
fixtr = []
fixvi = []
if Path("pre.json").exists():
    fixed, fixtr, fixvi = json.load(open("pre.json"))
    fixed = set(fixed)
commands = []
tasks = []


def out(*a):
    commands.append(" ".join(map(str, a)))


for k, (n, x, y, w, h, l, c, f) in pd.items():
    m = ids.get(n, -1)
    j = layers.index(l)
    if c:
        out("O", 1, m, j, x, y, x, y, w / 2, 0)
    else:
        out("O", 2, m, j, x - w / 2, y - h / 2, x + w / 2, y + h / 2, 0, 0)
for x, y in holes:
    out("O", 4, -1, 0, x, y, x, y, 1.64, 0)
# PMIC exposed pad: 3x3 matrix of copper-filled vias
for i, j in itertools.product([-1.6, 0, 1.6], repeat=2):
    x, y = round(mx + i, 4), round(my + j, 4)
    if all(
        math.hypot(max(0, abs(X - x) - w / 2), max(0, abs(Y - y) - h / 2)) > 0.28
        for n, X, Y, w, h, l, *_ in pd.values()
        if l == 12
    ):
        fixvi.append([G, x, y, 0.30, 0.15])
for n, x, y, w, h in basevia + fixvi:
    out("O", 3, ids[n], 0, x, y, x, y, w / 2, 0)
for n, l, x, y, u, v, w in basetr + fixtr:
    out("O", 0, ids[n], layers.index(l), x, y, u, v, w / 2, 0.135 if n in pins or n in fixed else 0)


def task(n, a, b, pg=False):
    x, y = pd[a][1:3]
    u, v = pd[b][1:3]
    l = layers.index(pd[a][5])
    j = layers.index(pd[b][5])
    dist = D((x, y), (u, v))
    margin = 0.01
    bar = 425
    turn = 29
    dr = 0
    if pg:
        pri = 13 if a.startswith("U1.") else 15
        dr = int(a.startswith(("U3.", "U6.")))
        bar = 0
        turn = 11
        if a.startswith("U4."):
            pri = 8
        if a.startswith("J"):
            pri = 7
    elif n.startswith("SW_"):
        pri = 0
        margin = 0.22
        bar = 2000
    elif n.startswith(("XI", "XO", "XTAL")):
        pri = 1
        margin = 0.11
        bar = 1100
    elif n.startswith(("HDMI_D", "HDMI_CK", "USB_D")):
        pri = 2
        margin = 0.135
        bar = 500
    elif n.startswith("EMMC_"):
        pri = 4 if n in ["EMMC_CLK", "EMMC_CLK_SRC", "EMMC_DS_SRC", "EMMC_DS", "EMMC_VDDI"] else 5
        margin = 0.091
        bar = 350
        turn = 40
    elif dist < 4 or a.startswith("U4.") and dist < 7:
        pri = 9
        margin = 0.045
    elif n.startswith("FB_") or n == "CPU_FB":
        pri = 12
        margin = 0.04
    elif n in (PM, AP, AI, AV, AC, SD, IMG, IM9, "CPU_SENSE"):
        pri = 18
        margin = 0.05
        bar = 390
    elif n.startswith(("SD_", "ETH_")):
        pri = 21
        margin = 0.07
    elif n.startswith("I2S"):
        pri = 22
        margin = 0.04
    else:
        pri = 25
    label = n + "@" + a + "@" + b
    tasks.append((pri, dist, label, ids[n], l, x, y, j, u, v, int(pg), bar, turn, margin, dr, pri))


for n, ks in allnets.items():
    if n in fixed:
        continue
    if n in planes:
        for k in ks:
            if k not in oldwired and k != "U4.69":
                task(n, k, k, True)
        continue
    if all(k in oldwired for k in ks):
        continue
    left = ks[1:]
    done = [ks[0]]
    while left:
        dd, a, b = min(
            (D(pd[a][1:3], pd[b][1:3]) + (0.65 if pd[a][5] != pd[b][5] else 0), a, b)
            for a in done
            for b in left
        )
        left.remove(b)
        done.append(b)
        task(n, a, b)
if __name__ == "__main__":
    pr = json.load(open("order.json")) if Path("order.json").exists() else {}
    for t in sorted(tasks, key=lambda a: (pr.get(a[2], a[0]), a[1], a[2])):
        out("N", *t[2:])
    Path("mesh.in").write_text("\n".join(commands) + "\n")
    print(Counter(t[0] for t in tasks))
    a = time.time()
    p = subprocess.run(
        ["./mesh.exe"], input=Path("mesh.in").read_bytes(), capture_output=True, check=True
    )
    Path("route.txt").write_bytes(p.stdout)
    Path("fail.txt").write_bytes(p.stderr)
    print("took", time.time() - a, "routes", len(p.stdout.splitlines()), "/", len(tasks))
    print(p.stderr.decode()[:1800])
    Path("fixed.json").write_text(json.dumps([fixtr, fixvi]))
