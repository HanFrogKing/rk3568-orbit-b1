# ORBIT B1 · RK3568 核心板

**如果不沿用原厂 PCB 走线，怎样把 RK3568 和一颗 4 GB LPDDR4X 之间的 71 条信号线接通？** 这个仓库保留了从焊球映射、器件布局、寻路到 KiCad 回读检查的全过程。你可以直接看板，也可以在新目录里重新运行布线程序。

[整板布线](docs/images/overview.png) · [12 层分解](docs/images/layers.png) · [连接图 PDF](docs/connectivity.pdf) · [100 个底板焊盘](reports/Pinout_100.csv) · [设计评审](docs/review.md) · [复现实验](tools/README.md)

![ORBIT B1 正反面装配渲染，主控旋转 45 度，底面有去耦与三排底板焊盘](docs/images/assembly.png)

> **仅用于布局布线研究，不能直接投板。** 上图为三维渲染，不是实物照片。未打样、未上电，未完成阻抗、SI/PI、时序、启动和可制造性验证。原理图是与 PCB 同源的连接图，不能独立证明电路设计正确。

## 先看一根线

1. 下载整个仓库并解压，用浏览器打开本地的 [`viewer/index.html`](viewer/index.html)。查看器内置板数据，不需要服务器或 KiCad。GitHub 文件页只显示源码，不会运行它。
2. 选择 **DDR 区**，搜索 `CLKP_A`。从主控 `U1.B4` 出发，线路在顶层扇出，经过过孔转到 **L10 / In9.Cu**，再回顶层接入内存 `U2.J8`。滚轮缩放，拖动平移，按 `Esc` 取消高亮。
3. 对照 `CLKN_A`（`U1.A4 → U2.J9`）。两根线的平面长度分别为 **11.245429 mm** 和 **11.374612 mm**，相差 **0.129183 mm**。这是铜线中心线的几何差，不含过孔高度和封装内部路径，也不是时延差。[差分对明细](reports/pairs_11.csv)
4. 想编辑时，用 **KiCad 10** 打开 [`hardware/RK3568_Orbit_B1.kicad_pro`](hardware/RK3568_Orbit_B1.kicad_pro)。保留整个 `hardware/` 目录；符号、封装和 3D 模型均使用项目相对路径。在 PCB 编辑器中按 `Alt+3` 查看装配。

## 为什么把主控斜放 45°？

RK3568 的 DDR 焊球分布在相邻两侧。把 U1 顺时针旋转 45°，两侧焊球就能同时朝向内存。再将 U2 逆时针旋转 90°，中心右移 1.30 mm，让两个通道左右展开。这样做占用了更多横向空间，eMMC 和 PMIC 就分别靠主控右、左两条斜边布置。

![整板信号走线、LPDDR4X 与 eMMC 局部放大](docs/images/overview.png)

| 项目 | B1 工程中的实现 |
|---|---|
| 板框与铜层 | 56 × 54 mm，名义板厚 1.60 mm；L1、L3、L10、L12 走信号，L2、L11 为地，L4–L9 分配电源 |
| 主控与存储 | RK3568，636 球；4 GB LPDDR4X，双 Rank；32 GB eMMC，8 位总线 |
| 电源 | RK809-5、SY8089AAC、TCS4525；假设由底板提供稳压 3.3 V |
| 底板接口 | 自定义 J1 / J2 / J3，32 + 32 + 36 个背面焊盘；未包含底板，不能与其他核心板直接互换 |
| 连接规模 | 209 个原理图位号，另有 4 个机械孔；1,576 个电气焊盘中 1,247 个属于 213 个功能网络，329 个单独标为 NC |
| 铜线与过孔 | 2,785 段走线，1,209 个贯通孔；71 条 DDR 信号中 8 条在顶层直达，63 条各用两个过孔 |

[信号层图版](docs/images/layers.png) · [电源与地平面](docs/images/planes.png) · [器件清单（研究用）](reports/BOM_study.csv) · [eMMC 路径](reports/eMMC_paths.csv) · [焊盘与网络](reports/pads.csv)

## 怎么确认没有漏接？

从保存后的 PCB 回读铜线、过孔和焊盘，对比原理图 XML 网表；再在**单独的副本**中删去 `CLKP_A` 的一段 9.2 mm 走线，确认检查器确实能报告断线。正式工程没有这处改动。

| 检查项 | 结果 | 记录 |
|---|---|---|
| KiCad 10.0.4，重新填铜并核对原理图 | 0 违规、0 未连接、0 原理图一致性问题 | [DRC](reports/DRC_parity.rpt) |
| 原理图 ERC | 0 错误、0 警告；引脚按 passive 建模，不判断驱动方向和供电关系 | [ERC](reports/ERC.rpt) |
| 逐网端点 | 213 个功能网络与 329 个 NC 均与 XML 网表一致 | [节点对照](reports/symbol_pcb_match.csv) |
| DDR 铜线拓扑 | 71/71 条连接至指定焊球，各有两个端点且无分支 | [逐线数据](reports/signals_71.csv) · [长度分组](reports/length_checks.csv) |
| 故意断线的副本 | 1 处断连、2 个悬空线端，符合预期 | [负对照](reports/negative_control.rpt) |

**仍需解决的风险：** 0.12 mm 通孔与 1.60 mm 板厚对应约 13.3:1 的纵横比；[95 个孔的中心落在贴片焊盘内](reports/via_in_pad.csv)。背面有器件，底板需要避让。电源时序、DDR 初始化、复用配置、阻抗及回流路径还需独立复核。完整边界见[设计评审](docs/review.md)。

## 复查与重建

在仓库根目录执行。第一条只需要 Python 标准库，第二条需要可调用的 KiCad 10 命令行工具。两者都不会改写原板。

```sh
python tools/check.py
python tools/check.py --kicad-cli
```

需要重建原理图、重新寻路或重做断线对照时，见 [tools/README.md](tools/README.md)。离线查看器、图版和报告都是保存时的快照，手工改板后不会自动更新。

## 资料来源

本项目是一次 AI 辅助的独立 PCB 布局布线实验。B1 沿用本项目 A1 阶段自行求解的 DDR 几何；原厂及第三方原理图、球表、封装线长和器件手册用于核对端点与约束，**没有导入或描摹原厂或第三方 PCB 的布局、走线或 Gerber**。仓库只保留本项目工程、计算输入、程序和检查记录，不附原厂资料包。参见[资料名称、取用范围与摘要](docs/sources.csv)。
