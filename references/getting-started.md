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
| 查本机全量预制件 | Python 和素材目录 JSON | 仅按[案例索引](scenic-prefab-recipes.md)给候选，标记未核实 |
| 原生预制件测量及真实形状预览 | Blender、目录和对应显示网格 | 有目录可先查 ID。代理只能辅助布局 |
| 生成审阅拼图、绘画拟合或使用插件 | 仅安装下文列出的对应可选项 | 继续不依赖该工具的步骤 |

### Agent 如何给选择

先判断当前任务是否受影响。纯图元导出遇到缺库提示可以直接继续。用户指定原生外形而只缺素材时，可以这样问：

> 你的电脑已经能导出 GIA，但我还没找到预制件库，暂时无法核实屋顶的真实形状。你想让我用已有素材路径、带你准备素材库，还是先出免安装的搭建方案？

只需从图元清单或已有 request 导出 GIA 时，先找现成解释器，确实没有才建议只装 Python。还要 `.blend` 或渲染时，先找 Blender，验证它自带的 Python 能否运行下方导出测试。通过后无需另装 Python。

> 你要的工程和 GIA 可以共用 Blender 自带的 Python。我可以从 Blender 官网下载便携版到项目的 `work/tools/`，验证后继续制作。你想这样做、指定已装的 Blender 路径，还是先拿免安装的图元清单？

按当前系统调整示例。安装、下载或登录前说明本次需要什么、取自哪里、安装到哪里，按用户授权执行。用户已经明确选择或授权时直接按范围做。终端不可用时提供对应手动步骤。不要从报错推断需要重装整套工具。

### 检查与安装顺序

