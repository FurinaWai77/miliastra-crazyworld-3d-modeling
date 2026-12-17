# Getting Started From Scratch

从技能根目录运行命令，或给脚本传绝对路径。将成果放到用户项目的工作目录。

## First run

### 没装任何建模软件

只要能读取技能文本，就能给用户一份可照着搭的方案。写出主体轮廓、拆件数量、每组尺寸、放置关系和待验证项。需要图元清单时，复制[三件长凳](../examples/no-install/bench.json)的格式。位置按中心点填写，Y 向上。示例中两支脚从 0 到 0.38 m，座面底部在 0.38 m，座面顶部在 0.46 m。换尺寸后再核对接触。没有执行工具时在对话中给出完整 JSON，标明未导出、未验证。

| 想得到什么 | 最少需要 | 暂缺时能做什么 |
|---|---|---|
| 构思、原生图元草稿、手搭步骤 | 能读写文字的助手 | 纯对话也可给方案，按图判断另需看图能力 |
| 从图元清单或已有 request 导出 GIA 并回读 | 完整技能目录和 Python 3.10+ 标准库 | 保留组件清单。已有组件不需要再搜库 |
| 编辑、渲染基础图元，生成 WebGL 交互预览 | Blender 4.x / 5.x，可利用其自带 Python | 先导出可用的 GIA 或保留草稿。无须 Node 或插件 |
| 查本机预制件 | Python 3.10+ 和[任选一套库的索引](#asset-libraries) | 仅按[案例索引](scenic-prefab-recipes.md)给候选，标记未核实 |
| 原生预制件测量及真实形状预览 | Blender 4.x / 5.x、索引及对应的渊星网格或星构 GLB | 有目录可先查 ID。代理只能辅助布局 |
| 生成审阅拼图、绘画拟合或使用插件 | 仅安装下文列出的对应可选项 | 继续不依赖该工具的步骤 |

### Agent 如何给选择

先判断当前任务是否受影响。纯图元导出遇到缺库提示可以直接继续。需要或默认使用素材库而未检测到可用库时，按[选库提示](#asset-libraries)询问用户并推荐渊星。已指定库时直接按对应步骤处理。

只需从图元清单或已有 request 导出 GIA 时，先找现成解释器，确实没有才建议只装 Python。还要 `.blend` 或渲染时，先找 Blender，验证它自带的 Python 能否运行下方导出测试。通过后无需另装 Python。

> 你要的工程和 GIA 可以共用 Blender 自带的 Python。我可以从 Blender 官网下载便携版到项目的 `work/tools/`，验证后继续制作。你想这样做、指定已装的 Blender 路径，还是先拿免安装的图元清单？

按当前系统调整示例。安装、下载或登录前说明本次需要什么、取自哪里、安装到哪里，按用户授权执行。用户已经明确选择或授权时直接按范围做。终端不可用时提供对应手动步骤。不要从报错推断需要重装整套工具。

### 检查与安装顺序

1. Windows 用 `Get-Command py,python,python3,blender -ErrorAction SilentlyContinue` 查看候选，再试 `py -3 --version` 或 `python --version`。商店占位程序不算已验证。macOS、Linux 用 `python3 --version`。若已有 Blender，检查其版本目录下的 `python/bin`，直接调用其中的解释器验证版本。后续把示例中的 `python` 换成实际可用命令。
2. 若只缺 Python，获准后从 [Python 官方下载](https://www.python.org/downloads/) 选择受支持的 3.10+，或用系统包管理器安装。Windows 可先用 `winget show --id Python.Python.3.13 -e` 核对来源，再用 `winget install --id Python.Python.3.13 -e`。重新定位解释器，执行下方图元测试。不要对普通导出运行 pip。
3. 需要工程或渲染时，从 [Blender 官方下载](https://www.blender.org/download/) 选择兼容版本，已有便携版可直接指定 `BLENDER_BIN`。用下方 `blender-basic` 验证。基础图元无需安装渊星工具箱。
4. 只在需要时安装附加功能。拼图用 Pillow。折叠绘画按[绘画指南](folded-painting.md)选 Pillow、NumPy、SciPy 和有 C++17 能力的编译器。优先用项目虚拟环境，如 `python -m venv work/.venv` 后用该环境的解释器执行 `-m pip install Pillow`。插件模式另需与资源匹配的 `miliastra_ugc`。不要把 `bpy`、`mathutils` 当作此次缺库错误的 pip 依赖。
5. 验证后继续用户原来的任务。命令行和环境变量只影响当前进程及其子进程，换终端需重新指定。只要实际产物通过相应验证即可，无需把所有可选项装齐。

## Asset libraries

### 选库时先向用户说明区别

用户指定的库或路径优先。未指定时先检测现有库，渊星优先，星构备选。需要或默认使用素材库时，若已查路径没有命中、索引不可用或任务所需网格缺失，先核对已知路径。仍无可用库，必须向用户提问并等待选择。渊星列为首选并标明推荐，已指定库时直接询问该库的路径或修复方式。未经同意不下载、不切换、不改用纯图元。

> 已检查的路径里没有找到本次可用的素材库。推荐渊星工具箱，覆盖的游戏 ID 更多，需登录并确认「千星奇域 UGC 工具」权益。备选星构完整版约 1.51 GB，无需渊星账号。你想准备渊星（推荐）、提供已有素材库路径，还是使用星构完整版？

| 对比 | [渊星工具箱](https://ugc.seadp.cn/download) | [星构完整版](https://github.com/Crazyfourrrrrrrrrrr/XingGou/releases/tag/v0.4.0) |
|---|---|---|
| 适用情况 | 优先选用，特别是指定预制件、需要插件时 | 已有星构包，或希望不依赖渊星账号时 |
| 准备成本 | 由工具箱管理资源。下载量及账号权益以客户端为准 | v0.4.0 完整 ZIP 约 1.51 GB。源码版没有素材 |
| 搜索范围 | 实测 1.2.7 索引含 2,950 个 ID，含空模型 | 实测 2,996 个独立 GLB，按星构默认绑定取 2,367 个模型。其余 629 个未默认绑定，不能直接作为游戏预制件导出 |
| 预览与测量 | Blender 加几何库和贴图。默认无需启用插件 | Blender 加内置 glTF 2.0 导入器。使用 `use_plugin=False`，不支持渊星插件模式 |

两库均为第三方整理。数量会随版本变动，ID 相同也要复核尺寸、方向、材质和支点。**指定 ID 时先查该 ID 是否可用。** 缺项要说明并征求替代选择，不猜编号、不自动下载第二套库。使用本人有权使用的资源，素材保留在本机。

### Yuanxing

**渊星素材库获取步骤（Windows）**

1. 已有渊星素材库时直接[定位并验证](#verify-library)。否则从[渊星工具箱下载页](https://ugc.seadp.cn/download)获取安装器，说明安装位置，获准后安装。按提示登录，找到「千星奇域 UGC 工具」（Blender Tools，模块 `blender`）。
2. 确认账号有此模块的使用权益。具体领取方式、费用和可用版本以工具箱为准。需要登录、领取或付费时让用户自行处理，不代为购买。
3. 在该模块按提示准备 Blender 创作环境，同步素材目录、几何库和所需贴图。等环境显示已就绪后再检测。仅解压 Skill、安装 Blender 或下载单独的 JSON 都不能提供完整模型。
4. `official_prefab_blender_library.json` 提供索引。实测版本的网格文件为 `geometry-0.blend` 到 `geometry-3.blend`，基础贴图位于 `textures-light/`。按本机版本实际引用的文件检查。只缺贴图或网格时优先回工具箱补齐。

### XingGou

**星构素材库获取步骤**

1. 已有完整包时复用。否则先说明约 1.51 GB 的下载和解压位置，获准后从[星构 v0.4.0 发布页](https://github.com/Crazyfourrrrrrrrrrr/XingGou/releases/tag/v0.4.0)选择 `XingGou-0.4.0-full.zip`。对照同页 `XingGou-0.4.0-SHA256SUMS.txt` 校验。不要选 `source.zip`、教程或 GitHub 的源代码包。
2. 完整解压，保留 `XingGou/library/inventory.json`、`library/assets/` 和可选尺寸统计 `library/master-verification.json` 的相对位置。无需启动星构服务。可以把 `--library` 指向 `XingGou`、`library` 或 `inventory.json`。本技能不会自动扫描整盘寻找星构。
3. 查库使用 Python 3.10+。星构自带的运行时面向 Windows x64，使用前先验证解释器，也可直接用已有 Python。星构自身的网页预览与本技能生成的 Blender 工程分开。需要本技能测量或预览时，验证 Blender 的 glTF 导入器能加载目标 GLB。
4. 依据[星构的目录规则](https://github.com/Crazyfourrrrrrrrrrr/XingGou/blob/v0.4.0/core/catalog.py)，同一模型合并别名，取首个整数模板 ID。仅检索这些已绑定记录，不读取个人 `bindings.json`，不把本地字符串 ID 当游戏编号。尺寸统计不能确定支点。插件模式仅限渊星。

### Verify library

**定位已有素材并验证**

1. 运行 `python -B scripts/doctor.py --skip-blender-probe`。默认在用户目录、Windows 本地固定盘和常用应用目录的已知 YuanxingTools 布局中查找，不全盘递归。找不到只说明已查路径没命中。若已知自定义安装位置，直接给 `--library` 传工具安装目录、含 JSON 的文件夹或 JSON 完整路径。
2. 若用户只知道大致位置，在指定的安装目录内查找文件名。例如 PowerShell 中运行 `Get-ChildItem -LiteralPath 'D:\工具\渊星' -Filter official_prefab_blender_library.json -File -Recurse -ErrorAction SilentlyContinue | Select-Object -First 5 -ExpandProperty FullName`。把示例路径换为真实目录。常见相对位置为 `blender/versions/<版本>/<构建>/libraries/<编号>/library/`。
3. 明确路径的优先级为 `--library`、`MILIASTRA_ASSET_LIBRARY_ROOT`、自动查找。指定错误路径时先更正，或在当前 PowerShell 清除过期值 `Remove-Item Env:MILIASTRA_ASSET_LIBRARY_ROOT -ErrorAction SilentlyContinue` 后再试。跨工具最稳妥的是设置为直接含 JSON 的目录。

```powershell
$lib = 'D:\工具\渊星'  # 替换成实际位置。星构示例为 D:\工具\XingGou
$check = python -B scripts/doctor.py --library "$lib" --json | ConvertFrom-Json
$check.prefab_catalog
$check.native_meshes
if ($check.prefab_catalog.status -eq 'loadable') {
    $env:MILIASTRA_ASSET_LIBRARY_ROOT = $check.prefab_catalog.library_root
    python -B scripts/search_prefabs.py --id 20002184 --limit 1 --json
}
```

检查 `prefab_catalog.provider` 是否为所选的 `yuanxing` 或 `xinggou`。目录为 `missing` 时检查路径。`found` 且带错误时检查文件是否为空、损坏或格式不兼容。`loadable` 说明能查素材。`native_meshes.status` 为 `verified` 仅代表载入过一个网格样本。仍要检查目标 ID 的 `mesh_file_present` 并实际测量。星构的文件统计只覆盖默认绑定的 GLB。

测量与建模在同一终端使用上面的 `MILIASTRA_ASSET_LIBRARY_ROOT`。切换库后用 `prefab_bounds.py --backend native --refresh` 重新测量，为每个库使用独立的 `--out` 文件。把测量文件传给 `MiliastraSceneBuilder(bounds_path=...)`。示例的 `20002184` 是竹子，实际使用时换成用户所需 ID。

```powershell
if ($check.blender.status -eq 'verified' -and $check.prefab_catalog.status -eq 'loadable') {
    $out = "work/bounds-$($check.prefab_catalog.provider).json"
    & $check.blender.path --factory-startup --background --disable-autoexec --python-exit-code 1 --python scripts/prefab_bounds.py -- --backend native --ids 20002184 --refresh --out $out
}
```

### 验证纯 Python 交付

长凳示例用 `asset_kind: prop` 标记单体，自动导出 1 个静态元件和 3 个装饰物。多物件场景用 `scene`。先创建可写工作目录。命令中不需要指定任何素材路径。

```sh
python -B scripts/export_gia.py --components examples/no-install/bench.json --out work/bench.gia
python -B scripts/export_gia.py --backend prefab --verify work/bench.gia --compare examples/no-install/bench.json
```

## Check only the required capabilities

| Task | Check |
|---|---|
| Export or verify a GIA with a `.request` or native components | Run the [Python exporter](../scripts/offline_gia/使用说明.md) on the data. Use `--mode primitive-json` for a first-time smoke test. |
| Search for prefabs | Use `python -B scripts/search_prefabs.py --query "台阶" --limit 20`. Set `MILIASTRA_ASSET_LIBRARY_ROOT` or pass `--library` if discovery needs a path. |
| Edit Blender scenes, measure prefabs, or render | Resolve Blender below. Check the catalog and native display meshes as well if building with official prefabs. |
| Use the optional add-on | Check whether `miliastra_ugc` loads in the selected Blender installation. The native prefab preview and offline GIA routes work without it. |

For environment diagnosis use `python -B scripts/doctor.py --json`. Add `--skip-blender-probe` to check files without opening a scene in Blender. The report distinguishes `found` files, `loadable` modules or catalog, `verified` executable probes, and `missing` dependencies. For a prefab scene, inspect both `prefab_catalog` and `native_meshes`. A verified mesh probe loads one recorded sample, so also check `present_files` against `referenced_files` and the actual scene's native/proxy counts.

Use `BLENDER_BIN` / `--blender` for a custom Blender path, `MILIASTRA_ASSET_LIBRARY_ROOT` / `--library` for the [selected catalog](#asset-libraries), and `MILIASTRA_HOST_DIR` / `--host-dir` for the optional Yuanxing add-on. Confirm any fallback that changes the requested output.

## Resolve the Blender executable

Use the actual path from the doctor's `blender.path` field. These PowerShell examples also work when Blender is installed outside `PATH`.

```powershell
$blender = (python -B scripts/doctor.py --skip-blender-probe --json | ConvertFrom-Json).blender.path
if (-not $blender) { throw 'Set BLENDER_BIN to the path to blender.exe.' }
& $blender --version
```

Use `& $blender` in the PowerShell examples. On macOS/Linux, set `blender` to the detected path and invoke it with `"$blender"`. Place `--python-exit-code 1` before `--python` so a script exception gives the shell a failure code. Use `--factory-startup --background --disable-autoexec` for headless work on supplied files.

## Smoke-test the selected route

```powershell
# Python export only
python -B scripts/smoke_test.py --mode primitive-json
# Plugin-free Blender editing and export
python -B scripts/smoke_test.py --mode blender-basic
# Optional add-on APIs and populated prefab catalog
python -B scripts/smoke_test.py --mode blender-ugc
```

Use `--mode auto` for broad environment checks. Export probes use asymmetric sample data and verify static and grouped wire readback. Blender-based probes additionally check parent-child transforms and save/reopen behavior. Use `doctor.py` to check native display meshes. Verify the user's scene locally. The player reviews in-game behavior.

## Build a small scene

In a new working directory, save this as `build_example.py`. It uses one native primitive and needs only Python and Blender.

```python
import sys
from pathlib import Path

sys.dont_write_bytecode = True
skill_dir = Path(sys.argv[sys.argv.index("--") + 1])
sys.path.insert(0, str(skill_dir / "scripts"))
from scene_builder import MiliastraSceneBuilder, build_and_save

builder = MiliastraSceneBuilder("Example prop")
builder.box("prop", "Example block", -0.5, 0.5, -0.5, 0.5, 0.0, 1.0, [0.3, 0.6, 0.8, 1.0])
build_and_save(
    builder,
    blend_path="model.blend",
    request_path="model.request",
    gia_path="model.gia",
    asset_kind="prop",
    native_preview=False,
)
```

From that directory, set `$skill` to the absolute path of this skill and run the build and readback.

```powershell
$skill = 'C:\path\to\miliastra-crazyworld-3d-modeling'
$blender = (python -B "$skill/scripts/doctor.py" --skip-blender-probe --json | ConvertFrom-Json).blender.path
& $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python build_example.py -- "$skill"
python -B "$skill/scripts/export_gia.py" --verify model.gia --compare model.request
```

Open `model.blend` to inspect the block. The readback compares `model.gia` against `model.request`. For native library meshes, remove `native_preview=False` and [pass your measured bounds](./prefab-cheatsheet.md#measure-prefab-bounds-and-silhouettes) to the builder.

## Project layout

Keep inputs read-only. Keep the request, scripts, bounds, audit evidence and other supporting files in the working folder. Follow the [scene delivery rules](../SKILL.md#验证与交付). Reuse the project's existing layout when available.
