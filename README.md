<p align="center">
  <img src="assets/crazyworld-header.gif" width="300" alt="坨坨雷吃钉子">
</p>

<h1 align="center">疯狂世界 · 千星奇域 3D 建模 Skill</h1>

<p align="center">
  <a href="assets/gallery/cat-battleship.png"><img src="assets/gallery/cat-battleship.png" width="100%" alt="猫猫战舰"></a><br>
  <a href="assets/gallery/island-city.png"><img src="assets/gallery/island-city.png" width="49.5%" alt="海岛城邦"></a>
  <a href="assets/gallery/hilltop-pavilion.png"><img src="assets/gallery/hilltop-pavilion.png" width="49%" alt="吴山天风"></a><br>
  <a href="assets/gallery/harbour-night.png"><img src="assets/gallery/harbour-night.png" width="100%" alt="维港夜景"></a>
</p>

<p align="center">
  以疯狂世界之名，用一句话描述你想要的道具、建筑、场景或图案。<br>
  让能读取本地文件并运行命令的 AI 助手，结合《原神》千星奇域（Miliastra Wonderland）的<b>官方预制件和可上色图元</b>，搭出布局合理、轮廓鲜明、细节耐看的 3D 场景或 2D 图案。<br>
  从单件道具到整座小镇，技能会用<b>实测尺寸、可复用组合和多机位检查</b>打磨细节，让街道走得通，构件接得上，场景从不同角度都经得起看。<br>
  支持交付<b>可编辑的 Blender 工程、经过回读校验的 GIA，以及可离线旋转查看的网页预览</b>，方便继续修改、分享和在千星编辑器里试用。
</p>

<p align="center">
  欢迎加入 QQ 群 <b>1076787173</b>，分享建模案例和使用反馈。入群验证请填写「疯狂世界skill」。<br>
  感谢渊星工具箱为本技能提供灵感。
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Blender-4.x%20%7C%205.x-F5792A?logo=blender&logoColor=white" alt="Blender 4.x / 5.x">
  <img src="https://img.shields.io/badge/Agent%20Skill-%E4%BB%BB%E6%84%8F%20AI%20%E5%8A%A9%E6%89%8B-555" alt="Agent Skill：任意 AI 助手">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-blue" alt="GPL-3.0"></a>
</p>

<p align="center">
  <a href="#为什么用它">为什么用它</a> ·
  <a href="#功能">功能</a> ·
  <a href="#编辑已有的关卡存档">编辑关卡存档</a> ·
  <a href="#环境要求">环境要求</a> ·
  <a href="#安装">安装</a> ·
  <a href="#快速上手">快速上手</a> ·
  <a href="#目录结构">目录结构</a> ·
  <a href="#许可">许可</a>
</p>

---

**没装 Python、Blender 或素材库也能开始。** 让 AI 读 [SKILL.md](SKILL.md) 后直接说想做什么。只用文字就能拿到搭建方案和图元清单。需要文件时，Agent 会检查当前任务所需的工具，让你选择免安装方案、补装所需工具或指定已有路径。

> 可以这样说：“帮我用基础图元做一张长凳。先给我能继续导出的 JSON。如果我的电脑缺软件，请告诉我有哪些选择，等我决定再安装。”

