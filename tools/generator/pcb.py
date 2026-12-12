from copper import *
from schematic import path, land
import pcbnew as k

out = Path("build")
out.mkdir(exist_ok=True)
name = "RK3568_Orbit_B1"
brd = out / (name + ".kicad_pcb")
pro = brd.with_suffix(".kicad_pro")
b = k.NewBoard(str(brd))
b.SetCopperLayerCount(12)
F = k.F_Cu
B = k.B_Cu
L = {i: k.In1_Cu + (i - 2) * 2 for i in range(2, 12)}
L[1] = F
L[12] = B
mm = lambda x: int(round(x * 1e6))
V = lambda x, y: k.VECTOR2I(mm(x), mm(y))
P = lambda x, y: V(145 + x, 95 + y)
net = {}
import xml.etree.ElementTree as ET

nc = {
    nd.get("ref") + "." + nd.get("pin"): n.get("name")
    for n in ET.parse("net.xml").iter("net")
    if n.get("name").startswith("unconnected-(")
    for nd in n.iter("node")
}
assert set(nc) == {k for k, v in pd.items() if not v[0]} and len(set(nc.values())) == len(nc) == 329
for label in sorted(set(allnets) | set(nc.values())):
    n = k.NETINFO_ITEM(b, label)
    b.Add(n)
    net[label] = n


def l(a, c, layer=k.F_SilkS, w=0.11, owner=b):
    s = k.PCB_SHAPE(owner)
    s.SetShape(k.SHAPE_T_SEGMENT)
    s.SetLayer(layer)
    s.SetStart(P(*a))
    s.SetEnd(P(*c))
    s.SetWidth(mm(w))
    owner.Add(s)


def poly(pts, *args):
    for a, c in zip(pts, pts[1:]):
        l(a, c, *args)


def text(s, x, y, h, w=0.105, rot=0, layer=k.F_SilkS):
    t = k.PCB_TEXT(b)
    t.SetText(s)
    t.SetMirrored(layer in (k.B_Fab, k.B_SilkS))
    t.SetLayer(layer)
    t.SetTextSize(V(h, h))
    t.SetTextThickness(mm(w))
    t.SetPosition(P(x, y))
    t.SetTextAngleDegrees(rot)
    b.Add(t)


def track(a, c, layer, nn, width=0.09):
    tr = k.PCB_TRACK(b)
    tr.SetLayer(layer)
    tr.SetStart(P(*a))
    tr.SetEnd(P(*c))
    tr.SetWidth(mm(width))
    tr.SetNet(net[nn])
    b.Add(tr)


def zone(layer, nn, pts, pri=0, cl=0.11):
    z = k.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(net[nn])
    z.SetPadConnection(k.ZONE_CONNECTION_FULL)
    z.SetAssignedPriority(pri)
    z.SetLocalClearance(mm(cl))
    z.SetMinThickness(mm(0.10))
    z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline()
    o.NewOutline()
    for t in pts:
        p = P(*t)
        o.Append(p.x, p.y)
    b.Add(z)


edge = [(-26, -18), (26, -18), (28, -16), (28, 34), (26, 36), (-26, 36), (-28, 34), (-28, -16)]
poly(edge + [edge[0]], k.Edge_Cuts, 0.05)
for i, (x, y) in enumerate(holes):
    part("H" + str(i + 1), "M2_NPTH", x, y, 2.2, 2.2, "NPTH")
    pad("H" + str(i + 1), "", x, y, 2.2, 2.2, "", True)
