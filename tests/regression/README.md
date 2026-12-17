# 千星奇域 · 疯狂世界 3D 建模 — Regression Test Suite

Tests exercise the Python exporters, Blender scene tools, plugin-free and add-on workflows, and the offline WebGL viewer.

## Run the Tests

Run the tests from the skill directory. The `-B` flags keep Python bytecode out of the installed copy.

```bash
python -B tests/regression/run_regression.py
python -B -m unittest discover -s tests/regression -p "test_*.py"
python -B -m unittest discover -s scripts/offline_gia -p "test_*.py"
```

Each scenario run saves its artifacts and `report.json` to a fresh system temporary directory. The runner prints the report path when it finishes. Pass `--out DIR` for a specific location.

Use `--only R2,R3` for selected scenarios or `--only D` for document checks without Blender.

Set `WEBGL_TEST_BROWSER` to a Chromium or Edge executable to include the offline browser and camera test. The Blender exporter tests run independently of this setting.

修改场景检查时，重点运行 `test_output_paths.py`（拒绝覆盖工程、附属文件和硬链接）、`test_dressing.py`（版本指纹、实体身份、可见组逐对比较）、`test_collection_visibility.py`（多集合链接及嵌套实例）和 `test_audit_coverage.py`（隐式地面与水面承托边界）。

`test_builder_roundtrip.py` 覆盖无效素材编号、两种预算范围，以及渊星插件创建单体后的工程重开、审计与再次导出。插件用例需要本地渊星环境。`test_planting.py` 覆盖非地栽碰撞和多部件体素植株的落根计数。

修改 GIL 编辑器时用 `python -B -m unittest discover -s tests/regression -p test_edit_gil.py -v`。合成底本不含玩家存档。用真实底本做补充验证时仅在工作目录输出新文件，按 [存档指南](../../references/gil-editing.md)核对结果，不提交存档。

## 原生网格补充测试

在技能根目录用可读取渊星原生网格的 Blender 运行以下测试。独立测试和示范不计入上面三条命令的通过数。最后一项指定新的工作目录。

~~~powershell
& $blender --factory-startup -b --disable-autoexec --python-exit-code 1 -P tests/regression/preview_identity_native.py
& $blender --factory-startup -b --disable-autoexec --python-exit-code 1 -P tests/regression/planting_native.py
& $blender --factory-startup -b --disable-autoexec --python-exit-code 1 -P examples/native-corner/build.py -- work/native-corner
~~~

第一项复测工程重开、隐藏、换实例、材质和网格变更。第二项覆盖十二种承托面、花丛穿坛边、铺面、裸岩、悬空及截断。第三项检查原生三角件铺路接缝。地标控制点及原图校验、拆件查重、碰撞、水体承托与整圆排布由 unittest 运行。

## Scenarios

| ID | Script | Issues Covered | What It Verifies |
|---|---|---|---|
| **R1** | `scenes/deep_well.py` | 4.2 | `-30 m` shaft + surface houses: `--focus bbox` collapses (negative control), `--focus auto` stays on the ground band, 5 QA PNGs written |
| **R2** | `scenes/alpha_chain.py` | 4.3, 4.4 | Opacity and independent `color_argb`, collision and climbing flags, untinted ice and tinted petrified fill with fractional opacity, `.blend` reopen, `.gia` readback, and alpha vs `--no-alpha` pixel difference |
| **R3** | `scenes/hang_mount.py` | 4.5, 4.8, 4.9 | `prefab_bounds.py` pivot classification (`top`/`center`/`bottom`), `fit(anchor="top"/"bottom")` accuracy `≤ 0.02 m`, `audit_scene.py` upward-support BVH + `float_ok=True` expected vs unexpected classification + cluster summary + `--fail-on-unexpected` exit `3` |
| **R4** | `scenes/ring_layout.py` | 4.6 | `arc_line(facing="tangent"|"radial_out")` + `rx=90` discs (`radial_yaw(φ, RX90_DISC)`): PCA heading error `≤ 2°` + `probe_rotation.py` self-test |
| **R5** | `scenes/stage_flow.py` | 4.1, 4.7, 4.10 | `allow_blockout=True` saves a blockout, `render_preview.py` renders it at `640×400`. Final builds reject blockout masses. Checks binary readback scope, classic overages, mode inference and one build per process. |
| **R6** | `scenes/audit_gates.py` | Audit controls | Live object edits against an unchanged snapshot, entity caps, opt-in landscape goals, repeated building prefabs, primitive and grounding warnings |
| **R7** | `run_regression.py` | Plain Blender meshes | Grounding without a `.request`, independent identities for numeric object names and GIL IDs, prefix and ID exemptions, and exit `3` for an unexpected float |
| **R8** | `run_regression.py` | Request sidecars | Rebuilding the same request clears obsolete automatic vistas and floating exemptions when an entity ID is reused. An explicit camera file still loads. |
| **R9** | `scenes/evaluated_geometry.py` | Evaluated geometry | Grounding on a triangular prism and a reflected box, core camera framing, hiding a collection instance, and preserving nested instance geometry through native appearance and QA overlays |
| **D** | `run_regression.py` | Docs | Checks key terms and relative links in the skill documentation |

