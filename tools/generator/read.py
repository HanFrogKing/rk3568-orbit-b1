import pcbnew as k
from pathlib import Path
import json, sys, hashlib

board = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("build/RK3568_Orbit_B1.kicad_pcb")
b = k.LoadBoard(str(board))
ly = {k.F_Cu: 1, k.B_Cu: 12, **{k.In1_Cu + 2 * (i - 2): i for i in range(2, 12)}}
xy = lambda p: [round(p.x / 1e6 - 145, 6), round(p.y / 1e6 - 95, 6)]
d = {
    "sha256": hashlib.sha256(board.read_bytes()).hexdigest(),
    "version": k.GetBuildVersion(),
    "pad": [],
    "via": [],
    "seg": [],
    "zone": [],
    "fab": [],
    "silk": [],
    "edge": [],
    "txt": [],
    "fp": {},
}


def shape(s, r):
    layer = s.GetLayer()
    key = {
        k.F_Fab: "fab",
        k.B_Fab: "fab",
        k.F_SilkS: "silk",
        k.B_SilkS: "silk",
        k.Edge_Cuts: "edge",
    }.get(layer)
    if not key:
        return
    front = 12 if layer in (k.B_Fab, k.B_SilkS) else 1
    if isinstance(s, k.PCB_TEXT):
        if key == "silk":
            d["txt"].append(
                [
                    s.GetText(),
                    *xy(s.GetPosition()),
                    s.GetTextHeight() / 1e6,
                    s.GetTextAngleDegrees(),
                    front,
                ]
            )
    elif isinstance(s, k.PCB_SHAPE):
        d[key].append([r, *xy(s.GetStart()), *xy(s.GetEnd()), s.GetWidth() / 1e6, front])


d["nc"] = {}
for fp in b.GetFootprints():
    r = fp.GetReference()
    d["fp"][r] = [
        fp.GetValue(),
        *xy(fp.GetPosition()),
        ly[fp.GetLayer()],
        fp.GetOrientationDegrees(),
    ]
    for pad in fp.Pads():
        s = pad.GetSize()
        n = pad.GetNetname()
        if n.startswith("unconnected-("):
            d["nc"][r + "." + pad.GetNumber()] = n
            n = ""
        d["pad"].append(
            [
                n,
                r,
                pad.GetNumber(),
                *xy(pad.GetPosition()),
                s.x / 1e6,
                s.y / 1e6,
                ly[fp.GetLayer()],
                pad.GetPinFunction(),
            ]
        )
    for s in fp.GraphicalItems():
        shape(s, r)
for s in b.GetDrawings():
    shape(s, "")
for t in b.GetTracks():
    n = t.GetNetname()
    if isinstance(t, k.PCB_VIA):
        d["via"].append(
            [n, *xy(t.GetPosition()), t.GetWidth(k.F_Cu) / 1e6, t.GetDrillValue() / 1e6]
        )
    else:
        d["seg"].append(
            [n, ly[t.GetLayer()], *xy(t.GetStart()), *xy(t.GetEnd()), t.GetWidth() / 1e6]
        )
for z in b.Zones():
    assert z.IsFilled()
    p = z.GetFilledPolysList(z.GetLayer())
    li = []

    def pts(r):
        return [v for i in range(r.PointCount()) for v in xy(r.CPoint(i))]

    for i in range(p.OutlineCount()):
        li.append([pts(p.COutline(i))] + [pts(p.CHole(i, j)) for j in range(p.HoleCount(i))])
    d["zone"].append([z.GetNetname(), ly[z.GetLayer()], li])
for arr in ["pad", "seg", "via", "zone", "fab", "silk", "edge", "txt"]:
    d[arr].sort()
print({k: len(v) for k, v in d.items()})
print(d["txt"])
Path("readback.json").write_text(json.dumps(d, separators=(",", ":"), ensure_ascii=False), "utf8")