lib = (out / "Orbit.pretty").resolve()
lib.mkdir(exist_ok=True)
plug = k.PCB_IO_KICAD_SEXPR()
for ref, (val, x, y, w, h, t, layer, ang) in fp.items():
    side = L[layer]
    front = side == F
    fab = k.F_Fab if front else k.B_Fab
    court = k.F_CrtYd if front else k.B_CrtYd
    f = k.FOOTPRINT(b)
    f.SetAttributes(
        k.FP_SMD
        if t != "NPTH"
        else k.FP_BOARD_ONLY | k.FP_EXCLUDE_FROM_BOM | k.FP_EXCLUDE_FROM_POS_FILES
    )
    f.SetLayer(side)
    f.SetReference(ref)
    f.SetValue(val)
    f.SetFPIDAsString(land(ref))
    f.SetPosition(P(x, y))
    f.SetOrientationDegrees(ang)
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    b.Add(f)
    if t != "NPTH":
        f.SetPath(k.KIID_PATH(path(ref)))
        f.SetSheetname("/")
        f.SetSheetfile(name + ".kicad_sch")
    for key, (n, X, Y, W, H, ll, c, func) in pd.items():
        if not key.startswith(ref + "."):
            continue
        p = k.PAD(f)
        p.SetAttribute(k.PAD_ATTRIB_SMD)
        p.SetShape(k.PAD_SHAPE_CIRCLE if c else k.PAD_SHAPE_ROUNDRECT)
        p.SetSize(V(W, H))
        p.SetNumber(key.split(".")[1])
        p.SetPosition(P(X, Y))
        p.SetLayer(side)
        if not c:
            p.SetRoundRectRadiusRatio(0.14)
        if front:
            p.SetLayerSet(k.PAD.SMDMask())
        else:
            ls = k.LSET()
            ls.AddLayer(B)
            ls.AddLayer(k.B_Mask)
            ls.AddLayer(k.B_Paste)
            p.SetLayerSet(ls)
        if t == "NPTH":
            p.SetAttribute(k.PAD_ATTRIB_NPTH)
            p.SetDrillSize(V(W, H))
            p.SetLayerSet(k.PAD.UnplatedHoleMask())
        if n:
            p.SetNet(net[n])
        elif key in nc:
            p.SetNet(net[nc[key]])
        if t == "TP":
            ls = k.LSET()
            ls.AddLayer(F)
            ls.AddLayer(k.F_Mask)
            p.SetLayerSet(ls)
        if t != "NPTH":
            p.SetPinFunction(func)
        f.Add(p)
    if ref in old["fp"]:
        for rr, X, Y, u, v, sz, ll in old["fab"] + old["silk"]:
            if ref == rr:
                l(
                    (X, Y),
                    (u, v),
                    fab if [rr, X, Y, u, v, sz, ll] in old["fab"] else k.F_SilkS,
                    sz,
                    f,
                )
        if t == "0201" and abs(ang) == 90:
            w, h = h, w
    for delta, ly in [(0, fab), (0.05, court)]:
        if ly == fab and ref in old["fp"]:
            continue
        if ref == "U1":
            a = (w + 2 * delta) / 2**0.5
            pp = [(x, y - a), (x + a, y), (x, y + a), (x - a, y)]
        else:
            a = w / 2 + delta
            z = h / 2 + delta
            pp = [(x - a, y - z), (x + a, y - z), (x + a, y + z), (x - a, y + z)]
        poly(pp + [pp[0]], ly, 0.045, f)
    if t != "NPTH":
        text(ref, x, y, 0.26 if w < 2 else 0.41, 0.04 if w < 2 else 0.07, layer=fab)
    if t in ["FBGA153", "WLCSP20", "QFN68"]:
        for a, c in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
            u = x + a * (w / 2 + 0.11)
            v = y + c * (h / 2 + 0.11)
            p = 0.32 if t == "WLCSP20" else 0.35 if t == "QFN68" else 0.75
            poly([(u - a * p, v), (u, v), (u, v - c * p)], k.F_SilkS, 0.10, f)
    if t not in ("NPTH", "LGA", "TP"):
        md = k.FP_3DMODEL()
        mid = (
            ref
            if ref.startswith(("U", "Y"))
            else ref[0] + t[:2] if t in ("0201", "0402") else ref[0] + t
        )
        md.m_Filename = "${KIPRJMOD}/models/" + mid + ".wrl"
        foot = f
        foot.Add3DModel(md)
    plug.FootprintSave(str(lib), f)
if Path("wide.json").exists():
    tr, vi = json.load(open("wide.json"))
for n, ll, x, y, X, Y, w in tr:
    track((x, y), (X, Y), L[ll], n, w)
for n, x, y, w, h in vi:
    v = k.PCB_VIA(b)
    v.SetViaType(k.VIATYPE_THROUGH)
    v.SetLayerPair(F, B)
    v.SetPosition(P(x, y))
    v.SetWidth(mm(w))
    v.SetDrill(mm(h))
    v.SetNet(net[n])
    b.Add(v)
for ll in [2, 11]:
    zone(L[ll], G, edge)
for ll in [1, 12]:
    zone(L[ll], G, edge, 0, 0.15)
zone(L[5], V1, edge)
zone(L[6], VI, edge)


def z(n, pts, pri=0):
    zone(L[planes[n]], n, pts, pri, 0.104)


