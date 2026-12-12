from pathlib import Path
import shutil, pcbnew as k

p = Path("build/RK3568_Orbit_B1.kicad_pcb")
b = k.LoadBoard(str(p))
c = Path("control")
c.mkdir(exist_ok=True)
q = c / "cut.kicad_pcb"
shutil.copy2(p.with_suffix(".kicad_pro"), q.with_suffix(".kicad_pro"))
shutil.copy2(p.parent / "fp-lib-table", c)
shutil.copytree(p.parent / "Orbit.pretty", c / "Orbit.pretty", dirs_exist_ok=True)
tr = max(
    (t for t in b.GetTracks() if t.GetNetname() == "CLKP_A" and not isinstance(t, k.PCB_VIA)),
    key=lambda t: t.GetLength(),
)
print(tr.GetNetname(), tr.GetLayer(), tr.GetLength() / 1e6)
b.Remove(tr)
assert k.SaveBoard(str(q), b)
