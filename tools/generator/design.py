from geom import *
from collections import defaultdict, Counter

old = json.load(open("a1.json", encoding="utf8"))
G = "GND"
VI = "VIN_3V3"
V1 = "DDR_VDD1_1V8"
V2 = "DDR_VDD2_1V1"
VQ = "DDR_VDDQ_0V6"
VA = "VDDA_0V9"
IO = "VCC_3V3"
LO = "VDD_LOGIC"
GPU = "VDD_GPU"
NPU = "VDD_NPU"
CPU = "VDD_CPU"
PM = "VCC3V3_PMU"
AV = "VCCA_1V8"
AP = "PMU_AVDD_0V9"
AI = "PMU_AVDD_1V8"
SD = "VCC_SDIO"
AC = "VCCIO_1"
IMG = "VCC_IMG_1V8"
IM9 = "VCC_IMG_0V9"
planes = {G: 2, V2: 4, LO: 4, V1: 5, VI: 6, CPU: 7, GPU: 7, IO: 8, NPU: 8, VA: 9, VQ: 9}
layers = [1, 3, 10, 12]
fp = {}
pd = {}
oldwired = set()
holes = [(-25, -15), (25, -15), (-25, 33), (25, 33)]


# Each footprint is top-projected; dimensions in mm. Positive y points down.
def part(r, name, x, y, w, h, typ, side=1, ang=0):
    assert r not in fp, r
    fp[r] = [name, x, y, w, h, typ, side, ang]


def pad(r, key, x, y, w, h, n="", circ=False, func=""):
    k = r + "." + str(key)
    assert k not in pd, k
    pd[k] = [n, round(x, 6), round(y, 6), w, h, fp[r][6], int(circ), func or n or "NC"]
    return k


def join(k, n):
    if "." not in k:
        k = "U1." + k
    assert not pd[k][0] or pd[k][0] == n, (k, n, pd[k])
    pd[k][0] = n


for r, (val, x, y, l, aa) in old["fp"].items():
    w, h, t = (
        (19, 19, "BGA636")
        if r == "U1"
        else (
            (14.5, 10, "FBGA200")
            if r == "U2"
            else (0.8, 0.3, "0201") if l == 8 else (1.5, 0.54, "0402")
        )
    )
    part(r, val, x, y, w, h, t, 12 if l == 8 else 1, aa)
for n, r, k, x, y, w, h, l, s in old["pad"]:
    p = pad(r, k, x, y, w, h, n, r[0] == "U", s)
    if n:
        oldwired.add(p)
basevia = [v for v in old["via"] if not (abs(v[1]) == 14.45 or v[2] in (26.95, -14.0))]
basetr = [[n, {1: 1, 3: 3, 6: 10, 8: 12}[l], x, y, X, Y, w] for n, l, x, y, X, Y, w in old["seg"]]
for k, n, *_ in soctab:
    if n.startswith("AVSS_") or n in ("SYSPLL_AVSS", "PMUPLL_AVSS", "TVSS"):
        join(k, G)
    elif n.startswith(("VDD_LOGIC_", "VDD_CPU_", "VDD_GPU_", "VDD_NPU_")):
        join(k, "CPU_SENSE" if n == "VDD_CPU_COM" else n.rsplit("_", 1)[0])
    elif "AVDD_0V9" in n:
        join(k, AP if n.startswith("PMU") else IM9 if n.startswith("MIPI") else VA)
    elif "AVDD_1V8" in n:
        join(k, AI if n.startswith("PMU") else IMG if n.startswith("MIPI") else AV)
    elif "AVDD_3V3" in n:
        join(k, IO)
    elif n.startswith("VCCIO"):
        join(k, [None, AC, V1, SD, V1, IO, V1, IO][int(n[5])])
    elif n.startswith("PMUIO"):
        join(k, PM)
