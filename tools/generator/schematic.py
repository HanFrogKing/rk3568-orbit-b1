from design import *
import uuid

project = "RK3568_Orbit_B1"


def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, "b1.orbit.kicad." + key))


rootuid = uid("root")


def land(r):
    v, x, y, w, h, t, l, a = fp[r]
    return "Orbit:" + r + "_" + t.replace("-", "_")


def path(r):
    return "/" + rootuid + "/" + uid(r + ":1")


def nat(s):
    return re.sub(r"\d+", lambda m: m[0].zfill(4), s)


def fx(sz=1.27, align="", hidden=False):
    return (
        f"(effects (font (size {sz} {sz}))"
        + (" (justify " + align + ")" if align else "")
        + (" (hide yes)" if hidden else "")
        + ")"
    )


def prop(name, val, x, y, size=1.27, hide=False):
    return f'(property "{name}" {json.dumps(val)} (at {round(x,4)} {round(y,4)} 0) {fx(size,hidden=hide)})'


def xyz(x, y):
    return f"{round(x,4)} {round(y,4)}"


def sn(v):
    return round(1.27 * round(v / 1.27), 4)


def render():
    dest = Path("build")
    dest.mkdir(exist_ok=True)
    defs = []
    lib = []
    out = []
    big = 0
    sm = 0

    def note(t, x, y, sz=2):
        out.append(
            f'(text "{t}" (exclude_from_sim no) (at {x} {y} 0) {fx(sz,"left")} (uuid {uid(t+str(x)+str(y))}))'
        )

    def rule(y):
        out.append(
            f"(polyline (pts (xy 28 {y}) (xy 1160 {y})) (stroke (width 0.4) (type default)) (fill (type none)) (uuid {uid(str(y))}))"
        )

    note(
        "ORBIT   /   B1      RK3568     +     LPDDR4X     +     eMMC     |     CORE MODULE",
        29,
        25,
        4.4,
    )
    note("01    PROCESSOR     /     MEMORY     /     POWER     /     CARRIER INTERFACE", 29, 40)
    note("CONNECTIVITY SCHEMATIC   /   PASSIVE PIN MODEL   /   ROUTING STUDY ONLY", 902, 40)
    rule(47)
    note("02    RESISTORS     /     INDUCTORS     /     CAPACITORS     /     TEST POINTS", 29, 511)
    note("NET LABELS CONNECT IDENTICAL NAMES     /     X  =  INTENTIONALLY NOT NETTED", 903, 511)
    rule(517)
    note(
        "All references follow the PCB. Pin names on multiplexed balls show one function; see pads.csv for the full list. Named supply rails are not verified voltages.",
        29,
        795,
        1.7,
    )
    note(
        "Do not fabricate. No SI, PI, power sequencing, mechanical or firmware qualification.",
        29,
        803,
        1.7,
    )
    for r in sorted(fp, key=lambda r: ("UJYRLCWhatT".index(r[0]), nat(r))):
        val = fp[r][0]
        items = [k for k in pd if k.startswith(r + ".")]
        large = r[0] in "UJY"
        pre = r.rstrip("0123456789")
        key = r + "_" + fp[r][5].replace("-", "_")
        chunks = []

        def seq(k):
            n = pd[k][0]
            code = k.split(".")[1]
            return (
                (
                    (
                        0
                        if n in pins and n.endswith("_A")
                        else (
                            1
                            if n in pins
                            else (
                                2 if n and n not in planes else 3 if n and n != G else 4 if n else 5
                            )
                        )
                    ),
                    nat(n),
                    nat(code),
                )
                if r in ("U1", "U2", "U3")
                else (0, "", nat(code))
            )

        items.sort(key=seq)
        size = {"U1": 40, "U2": 50, "U3": 52, "U4": 36}.get(r, 52)
        chunks = [items[i : i + size] for i in range(0, len(items), size)]
        units = []
        if r in ("U1", "U2"):
            ch = [
                [k for k in items if pd[k][0] in pins and pd[k][0].endswith("_" + c)] for c in "AB"
            ]
            other = [k for k in items if k not in ch[0] + ch[1]]
            if r == "U1":
                ch[0].extend([k for k in other if pd[k][0] in ["RESETN", "DDR_RZQ"]])
                other = [k for k in other if k not in ch[0]]
                chunks = ch + [other[i : i + 41] for i in range(0, len(other), 41)]
            else:
                for chx in ch:
                    chx += other[:15]
                    other = other[15:]
                chunks = ch + [other[i : i + 50] for i in range(0, len(other), 50)]
        for unit, chunk in enumerate(chunks, 1):
            id0 = r + ":" + str(unit)
            g = []
            pick = (len(chunk) + 1) // 2
            hw = 29.21 if large else 2.54
            ext = hw + 5.08 if large else 7.62
            top = sn((pick - 1) * 1.905)
            half = top + 2.54

            def rect(x, y, w, h, fill="none"):
                g.append(
                    f"(rectangle (start {xyz(x,y)}) (end {xyz(w,h)}) (stroke (width 0.254) (type default)) (fill (type {fill})))"
                )

            def line(x, y, w, h, width=0.254):
                g.append(
                    f"(polyline (pts (xy {xyz(x,y)}) (xy {xyz(w,h)})) (stroke (width {width}) (type default)) (fill (type none)))"
                )

            if large:
                X = sn(96.52 + 142.24 * (big % 8))
                Y = sn(104.14 + 114.3 * (big // 8))
                big += 1
                rect(-hw, half, hw, -half, "background")
            else:
                X = sn(83.82 + 113.03 * (sm % 10))
                Y = sn(529.59 + 12.7 * (sm // 10))
                sm += 1
                half = 1.27
                if pre == "C":
                    hw = 1.27
                    for a in [-1, 1]:
                        line(a * 0.635, -1.905, a * 0.635, 1.905, 0.46)
                        line(a * 0.635, 0, a * 1.27, 0)
                elif pre == "R":
                    rect(-2.54, 1.016, 2.54, -1.016)
                elif pre == "L":
                    for co in [-1.905, -0.635, 0.635, 1.905]:
                        g.append(
                            f"(arc (start {xyz(co-.635,0)}) (mid {xyz(co,.635)}) (end {xyz(co+.635,0)}) (stroke (width 0.254) (type default)) (fill (type none)))"
                        )
                else:
                    g.append(
                        "(circle (center 0 0) (radius 1.27) (stroke (width .3) (type default)) (fill (type none)))"
                    )
                    hw = 1.27
            for idx, pk in enumerate(chunk):
                num = pk.split(".")[1]
                net = pd[pk][0]
                sg = -1 if idx < pick else 1
                yy = round(top - (idx % pick) * 3.81, 4)
                xx = sg * ext
                fn = pd[pk][-1].split("/")[0] if large else "~"
                if r[0] == "J":
                    fn = "LAND " + num
                if r == "U5":
                    fn = ["EN", "GND", "LX", "IN", "FB"][int(num) - 1]
                if r == "U1" and "/" in pd[pk][-1]:
                    opts = pd[pk][-1].split("/")
                    wanted = (
                        "LPDDR4_"
                        if net in pins
                        else (
                            "GMAC1_"
                            if net.startswith("ETH_")
                            else (
                                "SDMMC0_"
                                if net.startswith("SD_")
                                else "I2S1_" if net.startswith("I2S_") else net.split("_")[0]
                            )
                        )
                    )
                    fn = next((t for t in opts if t.startswith(wanted)), opts[-1])
                g.append(
                    f'(pin passive line (at {xyz(xx,yy)} {0 if sg<0 else 180}) (length {round(ext-hw,4)}) (name "{fn}" {fx(1.14)}) (number "{num}" {fx(1.14)}))'
                )
                x, y = round(X + xx, 4), round(Y - yy, 4)
                x2 = x + sg * (6.35 if large else 5.08)
                if net:
                    out.append(
                        f'(wire (pts (xy {xyz(x,y)}) (xy {xyz(x2,y)})) (stroke (width 0) (type default)) (uuid {uid(pk+".wire")}))'
                    )
                    out.append(
                        f'(global_label "{net}" (shape bidirectional) (at {xyz(x2,y)} {180 if sg<0 else 0}) {fx(1.27,"right" if sg<0 else "left")} (uuid {uid(pk+".net")}))'
                    )
                else:
                    out.append(f'(no_connect (at {xyz(x,y)}) (uuid {uid(pk+".nc")}))')
            units.append(f'(symbol "{key}_{unit}_1" ' + "".join(g) + ")")
            pr = (
                prop("Reference", r, X, Y - half - 2.54, 1.6 if large else 1.32)
                + prop("Value", val, X, Y + half + 2.54, 1.45 if large else 1.27)
                + prop("Footprint", land(r), X, Y, 1.27, True)
            )
            out.append(
                f'(symbol (lib_id "Orbit:{key}") (at {xyz(X,Y)} 0) (unit {unit}) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid {uid(id0)}) {pr} (instances (project "{project}" (path "/{rootuid}" (reference "{r}") (unit {unit})))))'
            )
        meta = (
            (
                "(pin_numbers hide) (pin_names (offset 0) hide)"
                if not large
                else "(pin_names (offset 1.27))"
            )
            + " (exclude_from_sim no) (in_bom yes) (on_board yes) "
            + prop("Reference", pre, 0, 5)
            + prop("Value", val, 0, -5)
            + prop("Footprint", land(r), 0, 0, 1.27, True)
        )
        sym = f'(symbol "Orbit:{key}" {meta} ' + "".join(units) + ")"
        defs.append(sym)
        lib.append(sym.replace('"Orbit:' + key + '"', '"' + key + '"', 1))
    print("Unit slots:", big, sm)
    assert big <= 32 and sm <= 200
    start = f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rootuid}) (paper "A0") (title_block (title "ORBIT   |   RK3568     CORE MODULE") (date "2026-12-12") (rev "B1") (company "ROUTING STUDY   /   NOT FOR FAB")) (lib_symbols\n'
    (dest / (project + ".kicad_sch")).write_text(
        start
        + "\n".join(defs)
        + ")\n"
        + "\n".join(out)
        + '\n(sheet_instances (path "/" (page "1")))\n)',
        "utf8",
    )
    (dest / "Orbit.kicad_sym").write_text(
        '(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")\n'
        + "\n".join(lib)
        + "\n)",
        "utf8",
    )
    for t, label in [("sym", "Orbit.kicad_sym"), ("fp", "Orbit.pretty")]:
        (dest / (t + "-lib-table")).write_text(
            "("
            + t
            + '_lib_table (version 7) (lib (name "Orbit")(type "KiCad")(uri "${KIPRJMOD}/'
            + label
            + '")(options "")(descr "ORBIT B1 / study")))\n',
            "utf8",
        )


if __name__ == "__main__":
    render()
