# B1 复现与验证

[返回项目首页](../README.md) · [设计评审](../docs/review.md) · [原始检查记录](../reports/)

只看或编辑 PCB 时，直接打开 `hardware/` 中的 KiCad 工程即可。以下命令都在仓库根目录执行。脚本不下载工具，不更新跟踪中的板文件，也不连接硬件。

## 1. 核对已提交的版本

```sh
python tools/check.py
python tools/check.py --kicad-cli
```

第一条用 Python 标准库核对板文件与查看器、评审文档中的 SHA-256，检查库和模型引用，并把 CSV 焊盘集合与 XML 网表重新比对。它检查的是 **B1 快照**，不能替代重新运行设计规则检查。第二条把 `hardware/` 复制到临时目录后，运行 KiCad DRC（回填、全部线段与原理图一致性）及 ERC。若 CLI 不在 `PATH` 中，可使用 `--kicad-cli "完整路径"`。

## 2. 在新目录重建

已在 Windows、Python 3.13、KiCad 10.0.4 验证。主 Python 环境需要 Pillow；KiCad 自带的 Python 需要能 `import pcbnew`。3D 字样默认用 `consolab.ttf`，可通过 `ORBIT_FONT` 指向可用的等宽字体。运行前确认两个解释器，不要把通用 Python 当作 KiCad Python。

以下为 PowerShell 示例。将 `KICAD_CLI` 改为本机的可执行文件路径；若 KiCad 的 Python 不在同目录下，用 `KICAD_PYTHON` 或 `--kicad-python` 指定。每次运行使用一个**不存在的**输出目录。

```powershell
$env:KICAD_CLI = (Get-Command kicad-cli).Source
$env:KICAD_PYTHON = Join-Path (Split-Path $env:KICAD_CLI) 'python.exe'
python tools/rebuild.py --out out/snapshot
```

默认使用保存的 `fixed.json`、`route.txt` 和 `wide.json`。如果还希望重新求解 B1 的 722 项布线任务，需要 NumPy、SciPy，以及能编译 C++17 的 `g++`（本次使用 MinGW-w64，含 `bits/stdc++.h`）：

```powershell
python tools/rebuild.py --reroute --out out/rerouted
```

**重算边界：** 两种模式都从本项目 A1 的 `a1.json` 读取 DDR 既有几何，不会重新设计 A1。`--reroute` 先预布 HDMI / USB，剩余任务在 0.05 mm 栅格上求解，再加宽局部铜线并补地孔。722 是路由任务数，包含扇出、分支和连到平面的任务，并非独立网络数。

## 3. 读结果

| 输出目录中的路径 | 用途 |
|---|---|
| `build/` | 新的 KiCad 工程、库和 3D 模型 |
| `Orbit.html`、`connectivity.pdf` | 离线查看器和 A0 连接图 |
| `parity.rpt`、`erc.rpt` | 正常设计的检查报告，非零退出会终止流程 |
| `records/` | 16 份 CSV，含逐网对照、线长、回流地孔、参考面投影与盘中孔 |
| `control/cut.kicad_pcb`、`cut.rpt` | 专门断开 CLKP_A 的负对照。预期 KiCad 返回 5，报告 1 处断连和 2 个悬空线端 |

同机复核时，快照重建与重新寻路分别生成的 16 份 CSV 均与 `reports/` 中的对应文件逐字节一致。PCB 内部 UUID、填充多边形与排序、文本换行和时间戳可能变化，不能用重建后的整个 PCB 文件哈希判断几何等价。`tools/check.py` 检查的是仓库交付的原版，而不是 `out/`。

## 4. 代码与坐标

- [`geom.py`](generator/geom.py)、[`design.py`](generator/design.py)：由 `soc636.csv`、`ddr71.csv`、`a1.json` 建立焊球、布局与网络。局部坐标原点为 U1.A1，右、下为正；加 `(145, 95)` 得 KiCad 绝对坐标，加 `(28, 18)` 得相对板框左上角坐标，单位 mm。
- [`pair.py`](generator/pair.py)、[`mesh.cpp`](generator/mesh.cpp)、[`run.py`](generator/run.py)：固定差分对、建立障碍及任务、按优先级求解。`order.json` 保存任务排序调整，`fail.txt` 应为空。
- [`copper.py`](generator/copper.py)、[`widen.py`](generator/widen.py)、[`clean.py`](generator/clean.py)：汇总铜线与通孔，局部加宽、添加地孔并去除同网重叠段。
- [`schematic.py`](generator/schematic.py)、[`pcb.py`](generator/pcb.py)、[`models.py`](generator/models.py)：生成连接图、板文件、项目库和简化 3D 外形。
- [`read.py`](generator/read.py)、[`check.py`](generator/check.py)、[`plane.py`](generator/plane.py)、[`audit.py`](generator/audit.py)、[`vip.py`](generator/vip.py)：回读板文件并检查端点、长度、线距、地平面投影和孔心落盘。
- [`broken.py`](generator/broken.py)、[`viewer.py`](generator/viewer.py)：制作断线副本，或把板数据嵌入查看器。

请从 `tools/rebuild.py` 启动，不要在跟踪中的 `tools/generator/` 下直接运行生成步骤。重建程序会先把脚本与输入复制到输出目录，所有中间文件留在那里。`reports/schematic_netlist.xml` 中的本机源路径已替换为仓库相对路径，不改变网络数据。