1. Windows 用 `Get-Command py,python,python3,blender -ErrorAction SilentlyContinue` 查看候选，再试 `py -3 --version` 或 `python --version`。商店占位程序不算已验证。macOS、Linux 用 `python3 --version`。若已有 Blender，检查其版本目录下的 `python/bin`，直接调用其中的解释器验证版本。后续把示例中的 `python` 换成实际可用命令。
2. 若只缺 Python，获准后从 [Python 官方下载](https://www.python.org/downloads/) 选择受支持的 3.10+，或用系统包管理器安装。Windows 可先用 `winget show --id Python.Python.3.13 -e` 核对来源，再用 `winget install --id Python.Python.3.13 -e`。重新定位解释器，执行下方图元测试。不要对普通导出运行 pip。
3. 需要工程或渲染时，从 [Blender 官方下载](https://www.blender.org/download/) 选择兼容版本，已有便携版可直接指定 `BLENDER_BIN`。用下方 `blender-basic` 验证。基础图元无需安装渊星工具箱。
4. 只在需要时安装附加功能。拼图用 Pillow。折叠绘画按[绘画指南](folded-painting.md)选 Pillow、NumPy、SciPy 和有 C++17 能力的编译器。优先用项目虚拟环境，如 `python -m venv work/.venv` 后用该环境的解释器执行 `-m pip install Pillow`。插件模式另需与资源匹配的 `miliastra_ugc`。不要把 `bpy`、`mathutils` 当作此次缺库错误的 pip 依赖。
5. 验证后继续用户原来的任务。命令行和环境变量只影响当前进程及其子进程，换终端需重新指定。只要实际产物通过相应验证即可，无需把所有可选项装齐。

### 找不到 official_prefab_blender_library.json

这个文件是外部素材索引。仅解压技能或安装 Blender 不会生成它。已验证的一种来源是渊星工具箱准备的 Blender 素材环境。使用本人有权使用的安装与资源。没有素材时，先让用户选择是否按其工具提供方的流程准备或同步资源。不要单独下载来路不明的 JSON，也不要用空文件替代素材库。

1. 运行 `python -B scripts/doctor.py --skip-blender-probe`。默认在用户目录、Windows 本地固定盘和常用应用目录的已知 YuanxingTools 布局中查找，不全盘递归。找不到只说明已查路径没命中。若已知自定义安装位置，直接给 `--library` 传工具安装目录、含 JSON 的文件夹或 JSON 完整路径。
2. 若用户只知道大致位置，在指定的安装目录内查找文件名。例如 PowerShell 中运行 `Get-ChildItem -LiteralPath 'D:\工具\渊星' -Filter official_prefab_blender_library.json -File -Recurse -ErrorAction SilentlyContinue | Select-Object -First 5 -ExpandProperty FullName`。把示例路径换为真实目录。常见相对位置为 `blender/versions/<版本>/<构建>/libraries/<编号>/library/`。
3. 明确路径的优先级为 `--library`、`MILIASTRA_ASSET_LIBRARY_ROOT`、自动查找。指定错误路径时先更正，或在当前 PowerShell 清除过期值 `Remove-Item Env:MILIASTRA_ASSET_LIBRARY_ROOT -ErrorAction SilentlyContinue` 后再试。跨工具最稳妥的是设置为直接含 JSON 的目录。

```powershell
$lib = 'D:\工具\渊星'  # 改为本机实际安装位置或目录文件
$check = python -B scripts/doctor.py --library "$lib" --json | ConvertFrom-Json
$check.prefab_catalog
$check.native_meshes
if ($check.prefab_catalog.status -eq 'loadable') {
    $env:MILIASTRA_ASSET_LIBRARY_ROOT = $check.prefab_catalog.library_root
    python -B scripts/search_prefabs.py --query "石阶" --limit 3
}
```

目录为 `missing` 时检查路径。`found` 且带错误时检查文件是否为空、损坏或格式不兼容。`loadable` 说明能查素材。网格文件数不足时按原目录结构同步所需文件。`verified` 仅代表实际载入过一个网格样本，仍要核对场景使用的 ID。只需查目录时无需等网格就绪。

### 验证纯 Python 交付

下列示例从随附 JSON 导出。先创建可写工作目录。命令中不需要指定任何素材路径。

```sh
python -B scripts/export_gia.py --components examples/no-install/bench.json --out work/bench.gia
python -B scripts/export_gia.py --verify work/bench.gia --compare examples/no-install/bench.json
```

## Check only the required capabilities

| Task | Check |
|---|---|
| Export or verify a GIA with a `.request` or native components | Run the [Python exporter](../scripts/offline_gia/使用说明.md) on the data. Use `--mode primitive-json` for a first-time smoke test. |
| Search for prefabs | Use `python -B scripts/search_prefabs.py --query "台阶" --limit 20`. Set `MILIASTRA_ASSET_LIBRARY_ROOT` or pass `--library` if discovery needs a path. |
| Edit Blender scenes, measure prefabs, or render | Resolve Blender below. Check the catalog and native display meshes as well if building with official prefabs. |
| Use the optional add-on | Check whether `miliastra_ugc` loads in the selected Blender installation. The native prefab preview and offline GIA routes work without it. |

For environment diagnosis use `python -B scripts/doctor.py --json`. Add `--skip-blender-probe` to check files without opening a scene in Blender. The report distinguishes `found` files, `loadable` modules or catalog, `verified` executable probes, and `missing` dependencies. For a prefab scene, inspect both `prefab_catalog` and `native_meshes`. A verified mesh probe loads one recorded sample, so also check `present_files` against `referenced_files` and the actual scene's native/proxy counts.

Use `BLENDER_BIN` / `--blender` for a custom Blender path, `MILIASTRA_ASSET_LIBRARY_ROOT` / `--library` for the folder holding `official_prefab_blender_library.json`, and `MILIASTRA_HOST_DIR` / `--host-dir` for the optional `resources/host` with the add-on. When a route's prerequisite is unavailable, use a compatible route for the requested output or clarify a fallback that would change it. Installing software and signing in require authorization.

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

Use `--mode auto` for broad environment checks. Export probes use asymmetric sample data and verify static and grouped wire readback. Blender-based probes additionally check parent-child transforms and save/reopen behavior. Use `doctor.py` to check native display meshes. Verify the user's scene and any requested in-game behavior separately.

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

Open `model.blend` to inspect the block. The readback compares `model.gia` against `model.request`. For a prefab build, remove `native_preview=False` and [pass your measured bounds](./prefab-cheatsheet.md#measure-prefab-bounds-and-silhouettes) to the builder.

## Project layout

Keep input files read-only, store build scripts, bounds caches and intermediate checks in a working folder, and put only requested final files in the deliverables folder. Reuse the project's existing layout when available.