z(
    V2,
    [
        (-25, -16),
        (12, -16),
        (12, 6),
        (8, 10.18),
        (2.20, 10.18),
        (1.28, 9.26),
        (-2.80, 9.26),
        (-10, 3.55),
        (-16.8, 3.55),
        (-17.7, 4.45),
        (-17.7, 9.3),
        (-25, 9.3),
    ],
)
z(
    LO,
    [
        (-17.2, 4.12),
        (-10.65, 4.12),
        (-3.0, 9.54),
        (1.18, 9.54),
        (3.2, 11.56),
        (3.2, 16),
        (-3.6, 22.8),
        (-11, 22.8),
        (-17.2, 16.6),
    ],
)
z(CPU, [(0.92, 8.25), (12.85, -3.68), (23, -3.68), (23, 10), (10, 23), (0.92, 23)])
z(GPU, [(-18, 10.7), (0.52, 10.7), (0.52, 22.8), (-18, 22.8)])
z(IO, edge)
z(
    NPU,
    [
        (-21.50, 15.18),
        (-7.3, 15.18),
        (-5.4, 15.18),
        (-1.8, 15.18),
        (1.1, 12.28),
        (4.64, 12.28),
        (4.64, 16.95),
        (-4.9, 22.86),
        (-12.25, 23.9),
        (-13.2, 20.82),
        (-14.6, 20.82),
        (-15.5, 23.9),
        (-21.5, 23.9),
    ],
    1,
)
z(VQ, [(-22, -15), (13, -15), (13, 4), (7, 10), (0, 10), (-5, 5), (-22, 5)])
z(
    VA,
    [
        (-23, 5.41),
        (-5.2, 5.41),
        (-0.2, 10.41),
        (6, 10.41),
        (10, 14.41),
        (10, 25),
        (-6, 25),
        (-23, 13),
    ],
)
text("ORBIT", -16.25, -13.68, 1.55, 0.24)
text("RK3568    /    B1", -16.25, -11.63, 0.83, 0.135)
text("U2", -7.2, -12.5, 0.81, 0.125)
text("U3   /   eMMC", 19.85, 1.97, 0.82, 0.12)
text("U1", -9.5, 6.65, 0.81, 0.125, 45)
text("DDR  /  4 GB", 1.3, -15.47, 0.9, 0.145)
text("VCORE", 16.75, -11.2, 0.86, 0.135)
text("U4   /   RK809", -21.8, 0.55, 0.86, 0.13)
text("RTC", -24.7, 22.28, 0.85, 0.13)
text("ROUTING STUDY", -16.0, 29.06, 0.94, 0.145)
text("NOT FOR FAB", -16, 31.22, 0.82, 0.129)
text("ORBIT / 12L", 17.85, 29.5, 0.98, 0.145)
text("LGA 100", 17.85, 31.72, 0.86, 0.135)
text("24M", 1.75, 30.25, 0.85, 0.125)
for yy in [30.15]:
    l((-22, yy), (-10, yy), k.F_SilkS, 0.11)
for xx, yy, msg in [(-25, -10, "J1"), (25, -10, "J2"), (-21, 33.4, "J3")]:
    text(msg, xx, yy, 0.82, 0.13)
text("D0", 12.8, 4.0, 0.81, 0.12)
text("KEY  G  RST", -18.75, 24.32, 0.82, 0.125)
text("DBG", 9.85, 27.98, 0.81, 0.12)
assert k.SaveBoard(str(brd), b)
j = json.loads(pro.read_text("utf8"))
j["board"]["design_settings"]["rules"].update(
    min_clearance=0.1,
    min_track_width=0.09,
    min_via_diameter=0.25,
    min_through_hole_diameter=0.12,
    min_hole_clearance=0.14,
    min_via_annular_width=0.065,
    min_hole_to_hole=0.14,
    min_copper_edge_clearance=0.32,
)
j["net_settings"]["classes"][0].update(
    clearance=0.10,
    track_width=0.09,
    via_diameter=0.25,
    via_drill=0.12,
    diff_pair_width=0.09,
    diff_pair_gap=0.16,
)
pro.write_text(json.dumps(j, ensure_ascii=False, indent=2), "utf8")
print("export:", len(fp), len(pd), len(tr), len(vi))
spec = [
    "(stackup",
    '(layer "F.SilkS" (type "Top Silk Screen"))',
    '(layer "F.Paste" (type "Top Solder Paste"))',
    '(layer "F.Mask" (type "Top Solder Mask") (color "#0F3549E6") (thickness 0.01))',
]
for i, cu in enumerate(
    ["F", "In1", "In2", "In3", "In4", "In5", "In6", "In7", "In8", "In9", "In10", "B"]
):
    spec.append(f'(layer "{cu}.Cu" (type "copper") (thickness {0.035 if i in (0,11)else 0.018}))')
    if i < 11:
        gap = [0.067, 0.088, 0.145, 0.12, 0.15, 0.21, 0.15, 0.12, 0.145, 0.088, 0.067][i]
        mat = "prepreg" if i % 2 == 0 else "core"
        spec.append(
            f'(layer "dielectric {i+1}" (type "{mat}") (thickness {gap}) (material "FR4") (epsilon_r 4.2) (loss_tangent 0.02))'
        )
spec += [
    '(layer "B.Mask" (type "Bottom Solder Mask") (color "#0F3549E6") (thickness 0.01))',
    '(layer "B.Paste" (type "Bottom Solder Paste"))',
    '(layer "B.SilkS" (type "Bottom Silk Screen"))',
    "(dielectric_constraints no))",
]
brd.write_text(brd.read_text("utf8").replace("(setup", "(setup\n" + "\n".join(spec), 1), "utf8")
