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
  感谢渊星工具箱提供灵感。
</p>

## 快速上手

1. 在 GitHub 点击 **Code → Download ZIP**，解压后保留整个文件夹。
2. 用 Codex、Claude Code 等助手打开该目录，让它先读 [SKILL.md](SKILL.md)。
3. 说明用途、尺寸或物件上限。有参考图或已有工程时一起提供。

完整三维作品默认包含 `.blend`、`.gia`、`preview.html` 和精选截图。如果只需要其中几项，直接写进需求里即可。

> 帮我做一座临水茶亭。木台从岸边伸向水面，四面透风，留出两个人并排走的入口。只要一个能反复摆放的静态元件和一个能旋转查看的网页。

**只想先试试？** 把 [SKILL.md](SKILL.md) 和[长凳示例](examples/no-install/bench.json)发给聊天助手，就能先拿到搭建方案或图元清单，无需安装建模软件。

<details>
<summary>长期使用时，把整个文件夹安装为 Skill</summary>

文件夹命名为 `miliastra-crazyworld-3d-modeling`。按助手选择存放位置。

| 助手 | 存放目录 | 调用方式 |
|---|---|---|
| Codex | `~/.agents/skills/` | `$miliastra-crazyworld-3d-modeling` |
| Claude Code | `~/.claude/skills/` | `/miliastra-crazyworld-3d-modeling` |

Windows 上的 `~` 对应 `%USERPROFILE%`。其他助手可直接指定技能目录中的 `SKILL.md`。

</details>

## 提问示例

| 你想做的事 | 可以这样说 |
|---|---|
| [道具与单栋建筑](references/hero-props.md) | 做一盏落地灯，底座稳一点，用 30 件以内，导出一个静态元件。 |
| [城镇与关卡](references/macro-worldbuilding-guide.md) | 做一座三层山城，从码头能一路走到钟楼，沿街房屋要有变化。 |
| [按图搭建或局部修改](references/scene-craftsmanship.md#reference-driven-layouts) | 按附图调整屋顶和门廊，保留原来的机位与街道。 |
| [像素画与几何画](references/2d-primitive-art.md) · [折叠纸雕](references/folded-painting.md) | 把这张图拼成一幅墙画，保留主色和轮廓，控制在 300 件以内。 |
| [检查已有工程](references/geometry-and-visual-qa.md) | 找出悬空、穿模、重复建筑和挡路的植被，先只给我检查结果。 |

## GIA 导出规则

- **单件道具、装饰或单栋建筑**有 1–999 个零件时，默认导出为一个静态元件。空模型作为主体，另挂最多 999 个装饰物，导入后可以整体摆放。
- **超过 999 件的单体**保留全部零件，默认分开导出。
- **街区、地图等场景**默认导出独立静态实体。

手写清单时，用顶层 `asset_kind` 标记 `prop`、`building` 或 `single`。省略时按场景处理。[查看 GIA 导出示例](scripts/offline_gia/使用说明.md#static-prefab)

## 编辑已有的关卡存档

只有明确要求编辑 `.gil` 时才会修改存档。助手会先预演，再另存副本并回读校验。**原存档保留。**

- **摆放与清理**　查询、移动、旋转静态物件，新增元件或复用库里的静态空模型元件，支持批量摆放。可以按实体 ID、名称、前缀、模板或区域删除，随实例清理挂载的装饰物，保留库中模板。
- **元件与外观**　接入 openGil 后，可复用普通模板、重命名、克隆、调整变换和颜色，管理装饰物、附件和自定义变量。
- **关卡与玩法**　接入 Miliastra MCP 后，可编辑地形、灯光、环境、镜头、出生与复苏点，配置组件、技能、道具、商店和界面。可将多步操作写成一份 JSON 计划，在 Blender 的“高级 GIL 批处理”中预览和另存。

> 在我提供的关卡里，把同一张长凳放在 (2, 0, 3) 和 (6, 0, 3)，分别绕 Y 轴转 90° 和 −90°。另存为 placed.gil。

> 清理广场范围内名称以“临时”开头的静态物件。先列出将删除的实体和装饰物，保留其他区域和元件库。

功能取决于存档结构和编辑器版本。离线校验不能确认游戏内加载、碰撞和运行效果。[存档编辑与批处理指南](references/gil-editing.md)

## 环境要求

按任务准备工具。已有软件或素材库时可直接告诉助手路径。

| 任务 | 需要准备 |
|---|---|
| 从清单导出、回读 GIA，或执行基础 GIL 编辑 | 完整技能目录和 Python 3.10+，只用标准库 |
| 高级 GIL 编辑 | 按操作选用 [openGil CLI](references/gil-opengil.md) 或 [Miliastra MCP](references/gil-mcp.md) 和 Node.js 22.12+ |
| 建模、渲染、几何检查、网页预览 | Blender 4.x / 5.x，可复用自带的 Python |
| 查找官方预制件 | Python 和本地素材索引。测量与预览另需 Blender 和对应网格 |

三维植被默认用原生素材，明确指定时可用体素。例如用图元搭现代街道时，可以只为行道树选库，路面仍用图元。二维画里的植物、纯图元道具和已有清单的离线导出都可以跳过选库。

需要素材时优先使用[渊星工具箱](https://ugc.seadp.cn/download)，也可使用[星构完整版](https://github.com/Crazyfourrrrrrrrrrr/XingGou/releases/tag/v0.4.0)。仓库不含游戏模型、贴图或插件。

<details>
<summary>素材库怎么选？如何检查安装是否成功？</summary>

渊星需登录并确认工具权益，适合查找预制件或使用插件。星构选含素材的 `full.zip`，解压后指定包含 `inventory.json` 的目录。默认建模和导出无需启用渊星插件。[素材库选择、路径和排查步骤](references/getting-started.md#asset-libraries)

在技能根目录测试独立静态、分组和单元件导出及回读。

```sh
python -B scripts/smoke_test.py --mode primitive-json
```

检查 Blender 时改用 `--mode blender-basic`。需要完整诊断可运行 `python -B scripts/doctor.py --json`。

</details>

[首次使用](references/getting-started.md#first-run) · [Blender 示例](references/getting-started.md#build-a-small-scene) · [建模案例](references/modeling-cases.md) · [回归测试](tests/regression/README.md)

## 许可

本项目采用 [GPL-3.0](LICENSE) 许可。第三方组件保留各自的许可。

<details>
<summary>第三方组件及许可</summary>

| 组件 | 许可 | 说明 |
|---|---|---|
| 离线 GIA 工具，基于 [XingGou](https://github.com/Crazyfourrrrrrrrrrr/XingGou) 所用的 Miliastra-Tools wire 代码与 GPT2Gia 模板 | [GPL-3.0](scripts/offline_gia/LICENSE-GPL-3.0.txt) | [来源与改动](scripts/offline_gia/使用说明.md) |
| 离线 WebGL 预览：Three.js 0.170.0、OrbitControls、GLTFLoader | [MIT](scripts/vendor/three-preview/LICENSE) | [版本与构建](scripts/vendor/three-preview/README.md) |
| Geometrize 补丁（C++ 库与示例程序各一份） | MIT（[库](licenses/geometrize-lib-MIT.txt)、[示例程序](licenses/geometrize-lib-example-MIT.txt)） | [适用的上游提交与用法](references/2d-primitive-art.md#reproducible-bounded-geometric-fitting) |

</details>

本项目为玩家自制的非官方工具，与 HoYoverse / 米哈游无关，亦未获其认可。《原神》、千星奇域及相关名称和素材归各自权利人所有。