for k, n in {
    "H20": AV,
    "V19": AP,
    "AF24": "I2C0_SCL",
    "AB21": "I2C0_SDA",
    "AA22": "PMIC_INT_N",
    "AH27": "RESET_N",
    "AG26": "TSADC_SHUT",
    "AG28": "PMIC_SLEEP",
    "AG25": "FLASH_SEL",
    "H28": "SD_CLK_SRC",
    "AF27": "XO24",
    "AF28": "XI24",
    "U19": "PCIE_REF",
    "AA18": "HDMI_EXT",
    "B27": "RECOVERY",
    "Y22": "SD_DET_N",
}.items():
    join(k, n)
count = {"R": 3, "C": 24, "L": 0}


def sm(c, v, x, y, n, m, sz="0402", a=0, side=1):
    count[c] += 1
    r = c + str(count[c])
    w, h, p = {
        "0201": (0.30, 0.30, 0.50),
        "0402": (0.50, 0.54, 1.0),
        "0603": (0.8, 0.9, 1.5),
        "0805": (0.95, 1.3, 1.95),
        "2520": (0.96, 1.95, 1.95),
        "3030": (1.1, 2.75, 2.25),
        "4020": (1.3, 3.7, 2.98),
    }[sz]
    dx, dy = round(math.cos(math.radians(a))), round(math.sin(math.radians(a)))
    w, h = (h, w) if dy else (w, h)
    part(r, v, x, y, w + abs(dx) * p, h + abs(dy) * p, sz, side, -a)
    for i, N, s in [(1, n, -1), (2, m, 1)]:
        pad(r, i, x + s * dx * p / 2, y + s * dy * p / 2, w, h, N)
    return r


def C(n, x, y, v="100n", sz="0402", a=0, side=1):
    return sm("C", v, x, y, n, G, sz, a, side)


def R(n, m, x, y, v="10k", a=0, side=1, sz="0402"):
    return sm("R", v, x, y, n, m, sz, a, side)


def L(n, m, x, y, v="470nH", a=0, sz="2520"):
    return sm("L", v, x, y, n, m, sz, a)


# 153-ball, top view, 0.5 pitch, physical 11.5 x 13
ex, ey = 19.8, 9.5
part("U3", "KLMBG2JETD-B041", ex, ey, 11.5, 13, "FBGA153")
em = {}
for i, (u, k) in enumerate(
    zip("A24 C21 B24 D21 A25 E21 E22 B25".split(), "A3 A4 A5 B2 B3 B4 B5 B6".split())
):
    em[k] = "EMMC_D" + str(i)
    join(u, em[k])
for u, k, n, s in [
    ("B22", "M5", "CMD", "CMD"),
    ("F20", "K5", "RST_N", "RST_N"),
    ("A23", "M6", "CLK_SRC", "CLK"),
    ("A26", "H5", "DS", "DS_SRC"),
]:
    em[k] = "EMMC_" + s
    join(u, "EMMC_" + n)
for seq, n in [
    ("C6 M4 N4 P3 P5", V1),
    ("E6 F5 J10 K9", IO),
    ("J5 A6 C4 E7 G5 H10 K8 N2 N5 P4 P6", G),
    ("C2", "EMMC_VDDI"),
]:
    for k in seq.split():
        em[k] = n
for i, ch in enumerate("ABCDEFGHJKLMNP"):
    for j in range(1, 15):
        if (
            i == 3
            and 5 <= j <= 11
            or i == 10
            and 4 <= j <= 11
            or i in [4, 9]
            and j in (4, 11)
            or 5 <= i <= 8
            and j in (4, 6, 7, 8, 9, 11)
        ):
            continue
        k = ch + str(j)
        pad("U3", k, ex + (j - 7.5) * 0.5, ey + (i - 6.5) * 0.5, 0.24, 0.24, em.get(k, ""), True)
assert sum(k.startswith("U3.") for k in pd) == 153
R("EMMC_CLK_SRC", "EMMC_CLK", 12.7, 8.0, "22R")
R("EMMC_DS", "EMMC_DS_SRC", 16.6, 9.55, "0R", 0, 12)
for n, x, y in [
    ("EMMC_D0", 17.8, 4.9),
    ("EMMC_CMD", 19.3, 14.1),
    ("EMMC_RST_N", 16.9, 14.1),
    ("EMMC_DS", 14.8, 14.33),
]:
    R(n, V1 if n != "EMMC_DS" else G, x, y, "10k" if n != "EMMC_DS" else "47k", 0, 12)
