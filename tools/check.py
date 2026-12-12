"""Check the published B1 snapshot; optionally re-run KiCad in an isolated copy."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
HW = ROOT / "hardware"
REPORTS = ROOT / "reports"
NAME = "RK3568_Orbit_B1"


def require(condition, msg):
    if not condition:
        raise SystemExit("FAIL: " + msg)


def table(name):
    with (REPORTS / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def check_snapshot():
    board = (HW / (NAME + ".kicad_pcb")).read_bytes()
    digest = hashlib.sha256(board).hexdigest()
    require(
        digest in (ROOT / "viewer/index.html").read_text("utf8"), "stale viewer / PCB hash mismatch"
    )
    require(
        digest in (ROOT / "docs/review.md").read_text("utf8"), "stale review / PCB hash mismatch"
    )
    text = board.decode("utf8")
    for tag, expected in [("footprint", 213), ("segment", 2785), ("via", 1209), ("zone", 14)]:
        count = len(re.findall(r"^\s*\(" + tag + r"\s", text, re.MULTILINE))
        require(count == expected, f"{tag}: {count} instead of {expected}")
    footprints = re.findall(r'\(footprint "Orbit:([^"\n]+)"', text)
    models = re.findall(r'\(model "\$\{KIPRJMOD\}/([^"\n]+)"', text)
    require(len(footprints) == 213 and len(models) == 197, "missing project library references")
    for name in footprints:
        require((HW / "Orbit.pretty" / (name + ".kicad_mod")).is_file(), name)
    for model in models:
        require((HW / model).is_file(), model)
    for name in (
        "Orbit.kicad_sym",
        "sym-lib-table",
        "fp-lib-table",
        NAME + ".kicad_pro",
        NAME + ".kicad_sch",
    ):
        require((HW / name).is_file(), name)
    xml = ET.parse(REPORTS / "schematic_netlist.xml")
    sch = {
        n.get("name"): {f"{p.get('ref')}.{p.get('pin')}" for p in n.iter("node")}
        for n in xml.iter("net")
    }
    nodes = defaultdict(set)
    pads = table("pads")
    for row in pads:
        nodes[row["KiCad_net"]].add(row["Ref"] + "." + row["Pin"])
    require(nodes == sch and len(pads) == 1576, "pad sets do not match XML")
    require(len(xml.findall(".//comp")) == 209, "schematic symbol count")
    require(sum(len(n) == 1 for n in nodes.values()) == 329, "unexpected solitary nodes")
    active = {n for n in nodes if not n.startswith("unconnected-(")}
    require(
        len(active) == 213 and active == {r["Network"] for r in table("net_summary")},
        "functional networks",
    )
    ddr = table("signals_71")
    require(
        len({r["Net"] for r in ddr}) == 71 and Counter(r["Vias"] for r in ddr) == {"0": 8, "2": 63},
        "DDR routes",
    )
    for row in ddr:
        require(
            nodes[row["Net"]] == {"U1." + row["U1"], "U2." + row["U2"]}
            and row["Topology"] == "PASS",
            row["Net"],
        )
    require(len(table("Pinout_100")) == 100, "carrier interface")
    for name, col, count in [
        ("length_checks", "筛查", 68),
        ("U2_ball_audit", "匹配", 200),
        ("spacing_same_layer", "Result", 2479),
        ("symbol_pcb_match", "Status", 542),
    ]:
        rows = table(name)
        require(len(rows) == count and all(r[col] == "PASS" for r in rows), name)
    ctrl = (REPORTS / "negative_control.rpt").read_text("utf8")
    require(
        ctrl.count("[track_dangling]") == 2
        and ctrl.count("[unconnected_items]") == 1
        and "CLKP_A" in ctrl,
        "negative control",
    )
    print(
        f"Snapshot OK: {digest}\n213 functional nets, 71 DDR routes, 100 carrier lands; libraries and reports consistent."
    )


def kicad(cli):
    with tempfile.TemporaryDirectory(prefix="orbit-b1-") as tmp:
        base = Path(tmp) / "hardware"
        shutil.copytree(HW, base)
        for kind, cmd, suffix, extra in [
            ("pcb", "drc", "pcb", ["--schematic-parity", "--all-track-errors", "--refill-zones"]),
            ("sch", "erc", "sch", []),
        ]:
            rpt = cmd + ".rpt"
            result = subprocess.run(
                [
                    cli,
                    kind,
                    cmd,
                    "--severity-all",
                    "--exit-code-violations",
                    *extra,
                    "-o",
                    rpt,
                    NAME + ".kicad_" + suffix,
                ],
                cwd=base,
            )
            if (base / rpt).exists():
                print((base / rpt).read_text("utf-8-sig"))
            result.check_returncode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--kicad-cli",
        nargs="?",
        const="kicad-cli",
        help="run fresh DRC and ERC using this executable",
    )
    args = parser.parse_args()
    check_snapshot()
    if args.kicad_cli:
        kicad(args.kicad_cli)