[免安装长凳示例](examples/no-install/bench.json) · [首次使用与缺依赖处理](references/getting-started.md#first-run)

**要用游戏里的建筑、树木和道具？** 默认先检测本机素材库，优先使用渊星，星构作为备选。未找到可用库时，助手会先询问你并推荐渊星。也可以直接指定已有库的路径。纯图元任务可跳过选库。

| 素材库 | 如何获取 | 适合什么情况 |
|---|---|---|
| [渊星工具箱](https://ugc.seadp.cn/download)（优先） | 按提示登录，找到「千星奇域 UGC 工具」，确认权益并准备 Blender 创作环境 | 要找特定预制件，或需要插件功能。实测版本含 2,950 个预制件 ID |
| [星构 v0.4.0 完整版](https://github.com/Crazyfourrrrrrrrrrr/XingGou/releases/tag/v0.4.0)（备选） | 下载约 1.51 GB 的 `XingGou-0.4.0-full.zip` 并解压，指定 `XingGou` 目录，无需渊星账号 | 适合使用已有 GLB 素材。2,996 个独立模型中，本技能使用默认绑定游戏 ID 的 2,367 个 |

两套库任选其一。查名称和编号用 Python 3.10+，在本技能中测量和预览模型还需 Blender 4.x / 5.x。[选择、安装和验证素材库](references/getting-started.md#asset-libraries)

完整三维场景须通过[全部适用的本地验收](SKILL.md#验证与交付)后交稿。游戏内实测由玩家自行审核。常规三维建模交付以下成品。

| 文件 | 说明 |
|---|---|
| `.blend` | Blender 工程，可以继续手动修改 |
| 精选截图 | 通常 3–5 张，展示成品全景、玩家视角和关键细节 |
| `.gia` | 可导入千星编辑器的资产文件，支持自定义静态元件或独立静态实体，交付前在本机回读校验 |
| `preview.html` | 单文件 WebGL 预览，双击离线打开，自动加载内嵌模型 |

源清单 `.request`、分离模型、检查记录和制作过程文件保留在工作目录。需要直接改动已有地图时，可指定原始 `.gil` 文件，按[关卡存档编辑流程](#编辑已有的关卡存档)另存一份修改后的副本。

## 为什么用它

直接让 AI 搭场景，常见结果是：一排排一模一样的房子、平铺在同一高度的屋顶、悬空或穿模的物件、走不通的道路。这个 Skill 把千星场景的制作经验写成规则和检查工具，让 AI 在交付前自己发现并修正这些问题。

- **降低素材重复度，尤其是建筑。** 先挑选多种建筑预制件或拼装变体，同一建筑预制件默认最多使用两次，且不相邻、不同框。素材不够时改造成不同变体（加侧翼、门廊、换屋顶或立面），而不是简单旋转复制。审查脚本会自动标出重复使用的建筑。
- **整体布局有层次。** 先规划地形轮廓、高低台地、主干道和视线焦点，再放建筑。用地标建筑拉开天际线，用连续的山体和崖壁收住背景，把细节预算集中在主视角和街巷。
- **观景构图有主次。** 从玩家站位安排主景、框景和留白，把植被、灯具与道具按地形或用途成组。同机位对比布景前后，检查主景、活动区、地面过渡和通行空间。[观景选材](references/scenic-composition.md) · [装饰验收](references/decoration-review.md)
- **尺度和细节贴近玩家视角。** 以角色身高为基准控制门洞、街宽和台阶尺寸，在屋檐、街巷和码头补上灯笼、摊位、植被等生活细节。
- **几何问题排查。** 审查脚本筛出可能悬空、穿模和共面闪烁的位置。在本地复核这些位置、碰撞配置和通行净空，修复并复查实际缺陷。玩家自行审核游戏内碰撞、攀爬和通行。
- **多角度渲染复核。** 生成俯视、平视和指定机位的预览图，并验证单文件 WebGL 预览能离线打开和操作。
- **按图还原先查图、再比对。** 建模前按允许范围搜集并实际查看参考图，记录各图能确认的细节。白模或修改前的模型、交付成品分别与目标图同机位或同裁切对照。[参考图工作流](references/scene-craftsmanship.md#reference-driven-layouts)

具体规则见 [大场景布局指南](references/macro-worldbuilding-guide.md)、[场景制作规范](references/scene-craftsmanship.md) 和 [几何与视觉检查](references/geometry-and-visual-qa.md)。

## 功能

完整新场景通常从 500 件估算，按画面、玩法与上限调整。现代城市风默认用千星原生的 3D 基础图形搭建。[预算与导出模式](references/routes-and-capabilities.md#budget-and-export-mode)

[造型设计](references/shape-language.md) · [光影与环境](references/lighting-and-atmosphere.md) · [同机位正反例](references/art-comparisons.md) · [主景遮挡诊断](references/visibility.md)

![同一展馆入口，左侧展板遮住红色圆盘，右侧只移动展板。下两行分别复看灰阶与局部。](assets/gallery/entry.webp)

- **预制件拼装**：从本机的千星素材库挑选官方预制件，按实测尺寸和支点拼出道具、建筑、地形和关卡。参见 [预制件查找与测量](references/prefab-cheatsheet.md)。
- **基础图元建模**：用长方体、球体、圆柱等千星原生图元组合出自定义造型，也能与预制件混用。参见 [基础图形与装饰](references/primitive-building-and-dressing.md)、[场景提示词](references/primitive-scene-prompts.md) 和 [Blender 建模示例](references/getting-started.md#build-a-small-scene)。
- **像素画**：根据文字描述或像素图，用原生图元逐格拼出平面图案，适合做图标、招牌和墙画。参见 [像素画流程](references/2d-primitive-art.md)。
- **几何拟合**：根据一张参考图，用矩形、圆、椭圆等形状逐层逼近轮廓和色块，再转换成原生图元。参见 [几何拟合流程](references/2d-primitive-art.md#reproducible-bounded-geometric-fitting)。
- **折叠纸雕**：分层拟合画面，再把背景、地面和竖立主体投影到对应平面，从指定角度复原画面。参见 [折叠纸雕流程](references/folded-painting.md)。
- **检查与导出**：回读 `.gia` 中的物件、变换和外观字段，确认与场景数据一致。修改已有场景时，可在支持范围内保留原文件结构。参见 [GIA 导出说明](scripts/offline_gia/使用说明.md)。

### 导出可重复摆放的静态元件

把家具、雕塑、单幅画或单栋建筑作为一个整体制作时，**1–999 个零件默认导出为一个自定义静态元件**。技能用空模型 `10005018` 作主体，把所有零件挂为装饰物，保留各自的相对位置、旋转、缩放、颜色、材质和碰撞设置。例如，[长凳示例](examples/no-install/bench.json)由一块座板和两条支腿组成，导入后可以整张摆放。

超过 999 件的单体默认保留全部零件，按独立静态实体导出。街区、小镇等多物件场景即使件数较少，也默认分别导出。手写清单时，在顶层用 `asset_kind` 标明 `prop`、`building` 或 `single`。未标记的清单按场景处理。详见[静态元件导出与回读](scripts/offline_gia/使用说明.md#static-prefab)。

### 编辑已有的关卡存档

**只有明确要求修改 `.gil` 时，助手才会写入关卡副本。** 普通建模和导出 `.gia` 不会改动存档。你也可以只让助手按名称查找物件，查看实体 ID、坐标和朝向。

| 想做什么 | 操作 | 副本中的结果 |
|---|---|---|
| 把一栋房子存入元件库，稍后自行摆放 | `gil-prefab` | 添加一个静态元件，场景中的物件保持原位 |
| 把同一张长凳放在多个位置 | `gil-place` | 创建一个静态元件，按指定坐标和朝向摆放一个或多个实例，共用同一元件 |
| 把整条街的布景放入关卡 | `gil-scene` | 按清单中的世界坐标逐件添加独立静态实体 |
| 移动或转向已有的静态物件 | `gil-move` | 按实体 ID 调整位置和绕 Y 轴的角度，保留缩放与装饰物 |

> 请用 `work/base.gil` 作为底本，把 `examples/no-install/bench.json` 做成一个静态元件，分别放在 (2, 0, 3) 和 (6, 0, 3)，绕 Y 轴旋转 90° 和 −90°。保留原存档，交付校验过的 `placed.gil`。

添加物件时可提供原生零件清单或本技能可完整回读并重建的 `.gia`。助手会先预演改动，给新增记录分配 ID，再写入新文件，核对实体数量、装饰物归属和引用关系。工具拒绝覆盖原件或已有输出。[查看操作命令、坐标约定和校验方法](references/gil-editing.md)

存档编辑仅支持已识别的存档结构和默认页签布局。`gil-place` 每次调用都会创建元件，要复用同一个新元件，请一次给出全部摆放位置。目前不支持覆盖已有元件、删除物件、修改地形数据或节点图。离线校验通过后，仍需在千星编辑器中确认副本能否加载、运行和发布。

## 环境要求

| 依赖 | 何时需要 | 用途 |
|---|---|---|
| 能阅读技能文本的助手 | 构思、配色、拆件或编写图元清单 | 无需安装额外软件，未运行时交付可保存的文本 |
| Python 3.10+ | 导出、回读、搜索或编辑关卡存档时 | 从清单生成 `.gia` 或编辑兼容的 `.gil` 副本只需标准库和完整技能文件 |
| Blender 4.x / 5.x | 编辑 `.blend` 时 | 建模、测量预制件、渲染预览、几何检查 |
| [渊星或星构素材库](references/getting-started.md#asset-libraries) | 查官方预制件、测量或预览时 | 渊星使用索引、网格和配套贴图。星构使用 `inventory.json` 与内嵌贴图的 GLB |
| `miliastra_ugc` 插件 | 仅在显式选用插件模式时 | 默认的原生网格预览、基础图元建模和离线导出均可不启用插件 |
| Pillow | [低流量审图](references/geometry-and-visual-qa.md#low-traffic-review)或同机位对照时 | 在本地去重、生成审阅拼图或前后对照图，保留原图 |
| Pillow、NumPy、SciPy、g++ 或 clang++ | 使用折叠纸雕流程时 | 抠图补底、编译椭圆拟合器与拟合画面。按[绘画工作流](references/folded-painting.md)安装所需组件 |

**找不到 `official_prefab_blender_library.json`？** 这是渊星素材索引，安装 Blender 或解压 Skill 不会生成它。星构用户指定包含 `inventory.json` 的目录即可。没有素材库仍可做基础图元、导出和回读。[查看获取方式、路径示例与排查步骤](references/getting-started.md#asset-libraries)

本仓库不含任何游戏模型、贴图、插件或账号数据。不要只复制 `SKILL.md`，离线导出依赖同目录的脚本和模板。

已有 Python 时，可以在技能根目录运行诊断。

```sh
python -B scripts/doctor.py --json
```

## 安装

**只用聊天窗口**时，把 [SKILL.md](SKILL.md) 和[长凳示例](examples/no-install/bench.json)作为文本提供给助手，就能先拿到搭建步骤或图元 JSON。生成 `.gia` 时再准备完整目录和 Python 3.10+。需要 `.blend` 时可先用 Blender 自带的 Python。

**通用方式**：在 GitHub 页面点击 **Code → Download ZIP** 并解压，或直接 `git clone`。在你使用的 AI 助手中打开该目录，先让它阅读 [SKILL.md](SKILL.md)，再描述需求。适用于 Claude Code、Codex、Cursor、Gemini CLI 等任何能访问本地文件和终端的工具。

**作为常驻 Skill**：如果你的助手支持 Agent Skills 目录，将整个文件夹命名为 `miliastra-crazyworld-3d-modeling` 放进去，之后无需每次手动指定。常见位置举例：

| 助手 | Skill 目录 | 调用方式 |
|---|---|---|
| Claude Code | `~/.claude/skills/`<br>Windows：`%USERPROFILE%\.claude\skills\` | `/miliastra-crazyworld-3d-modeling`，或直接描述需求 |
| Codex | `~/.agents/skills/`<br>Windows：`%USERPROFILE%\.agents\skills\` | `$miliastra-crazyworld-3d-modeling` |
| 其他助手 | 参考其文档中的 Skill、规则或上下文文件设置 | 让它在任务开始时读取 `SKILL.md` |

提示词示例：

```text
请先读 SKILL.md。用千星素材库做一座依山而建的原创小镇：至少三层台地，一座高出周围的钟楼作为地标，民居不要重复，街道要能从码头一路走到山顶。交付几张成品截图、.gia、.blend 和可直接打开的单文件 WebGL 预览。
```

## 快速上手

没有软件时从[免安装方案](references/getting-started.md#first-run)开始。有 Python 时可在仓库根目录运行纯 Python 的导出测试。

```sh
python -B scripts/smoke_test.py --mode primitive-json
```

输出 `=== Smoke Test (primitive-json) : PASS ===` 即表示离线导出和回读工作正常。如果已安装 Blender，可以换成 `--mode blender-basic` 测试 Blender 编辑流程。

然后跟着 [Blender 快速入门](references/getting-started.md#build-a-small-scene) 做一个方块，得到你的第一组 `.blend`、`.request` 和 `.gia`。

制作飞船、机甲等单件道具时，可从[原创飞船拆解](references/hero-props.md)开始。搭露台、连廊和墙角时，可查[预制件组合图谱](references/prefab-assemblies.md)。[建模案例索引](references/modeling-cases.md)按设计问题收录了千星奇域作品和环境美术作者的制作记录。

> [!NOTE]
> 回读 `.gia` 只能证明文件内容与请求数据一致。模型在游戏中的实际显示和交互效果，仍需进入游戏确认。

## 目录结构

```text
SKILL.md           AI 助手入口：路线选择、建模与验证规范
references/        分专题指南：预制件、布局、2D 图元、场景制作、质量检查、兼容性等
scripts/           建模、搜索、审查、渲染和导出工具
  edit_gil.py      查询关卡物件、预演编辑、写入及校验 GIL 副本
  offline_gia/     离线 GIA 导出与回读
  vendor/          离线 WebGL 预览所需的 Three.js 运行时
agents/            部分助手使用的显示名称与默认提示（可选）
data/              预制件包围盒实测数据
tests/regression/  回归测试
examples/          可运行的建模示例
assets/            作品拆解、组合示意和 README 用图
licenses/          第三方许可证
```

参与开发或修改代码前，请先阅读 [回归测试说明](tests/regression/README.md)。

## 第三方组件

| 组件 | 许可 | 说明 |
|---|---|---|
| 离线 GIA 工具，基于 [XingGou](https://github.com/Crazyfourrrrrrrrrrr/XingGou) 所用的 Miliastra-Tools wire 代码与 GPT2Gia 模板 | [GPL-3.0](scripts/offline_gia/LICENSE-GPL-3.0.txt) | [来源与改动](scripts/offline_gia/使用说明.md) |
| 离线 WebGL 预览：Three.js 0.170.0、OrbitControls、GLTFLoader | [MIT](scripts/vendor/three-preview/LICENSE) | [版本与构建](scripts/vendor/three-preview/README.md) |
| Geometrize 补丁（C++ 库与示例程序各一份） | MIT（[库](licenses/geometrize-lib-MIT.txt)、[示例程序](licenses/geometrize-lib-example-MIT.txt)） | [适用的上游提交与用法](references/2d-primitive-art.md#reproducible-bounded-geometric-fitting) |

## 许可

本项目以 [GNU 通用公共许可证 第 3 版（GPL-3.0）](LICENSE) 发布。第三方组件保留各自的许可，详见上表。

## 声明

本项目为玩家自制的非官方工具，与 HoYoverse / 米哈游无关，亦未获其认可。《原神》、千星奇域及相关名称和素材归各自权利人所有。