C("EMMC_VDDI", 15.7, 7.3, "1u", side=12)
for n, x, y, v in [
    (V1, 20.4, 5.1, "100n"),
    (V1, 16.9, 15.3, "1u"),
    (V1, 19.3, 15.3, "100n"),
    (V1, 15.1, 15.63, "4u7"),
    (IO, 21.7, 9.1, "1u"),
    (IO, 21.7, 10.3, "100n"),
    (IO, 21.7, 11.5, "4u7"),
    (IO, 19.4, 8.3, "100n"),
    (V1, 5.2, 10.1, "100n"),
]:
    C(n, x, y, v, side=12)
C(IO, 23.7, 17.1, "10u", "0603")
C(V1, 20.6, 17.1, "4u7", "0603")
C("RECOVERY", 14.75, 13.3, "1n", side=12)
R("RECOVERY", AV, 15, 11.1, side=12)
# RK809-5 QFN 68, top view rotated 180°; EP is pin 69.
mx, my = -21.05, 11.3
part("U4", "RK809-5", mx, my, 7, 7, "QFN68", 1, 180)
pmfun = "SCL SDA LDO7 VCC7 LDO8 LDO9 INT FB2 SW2 VCC2 VCC1 SW1 FB1 LRCLK BCLK MCLK SDI SDO PDMCLK LDO3 LDO2 VCC5 LDO1 VCC3 SW3 VBUCK3 FB3 LDO4 LDO5 VCC6 LDO6 SPKP VCC_SPK_HP SPKN VCC_CPVSS CPN CPP VCC_CPVDD HPL HP_SNS HPR MIC1N MIC1P VCC_1P8A VCC_RTC VREF GNDREF VCC_1P8D SLEEP XIN XOUT PWRON SW5 VCC9 SWOUT1 BATDIV VCC8 SWOUT2 FB5 EXT_EN VDC SNSP SNSN FB4 SW4 VCC4 RESETB CLK32K EP".split()
pmnets = [
    "SCL_809",
    "SDA_809",
    AV,
    VI,
    AI,
    IMG,
    "PMIC_INT_N",
    "FB_GPU",
    "SW_GPU",
    VI,
    VI,
    "SW_LOGIC",
    "FB_LOGIC",
    G,
    G,
    G,
    G,
    "",
    G,
    AP,
    VA,
    VI,
    IM9,
    VI,
    "SW_DDR",
    V2,
    "FB_DDR",
    AC,
    SD,
    VI,
    PM,
    "",
    VI,
    "",
    "",
    "",
    "",
    "",
    "",
    G,
    "",
    "",
    "",
    "PM_A",
    VI,
    "PM_REF",
    G,
    "PM_D",
    "PMIC_SLEEP",
    "XI32",
    "XO32",
    "PWR_KEY_N",
    "SW_IO",
    VI,
    IO,
    G,
    VI,
    "SD_CARD_3V3",
    V1,
    "",
    "VDC_809",
    G,
    G,
    "FB_NPU",
    "SW_NPU",
    VI,
    "RESET_N",
    "RTC_32K",
    G,
]
assert len(pmnets) == 69
for k, (fn, n) in enumerate(zip(pmfun, pmnets)):
    u = (k % 17 - 8) * 0.35
    a = k // 17
    dx, dy = [(3.43, -u), (-u, -3.43), (-3.43, u), (u, 3.43), (0, 0)][a]
    w, h = (5.30, 5.30) if a == 4 else (0.62, 0.18) if a % 2 == 0 else (0.18, 0.62)
    pad("U4", k + 1, mx + dx, my + dy, w, h, n, False, fn)
