---
name: miliastra-crazyworld-3d-modeling
description: >-
  Build, refine, audit, or export geometry and scene assets for Genshin Impact
  Miliastra Wonderland (千星奇域) using native prefabs or primitives, Blender,
  and .gia. Use this CrazyWorld (疯狂世界) skill for props, pixel or voxel art,
  paintings, folded paper art, buildings, routes, scenic layouts, levels, art direction, design studies, visual reference matching,
  read-only scene comparisons, occlusion checks, prefab lookup, first-time
  setup, missing asset catalogs, geometry diagnostics, and GIA export or readback.
  General Blender, Lua, and gameplay-node work belong to their own workflows.
---

# 千星奇域 · 疯狂世界 3D 建模

先按用户要的结果选路线。只读当前任务需要的章节。脚本路径相对本技能目录，原始输入只读，修改在工作副本上进行。

## 新手入口 · 没装软件也能开始

1. **先看交付目标。** 构思、搭建步骤、配色、件数估算和[基础图元 JSON 草稿](examples/no-install/bench.json)只需读写文字。直接做，不运行安装或环境检查。用米制中心点，Y 向上，参见[尺寸与后续导出](references/getting-started.md#first-run)。不能写文件就输出可保存的文本。说明尚未执行或验证的部分。
2. **需要成品时只查相关能力。** 纯图元 `.gia` 用完整技能目录和 Python 3.10+ 标准库即可。需要工程或渲染时先找 Blender，优先复用其自带的 Python。查官方预制件需要素材索引，真实外形另需显示网格。环境不明时用可用的 Python 运行 `scripts/doctor.py`。缺依赖时读[首次使用与缺依赖处理](references/getting-started.md#first-run)，勿因缺少 `official_prefab_blender_library.json` 停掉无关任务。
3. **缺必需项时由 Agent 给出选择。** 说清缺什么、影响哪项交付。给出“先做免安装方案”“只安装本次所需项”“使用已有安装或素材路径”中适用的选项。已有授权按范围执行，未获许可不安装。用户不装时继续可做部分，保留原目标的待办。装好或重定位后复测并接着做原任务。不要把指定预制件悄悄换成图元。

### 预制件素材库 · 渊星优先，星构备选

- **先找已有库。** 用 Python 3.10+ 运行 `python -B scripts/doctor.py --json`，只看 `prefab_catalog` 和 `native_meshes`。已有自定义路径就加 `--library "实际路径"`。查名称和 ID 只需索引，测量和真实外形预览还需要 Blender 4.x / 5.x 与对应网格。
- **需要用户选库时，先说差别再问。** [渊星工具箱](https://ugc.seadp.cn/download)的「千星奇域 UGC 工具」需要账号权益，使用 Blender 素材，实测索引有 2,950 个 ID，优先用于指定预制件或插件流程。[星构完整版](https://github.com/Crazyfourrrrrrrrrrr/XingGou/releases/tag/v0.4.0)约 1.51 GB，解压可用，无需渊星账号。其 2,996 个 GLB 中，本技能只使用默认绑定游戏 ID 的 2,367 个。星构在本技能中测量或预览也需要 Blender。数量随版本变化。
- **按选择执行。** 先给已有路径、渊星、星构、免安装方案中适用的选项。按[提示范例与获取步骤](references/getting-started.md#asset-libraries)说明来源、安装位置和权限。缺库时不自动下载或切换。只装 Blender 或 Skill 不会生成素材库。基础图元和已有清单的离线导出可跳过选库。
- **选定后复测。** 渊星按提示登录并准备 Blender 创作环境。星构选 `full.zip`，用 `--library` 指定解压后的 `XingGou` 目录。确认 `prefab_catalog.provider` 和目标 ID，选库后再测尺寸。只有索引就先查名称，不把代理盒当真实外形。星构用 `use_plugin=False`，禁止把本地字符串编号当游戏 ID。

## 默认节省上下文与上传流量

- **先在本地筛选。** 先读文件名、尺寸、文字或检查摘要。命令输出留在本地，只回传计数、关键发现和必要报错。避免整份日志、素材库、工程数据、Base64 和内嵌模型的 HTML 进入对话。批量任务本地聚合，等待同一次运行完成。
- **看图先小后大。** 搜图、白模、精修和交付检查每轮通常只看一张有界拼图，必要时再看一张局部。用 [review_views.py 按哈希跳过已审图](references/geometry-and-visual-qa.md#low-traffic-review)。精细接缝、文字、色差等按需查原图区域。保留完整本地渲染、检查范围和交付精度。
- **看完记结论。** 保存机位、图像哈希、所见、未决项和下一步。恢复会话、分工或换阶段时只传短记录和路径。相同问题不重发已确认的图。若工具重复输出或上下文反复压缩，停下重复步骤，改用文字记录续做。

## 先选动作

| 用户要什么 | 第一步 | 做到哪里 |
|---|---|---|
| 只要构思或拆件估算 | 按[造型语言](references/shape-language.md)从动作推导轮廓与空隙 | 给出可区分的造型、件数估计、删减顺序与待验证项。纯文字方案到此结束 |
| 只读比较已有工程 | 用[同机位对照](references/art-comparisons.md)检查两份视图，必要时[测遮挡](references/visibility.md) | 在独立目录保存诊断，报告各机位差异及证据，保留输入 |
| 查素材、选型 | 有目录用 `python -B scripts/search_prefabs.py --query "石阶"`。无目录先查[随附素材速查](references/prefab-cheatsheet.md) | 标明案例候选或本机实查、尺寸来源。精确贴合需量网格 |
| 只导出或检查文件 | [离线 GIA 命令](scripts/offline_gia/使用说明.md)，核对输入与后端 | 比较源数据与实际文件，无需搭场景、搜图或渲染 |
| 只点评截图 | 优先看会话中已有的图，必要时查看局部，按下表选题材 | 指出问题所在的具体构件、先改哪一项、在哪个视角复查。无需改文件 |
| 局部精修 | 先记允许改动的对象与属性，保存修改前的真实视图 | 只改指定范围。只准调色时固定几何与光照，遮挡另列。复查相邻视角及未改对象 |
| 按图还原、复刻指定外观 | 先执行下方参考匹配，再按题材建模 | 对照目标、白模或修改前、成品，区分看得见的事实与推断 |
| 原创搭建 | 定主体和观看位置，再按题材选择指南 | 先验证一组，再推广。按请求交付文件 |

**参考匹配**　适用于场景、道具、二维和已有模型改造。改动或白模前按[参考图工作流](references/scene-craftsmanship.md#reference-driven-layouts)联网搜索并实际看图，包括已附图的任务。用户指定只用本地图时遵守范围。把主图、补充视角、证据和疑点记入 `work/reference_checklist.md`。三维锁定 `ref_match` 机位，二维锁定裁切。原创搭建有指定题材或风格时，先在允许范围内搜索并查看相应视觉资料，提取能搭出来的关系。

**能力不足时**　用[环境检查](references/getting-started.md)确认所需能力，新后端或大型搭建先做对应冒烟测试。不能执行命令时提供方案或待运行脚本。能渲染但不能读图时，保留待审图和可查的数值，视觉结论写待核。缺网格时标识包围盒代理。必要参考不可访问时，先做可独立完成的测量和准备，说明具体缺口。只有缺失信息会改变结果时才询问。

## 按题材查阅

混合场景选当前要改的部分为主路线。例如山镇客栈只调大堂配色，先看室内指南。

| 题材 | 先读 | 需要时再读 |
|---|---|---|
| 单件道具、载具、家具、雕塑 | [勘探艇的轮廓与拆件](references/hero-props.md) | [家具与结构实测组合](references/prefab-assemblies.md) |
| 建筑、街景、现代城市 | [建筑美术与配色](references/building-art-direction.md) | [同模型配色实验](references/building-art-cases.md) · [多建筑布局与重复](references/macro-worldbuilding-guide.md) |
| 室内、关卡、可进入的建筑 | [室内主景与配色](references/interior-art-direction.md) | [通路、剖视与样板段](references/gameplay-and-interior-guide.md) |
| 山水、打卡点、花园 | [观景构图](references/scenic-composition.md) | [原生素材搭配](references/scenic-prefab-recipes.md) |
| 道路、地形、可玩路线 | [道路与地形](references/roads-and-terrain.md) | [按行进顺序复看](references/geometry-and-visual-qa.md#follow-the-players-route) |
| 纯图元、限件搭建 | [图元组合与细节](references/primitive-building-and-dressing.md) | [题材提示库](references/primitive-scene-prompts.md) |
| 原画拟合、抠图补底、折叠纸雕 | [分层拟合与折叠](references/folded-painting.md) | 匹配机位看投影，侧面看接触，降预算先保护识别细节 |
| 像素画、几何画、体素 | [二维图元](references/2d-primitive-art.md) 或 `scripts/voxel_art.py` | 检查方向、遮盖顺序和合并后件数 |

## 美术执行卡

**硬约束 MUST** 包括用户指定的范围、件数、用途、参考和导出能力。**默认 DEFAULT** 用于未指定的选择。**诊断 HEURISTIC** 只提示去哪里看。**示例 EXAMPLE** 中的高度、色值、密度和件数按当前题目重新判断。

开工时简记可改范围与预算、主视点与出现时机、两个识别线索、必须保留的空处。长任务每轮补记证据路径和下一步。例如桥头先见长檐和檐下水带，进亭才见茶席，右侧水面和通路留空。

| 时机 | 做什么 | 看不清时先改什么 |
|---|---|---|
| 构思 | 用[造型语言](references/shape-language.md)把使用动作变成大形、开口和节奏。按需查[地区风格](references/region-style-guides.md)或[建模案例](references/modeling-cases.md) | 两版只差颜色时，先换体量关系或空间组织 |
| 白模 blockout | 参考[最小构建](references/getting-started.md#build-a-small-scene)和[尺度与结构](references/scene-craftsmanship.md)。从脚下地面量眼高，用 `b.add_vista(...)` 定机位。保存后另行渲染 | 看缩图。先查遮挡，再调轮廓与负空间。道路和地形一起定，转弯前能找到下一步。按图任务先比目标 |
| 贴合 fit | 先做一个窗跨、入口、家具组或完整路线段。正面看用途，侧面看厚度与连接 | 修这一组再复制。保留结构节奏，在决策点改变开口。多区脚本用分区函数与语义前缀 |
| 配色与布景 | [光影、环境与使用痕迹](references/lighting-and-atmosphere.md)落到具体表面。按[装饰检查](references/decoration-review.md)复看主次和通路 | 临时隐藏最抢眼的一组，固定镜头比较。一次只改一个原因，无效就撤回。见[同机位反例](references/art-comparisons.md) |
| 收尾 | 重看受影响的主视点、邻近机位、背侧和近景。按图任务再比成品 | 若只在特写或展示光下成立，回到玩家机位检查。达到委托目标即停止加装饰 |

## 素材与预算

- 现代城市默认用原生 3D 基础图元。其他风格有库时先查千星素材库，含[动态单位类别中的可用固定模型](references/routes-and-capabilities.md#use-prefabs-from-dynamic-unit-categories)。形状或用途不符再补图元。无库且未限定素材、图元能满足交付时直接用图元。服从指定素材。
- 用 `scripts/prefab_bounds.py` 量陌生或紧配合素材，把本场景测量文件传给 `MiliastraSceneBuilder(bounds_path=...)`。直立或仅偏航时可用 `b.fit(...)` 定高度。倾斜、门洞、支撑看变换后的实际网格。旋转、材质、透明、碰撞及攀爬见[后端兼容](references/backend-compatibility.md)。
- 同一整栋预制件默认最多用两次，错开视线和轮廓。规则街区可保留有意重复。完整新场景按 500 件起估，按可见需要调整，禁止为凑数填满留白。具体上限、计数范围与 [classic / unlimited 模式](references/routes-and-capabilities.md#budget-and-export-mode)优先。

## 验证与交付

1. 按[检查与渲染命令](references/geometry-and-visual-qa.md)核对 `integrity,grounding,coplanar,clipping,composition`。室内、玩法、单件分别显式传 `--scene-scale interior`、`gameplay`、`prop`。查缺项、截断、代理和意外悬空。只给有意悬浮的对象用 `--expected-float`。
2. 用 `render_preview.py --require-vista 名称` 确认关键机位出图，逐批看清相关视图。用 [compare_vistas.py 做定机位对照](references/art-comparisons.md)，或[定位遮挡物](references/visibility.md)。修正后重跑受影响的检查，复用未变化的审阅记录。
3. 新固定布景默认无插件独立静态导出，默认 `unlimited`。层级与保留原 ID 的修改按[离线 GIA 指南](scripts/offline_gia/使用说明.md)选分组或匹配基线。核对 T1 源数据、T2 文件写入、T3 本地回读及适用检查。**分开报告文件回读、几何检查、看图结论、游戏实测**，缺证据写未检查或不适用。
4. 完整场景在新工作目录制作，默认保留可编辑 `.blend`、配套 `.request`、支持时经回读的 `.gia`。交付新建或修改的三维场景时附离线 `preview.html` 和未嵌入的同目录 `.glb`。说明实际件数、导出模式、未解决问题，多建筑说明不同整栋素材数和变体。中间白模留在工作目录。

维护本技能时见[回归测试](tests/regression/README.md)。
