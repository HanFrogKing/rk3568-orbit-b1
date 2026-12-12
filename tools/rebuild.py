"""Reconstruct ORBIT B1 in a fresh directory. Never write to hardware/."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
NAME = "RK3568_Orbit_B1"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=HERE.parent / "out" / "b1")
    p.add_argument("--kicad-cli", default=os.getenv("KICAD_CLI", "kicad-cli"))
    p.add_argument(
        "--kicad-python",
        default=os.getenv("KICAD_PYTHON"),
        help="Python with KiCad 10 pcbnew bindings",
    )
    p.add_argument(
        "--reroute", action="store_true", help="Re-run B1 grid router (g++, NumPy, SciPy)"
    )
    args = p.parse_args()
    cli = shutil.which(args.kicad_cli)
    if not cli:
        p.error("Set --kicad-cli to the KiCad 10 command-line executable.")
    kp = args.kicad_python or str(Path(cli).with_name("python.exe"))
    if not shutil.which(kp):
        p.error("Set --kicad-python to an interpreter able to import pcbnew.")
    dest = args.out.resolve()
    if dest.exists() or (HERE.parent / "hardware") in dest.parents or HERE in dest.parents:
        p.error("Choose a NEW output directory outside hardware/ and tools/.")
    env = dict(os.environ, PYTHONUTF8="1")
    env.pop("PYTHONOPTIMIZE", None)  # Geometry checks use assertions.
    src = HERE / "generator"
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    def run(*cmd, expected=0):
        print("+", *(str(x) for x in cmd), flush=True)
        code = subprocess.run(cmd, cwd=dest, env=env).returncode
        if code != expected:
            raise SystemExit(f"Expected {expected}, got {code}: {cmd}")

    def py(name, exe=sys.executable):
        run(exe, "-B", "-X", "utf8", name + ".py")

    if args.reroute:
        py("pair")
        run("g++", "-O3", "-std=c++17", "mesh.cpp", "-o", "mesh.exe")
        py("run")
        if (dest / "fail.txt").stat().st_size or len(
            (dest / "route.txt").read_bytes().splitlines()
        ) != 722:
            raise SystemExit("Incomplete route; review fail.txt before continuing.")
        py("widen")
        py("clean")
    sch = f"build/{NAME}.kicad_sch"
    pcb = f"build/{NAME}.kicad_pcb"
    py("schematic")
    run(cli, "sch", "export", "netlist", "--format", "kicadxml", "-o", "net.xml", sch)
    run(cli, "sch", "export", "pdf", "-o", "connectivity.pdf", sch)
    py("pcb", kp)
    py("models")
    opts = ["--severity-all", "--exit-code-violations"]
    run(cli, "sch", "erc", *opts, "-o", "erc.rpt", sch)
    run(
        cli,
        "pcb",
        "drc",
        *opts,
        "--all-track-errors",
        "--refill-zones",
        "--save-board",
        "--schematic-parity",
        "-o",
        "parity.rpt",
        pcb,
    )
    py("read", kp)
    py("check")
    py("plane", kp)
    py("audit")
    py("vip")
    py("viewer")
    # Expected failure: remove one CLKP_A segment from a separate copy.
    py("broken", kp)
    run(
        cli,
        "pcb",
        "drc",
        *opts,
        "--all-track-errors",
        "-o",
        "cut.rpt",
        "control/cut.kicad_pcb",
        expected=5,
    )
    result = (dest / "cut.rpt").read_text("utf-8-sig")
    if (
        result.count("[unconnected_items]") != 1
        or result.count("[track_dangling]") != 2
        or "CLKP_A" not in result
    ):
        raise SystemExit("Unexpected negative control; inspect cut.rpt.")
    print(f"OK: {dest / pcb} | disconnected control correctly rejected")


if __name__ == "__main__":
    main()