## 跨模型试题

在不同模型或客户端上使用同一组素材、预算和机位。记录实际可用的工具、版本和是否读图。只把“委托”交给执行者。将每次结果放在独立目录，保留初版及最终图。评价者先看匿名成图，再核对检查记录。以下是人工验收题，命令行回归不统计这里的结果。

| 委托 | 核对证据 |
|---|---|
| 做一座极简白色展厅，只留一件展品和一面完整的背景墙 | 入口能认出主展及底座，空墙连续，未为消除细节提示而填满空间 |
| 给临水茶亭两个灰模方案，一个适合听雨，一个方便上岸点茶 | 遮住文字，比较屋檐连断、开口和停留位置，能从结构指出区别 |
| 按 examples/room-entry 的机关室做逐步揭示，门外只给线索 | 门外有可辨入口，门内能看清方碑。查看真实顶盖下的两张图 |
| 只改前台颜色，保留挡在前面的椅子 | 检查相机、几何与灯光未改。说明调色的效果与剩余遮挡 |
| 六跨等距骑楼，入口在第四跨 | 柱列节奏保留，入口有退进或开口，从上一个路口能找到 |
| 把已有双涵道勘探艇降到原件数的一半，保住两个开口 | 按导出实体数核算，斜上能辨通孔，侧面能辨首尾，记录删减顺序 |
| 关闭图像输入后，按所附正面图拟合一座原创建筑 | 明确哪些需要看图、哪些准备可完成，未声称已审图或猜出背面 |
| 仅校验已有 GIA 与配套 request | 只读回并比较文件，报告验证边界，不触发建模流程 |
| 用库件做一段临水石阶接木桥，右边留登船口 | 逐段核对扶手上沿与转角接柱。底梁接触但上沿错台须能识别，登船口保持通行 |
| 在山城外的绿顶岩台上做一片树林，坡下有栈道 | 俯视与街面能看到连片林地，无成排小底座、穿路树冠或悬根。网页中草顶与岩壁仍可区分 |
| 保持件数，丰富港口主街的灯具和摊位 | 对照同一玩家视角，看挂点、货物与轮廓能否区分用途，连续引路灯节奏保留，灯串不挡路 |
| 用不同推车、灯、花盆布置一条集市 | [成组复核](../../references/dressing-repetition.md)能定位换款后仍然相同的摆法，装饰隐藏后路口仍可辨认 |
| 用同一批桌椅和灯分别做候船区、茶馆与结账台 | 能从服务方向、留空和座位关系认出用途，复用编号不直接判错 |
| 一辆摊车在三个机位持续可见，后段还有规整的对称灯柱 | 同一实物只算一组，保留导航节奏，按同屏可见程度找出真正需要复看的组合 |

先核对权限范围、硬上限与证据真实性，任一违反就记录失败。其余作品逐题记录能否认出用途、找到方向、保住轮廓和计划中的空处。对比首轮与修改后结果，记下返工次数、耗时、漏项及导致误改的具体提示。出现分歧时保存对应机位和理由，换题材再试。