L("SW_LOGIC", LO, -15.25, 9.45)
L("SW_GPU", GPU, -15.25, 12.2)
L("SW_DDR", V2, -20.69, 5.64, a=-90)
L("SW_NPU", NPU, -19.06, 16.87, a=90)
L("SW_IO", V1, -23.5, 16.87, a=90)
for n, m, x, y, a, v in [
    ("FB_LOGIC", LO, -15.18, 8.0, 0, "100R"),
    ("FB_GPU", GPU, -15.28, 13.72, 0, "100R"),
    ("FB_NPU", NPU, -16.95, 16.65, 90, "100R"),
    ("FB_DDR", V2, -22.24, 6.22, -90, "47k"),
    ("FB_DDR", G, -23.32, 6.22, -90, "120k"),
    ("SCL_809", "I2C0_SCL", -15.1, 14.78, 0, "22R"),
    ("SDA_809", "I2C0_SDA", -15.1, 15.88, 0, "22R"),
    ("VDC_809", VI, -20.71, 16.6, 90, "30k"),
    ("VDC_809", G, -21.76, 16.6, 90, "11k"),
]:
    R(n, m, x, y, v, a)
for n, x, y, a in [
    (VI, -15.35, 10.95, 0),
    (VI, -18.35, 6.25, -90),
    (VI, -17.42, 18.15, 0),
    (VI, -25.32, 17.75, 90),
    (VI, -21.7, 18.15, 0),
    (VI, -22.6, 8.9, 0),
    (VI, -18.2, 11, 0),
    (VI, -21.4, 13.5, 0),
]:
    C(n, x, y, "10u", "0603", a, 12 if 8 < y < 14 or y >= 16 and x > -22 else 1)
for n, x, y in [
    (V2, -20.69, 3.54),
    (V2, -20.69, 2.10),
    (NPU, -19.05, 19.13),
    (NPU, -19.05, 20.55),
    (V1, -23.25, 19.13),
    (V1, -23.25, 20.55),
    (GPU, -14.75, 17.63),
    (GPU, -14.75, 19.05),
    (LO, -14.95, 6.68),
    (LO, -14.95, 5.3),
]:
    C(n, x, y, "22u", "0603")
for n, x, y, a in [
    (AV, -16.9, 15.25, 0),
    (AI, -16.95, 13.95, 0),
    (IMG, -17, 12.7, 0),
    (AP, -17.3, 7.25, -90),
    (VA, -16.27, 6.25, -90),
    (IM9, -17.48, 4.63, 0),
    (AC, -24.42, 6.20, -90),
    (SD, -25.49, 6.2, -90),
    (PM, -23.15, 4.65, 0),
    ("SD_CARD_3V3", -21.5, 15.25, 0),
    ("PM_A", -25.99, 11.6, 180),
    ("PM_D", -25.99, 12.62, 180),
    ("PM_REF", -25.99, 10.58, 180),
    (VI, -25.99, 9.56, 180),
    ("VDC_809", -19.3, 15.6, 0),
    ("PWR_KEY_N", -24, 14.9, 0),
]:
    C(
        n,
        x,
        y,
        "1u" if n not in ("VDC_809", "PWR_KEY_N") else "100n",
        "0402",
        a,
        12 if (x >= -17.5 and y > 5) or n in ["SD_CARD_3V3", "VDC_809", "PWR_KEY_N"] else 1,
    )
part("Y2", "32.768kHz", -25.78, 14.62, 1.5, 3.2, "XTAL3215", 1, -90)
pad("Y2", 1, -25.78, 13.46, 1.28, 0.84, "XI32")
pad("Y2", 2, -25.78, 15.78, 1.28, 0.84, "XO32")
C("XI32", -27.03, 13.51, "22p", "0201", -90)
C("XO32", -27.03, 15.7, "22p", "0201", 90)
# DDR I/O regulator at top left; CPU buck at upper right.
part("U5", "SY8089AAC", -16.65, -7.3, 2.95, 2.95, "SOT23-5")
for i, (x, y, n) in enumerate(
    [(-1.2, -0.95, "VQ_EN"), (-1.2, 0, G), (-1.2, 0.95, "SW_VQ"), (1.2, 0.95, VI), (1.2, -0.95, VQ)]
):
    pad("U5", i + 1, -16.65 + x, -7.3 + y, 0.95, 0.62, n)
L("SW_VQ", VQ, -18.1, -3.62, "2u2", 0, "3030")
R("VQ_EN", PM, -19.6, -8.4, "100k", 180)
C("VQ_EN", -19.6, -7.3, "100n", a=180)
C(VI, -13.76, -6.32, "10u", "0603", -90)
C(VQ, -14.7, -3.9, "22u", "0603")
C(VQ, -14.7, -2.47, "10u", "0603")
C(VQ, -14, -8.5, "100n")
C(VI, -16.65, -10, "10u", "0603")
part("U6", "TCS4525_WT", 16.1, -6.5, 1.6, 2.0, "WLCSP20")
tcsn = [
    "PMIC_SLEEP",
    "CPU_EN",
    "I2C0_SCL",
    "CPU_FB",
    "I2C0_SDA",
    G,
    G,
    G,
    G,
    G,
    G,
    G,
    VI,
    VI,
    "SW_CPU",
    "SW_CPU",
    VI,
    VI,
    "SW_CPU",
    "SW_CPU",
]
for z, n in enumerate(tcsn):
    pad(
        "U6",
        "ABCDE"[z // 4] + str(1 + z % 4),
        15.5 + 0.4 * (z % 4),
        -7.3 + 0.4 * (z // 4),
        0.2,
        0.2,
        n,
        True,
        "VSEL EN SCL FB SDA GND PG GND GND GND GND GND AVIN PVIN SW SW PVIN PVIN SW SW".split()[z],
    )
L("SW_CPU", CPU, 16.6, -3.42, "240nH", 90, "3030")
R("CPU_EN", PM, 14.8, -8.47, "51k", 180)
R("CPU_FB", "CPU_SENSE", 17.85, -8.42, "100R")
C(VI, 13.68, -5.2, "22u", "0805", -90)
C(VI, 11.82, -5.2, "22u", "0805", -90)
C(VI, 13.6, -7.4, "100n")
C(CPU, 16.6, -1.25, "1u")
for x in [12.63, 15.08, 17.91, 20.74]:
    C(CPU, x, 0.45, "22u", "0603", 0)
# Controller oscillator, straps, analogue filters, logic and supply bypass arrays.
part("Y1", "24 MHz", 1.65, 27.32, 3.2, 2.5, "XTAL3225")
for i, (dx, dy, n) in enumerate(
    [(-1, 0.78, "XTAL_DRV"), (1, 0.78, G), (1, -0.78, "XI24"), (-1, -0.78, G)]
):
    pad("Y1", i + 1, 1.65 + dx, 27.32 + dy, 1.14, 0.94, n)
R("XO24", "XTAL_DRV", -0.84, 26.8, "22R", 90)
R("XO24", "XI24", 2.25, 25.40, "1M")
C("XTAL_DRV", -0.95, 28.5, "18p", a=180)
C("XI24", 4.4, 26.55, "18p")
R("FLASH_SEL", PM, -2.7, 25.42)
R("TSADC_SHUT", "RESET_N", -3.03, 26.75, "0R")
R("RESET_N", PM, -3.03, 27.95)
C("RESET_N", -3.03, 29.15, "100n")
R("PMIC_INT_N", PM, -8.92, 23.9)
R("RTC_32K", PM, -10.9, 23.9)
R("I2C0_SDA", PM, -11.8, 19.7, "2k2")
R("I2C0_SCL", PM, -11.8, 20.85, "2k2")
R("HDMI_EXT", G, -2.5, 17.45, "1k62", 180, 12)
R("PCIE_REF", G, 2.6, 16.4, "200R", 0, 12)
R("SD_CMD", SD, 14.9, 19.46)
R("SD_DET_N", PM, 14.9, 20.56)
for i, n in enumerate([LO, GPU, LO, LO, CPU, CPU, NPU, NPU, GPU, LO, CPU, CPU, NPU, GPU, LO, CPU]):
    x, y = [
        (-3.9, 10.25),
        (-4, 11.55),
        (-1.58, 10.86),
        (0.14, 11.45),
        (2.12, 11.39),
        (4.1, 11.39),
        (4.4, 13.5),
        (3, 14.54),
        (-3.96, 12.7),
        (0.12, 13.27),
        (2.1, 12.62),
        (4.16, 12.52),
        (1.05, 14.65),
        (-2.1, 12.93),
        (-1.91, 11.91),
        (4.42, 14.76),
    ][i]
    C(n, x, y, "1u" if i % 3 == 0 else "100n", "0201", 0, 12)
for i, (n, x, y) in enumerate(
    [
        (VA, -4.2, 14.45),
        (AV, -4.65, 15.43),
        (IM9, -5, 16.65),
        (IMG, -5.12, 17.71),
        (AP, 0.1, 16.7),
        (AI, 0.25, 17.83),
        (PM, 2.4, 18.07),
        (IO, -6.59, 12.1),
        (V1, -6.59, 10.91),
        (AV, 6.25, 12.2),
        (AC, 7, 11.15),
        (SD, 6.47, 14.5),
        (V1, 6.3, 13.36),
        (IO, 6.13, 15.66),
        (VA, 4.38, 15.9),
        (AV, 4.55, 17.04),
        (IO, -6.8, 14.21),
        (V1, -6.68, 13.16),
        (PM, 2.55, 19.26),
        (VA, -2.06, 15.57),
        (AV, -2.06, 14.43),
        (VA, -1.95, 16.48),
    ]
):
    C(n, x, y, "100n", "0402", 0, 12)
for i, n in enumerate([LO, LO, LO, GPU, GPU, CPU, CPU, CPU, NPU, NPU, PM, IO, AV, VA, V1, V1]):
    j = i % 8
    (
        C(
            n,
            -10.55 + 3 * j,
            8.2 if j in (0, 7) else (19.2 if i in [2, 3] else 20.6),
            "4u7",
            "0603",
            0,
            12,
        )
        if i < 8
        else C(n, -10.55 + 3 * j, 22.6, "4u7", "0603", 0, 12)
    )
# 100 solder lands: 32 + 32 + 36, top-projected numbering.
js = {}
bank = {}


def conn(r, names):
    names = names.split()
    assert len(names) == (36 if r == "J3" else 32), (r, len(names))
    side = r != "J3"
    x = -26.65 if r == "J1" else 26.65 if r == "J2" else 0
    y = 9.25 if side else 34.55
    part(
        r,
        "LGA-" + str(len(names)),
        x,
        y,
        1.55 if side else 42.65,
        39.6 if side else 1.55,
        "LGA",
        12,
    )
    for i, k in enumerate(names):
        if ":" in k:
            t, n = k.split(":")
            join(t, n)
            bank[n] = t
        else:
            n = {"g": G, "in": VI, "io": IO, "18": V1}.get(k, k)
        u = x if side else round((i - 17.5) * 1.2, 5)
        v = round(y + (i - 15.5) * 1.25, 5) if side else y
        s = pad(r, i + 1, u, v, 1.55 if side else 0.66, 0.68 if side else 1.55, n)
        js[s] = n


conn(
    "J1",
    "g in in in g V1:SPI3_CLK V4:SPI3_MOSI V7:SPI3_MISO W2:SPI3_CS0 g AC2:ETH_MDIO AC3:ETH_MDC AD2:ETH_MCLK AD4:ETH_TXEN AE2:ETH_TX0 AE3:ETH_TX1 AE5:ETH_TX2 AG4:ETH_TX3 AG3:ETH_TXC g AF1:ETH_RXDV AG1:ETH_RX0 AF2:ETH_RX1 AF4:ETH_RX2 AH3:ETH_RX3 AH2:ETH_RXC g AG7:HDMI_SDA AG8:HDMI_SCL AH6:HDMI_CEC AB18:HDMI_HPD g",
)
conn(
    "J2",
    "g in in in g 18 C20:UART4_TX F18:UART4_RX A19:I2S_MCLK B19:I2S_SCLK A20:I2S_LRCK B20:I2S_DOUT B21:I2S_DIN g E18:CAN1_TX D18:CAN1_RX D26:CAN2_RX E25:CAN2_TX C26:ADC1 RECOVERY g J25:SD_D0 J24:SD_D1 H26:SD_D2 J23:SD_D3 H27:SD_CMD SD_CLK SD_DET_N SD_CARD_3V3 AF25:SD_PWR_EN io g",
)
conn(
    "J3",
    "g PWR_KEY_N RESET_N RTC_32K AB20:I2C1_SDA AG24:I2C1_SCL g AH19:HDMI_CK_P AG19:HDMI_CK_N g AH20:HDMI_D0_N AG20:HDMI_D0_P g AH21:HDMI_D1_N AG21:HDMI_D1_P g AH22:HDMI_D2_N AG22:HDMI_D2_P g AH24:UART2_TX AC20:UART2_RX AD22:UART0_RX AF23:UART0_TX AC21:PWM6 AD20:PWM7 g L23:OTG_ID M24:OTG_VBUSDET g P28:USB_DM P27:USB_DP g AC24:GPIO0_D6 AE24:HOST_EN io g",
)
# D+ / D- and HDMI signals terminate at the carrier. VBUSDET needs 5 V conditioning on carrier.
R("SD_CLK_SRC", "SD_CLK", 11.75, 16.2, "22R")
R("ETH_MDIO", IO, -13.93, 21.4, "2k2")
R("ETH_RXDV", G, -13.93, 22.52, "100k")
# Bring D0 out in line for Maskrom; recovery remains separate on J2.
for i, (x, y, n) in enumerate(
    [
        (12.8, 6.55, "EMMC_D0"),
        (12.8, 5.16, G),
        (-20.6, 26, "PWR_KEY_N"),
        (-18.75, 26, G),
        (-16.9, 26, "RESET_N"),
        (9, 29.6, "UART2_TX"),
        (9, 31.36, "UART2_RX"),
        (10.7, 31.36, G),
        (10.7, 29.6, PM),
    ]
):
    r = "TP" + str(i + 1)
    w = 0.72 if i < 2 else 1.1
    part(r, "Probe " + n, x, y, w, w, "TP")
    pad(r, 1, x, y, w, w, n, True)
allnets = defaultdict(list)
for k, (n, *_) in pd.items():
    if n:
        allnets[n].append(k)
if __name__ == "__main__":
    print(
        "FP",
        len(fp),
        Counter(r[0] for r in fp),
        "pads",
        len(pd),
        "nets",
        len(allnets),
        "singletons",
        [(k, v) for k, v in allnets.items() if len(v) == 1],
    )
    print("u1", sum(bool(v[0]) for k, v in pd.items() if k.startswith("U1.")))
    print("eMMC", len(em))
    print("J3", [(k, v, pd[k][1]) for k, v in js.items() if k.startswith("J3")])
    for r, (n, x, y, w, h, t, l, a) in fp.items():
        if r == "U1":
            continue
        for s, (N, X, Y, W, H, T, L, A) in fp.items():
            if s >= r or l != L or s == "U1":
                continue
            if abs(x - X) < (w + W) / 2 + 0.13 and abs(y - Y) < (h + H) / 2 + 0.13:
                print("collision", r, s, (x, y), (X, Y))
        if l == 1 and max(0, abs(x) - w / 2) + max(0, abs(y - 12.40972) - h / 2) < 13.61:
            print("touch U1", r, x, y)

# Redo GND escapes in the newly occupied lower CPU region. Preserve back-side decoupling attachment points.
keep = {(x, y) for n, l, x, y, X, Y, w in basetr if l == 12 and n == G} | {
    (X, Y) for n, l, x, y, X, Y, w in basetr if l == 12 and n == G
}
cut = [s for s in basetr if s[1] == 1 and s[0] == G and s[3] > 9.4]
removed = {tuple(v[4:6]) for v in cut} - keep
for k, (n, x, y, *_) in pd.items():
    if (
        k.startswith("U1.")
        and n == G
        and k in oldwired
        and any(math.hypot(x - s[2], y - s[3]) < 0.14 for s in cut)
    ):
        oldwired.remove(k)
basetr = [v for v in basetr if v not in cut]
basevia = [v for v in basevia if v[0] != G or tuple(v[1:3]) not in removed]
