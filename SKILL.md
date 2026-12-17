---
name: miliastra-crazyworld-3d-modeling
description: >-
  Build, refine, audit, or export geometry and scene assets for Genshin Impact
  Miliastra Wonderland (千星奇域) using native prefabs or primitives, Blender,
  and .gia, including reusable static object prefabs (自定义静态元件). Use this CrazyWorld (疯狂世界) skill for props, pixel or voxel art,
  paintings, folded paper art, buildings, routes, scenic layouts, levels, art direction, design studies, visual reference matching,
  read-only scene comparisons, occlusion checks, prefab lookup, first-time
  setup, missing asset catalogs, geometry diagnostics, and GIA export or readback.
  Use the optional .gil level-save editor only when asked to inspect or change an existing
  level file (关卡存档), add prefab definitions or instances, insert static scenery, or move a static entity.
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
- **默认优先渊星。** 用户明确指定的库或路径优先。未指定时，两库都能满足任务就用渊星。只有星构可用且满足要求时才用星构作备选。已选库不擅自切换。
- **未检测到可用素材库，必须先问用户。** 适用于需要或默认使用素材库的任务。说明检测结果，首项明确列出「准备渊星工具箱（推荐）」，再给「提供已有库路径」「使用星构完整版」等适用选项。按[选库提示](references/getting-started.md#asset-libraries)简述覆盖范围、账号权益和下载条件。收到答复前只做不依赖素材库的工作，禁止自动下载安装、改用图元或用代理盒交稿。纯图元任务和已有清单的离线导出无需选库。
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
| 查素材、选型 | 有目录用 `python -B scripts/search_prefabs.py --query "石阶"`。缺库先询问并推荐渊星，等待时可查[随附素材速查](references/prefab-cheatsheet.md) | 标明案例候选或本机实查、尺寸来源。精确贴合需量网格 |
| 明确要求检查或修改关卡存档（.gil） | 先用 [GIL 备选流程](references/gil-editing.md) 只读检查指定底本 | 只检查就停在报告。写入时预演、另存副本、回读对比，不覆盖原件 |
| 只导出或检查文件 | [离线 GIA 命令](scripts/offline_gia/使用说明.md)，核对输入与后端 | 比较源数据与实际文件，无需搭场景、搜图或渲染 |
| 只点评截图 | 优先看会话中已有的图，必要时查看局部，按下表选题材 | 指出问题所在的具体构件、先改哪一项、在哪个视角复查。无需改文件 |
| 局部精修 | 先记允许改动的对象与属性，保存修改前的真实视图 | 只改指定范围。只准调色时固定几何与光照，遮挡另列。复查相邻视角及未改对象 |
| 搭建已有地标、按图还原、复刻指定外观 | 先执行下方参考匹配，再按题材建模 | 对照目标、白模或修改前、成品，区分看得见的事实与推断 |
| 原创搭建 | 定主体和观看位置，再按题材选择指南 | 先验证一组，再推广。按请求交付文件 |

**已有地标默认复刻。** 会话中要搭建的是有可查实景图、截图或影像的具体地点、街区、建筑或景区时，现实地点和游戏场景均按复刻标准执行。即使用户只说“做一个璃月港”，未附图、未写“复刻”，也走参考匹配。仅借用风格或明确要求原创时（如“做一个璃月风格的原创港口”）走原创路线。指定局部改造时只改指定部分，其余保留原型关系。件数和素材限制不改变任务类型。

**参考匹配**　适用于场景、道具、二维和已有模型改造。改动或白模前按[参考图工作流](references/scene-craftsmanship.md#reference-driven-layouts)联网搜索并实际看图，包括已附图的任务。用户指定只用本地图时遵守范围。把主图、补充视角、证据和疑点记入 `work/reference_checklist.md`。三维锁定 `ref_match` 机位，二维锁定裁切。具体地标的三维任务按[白模布局核对](references/scene-craftsmanship.md#landmark-layout-check)建立 work/landmark.json，用 scripts/check_landmark.py 在白模和成品阶段分别核对原图、控制点误差、机位及未决项。证据未齐不得宣称复刻通过。原创搭建有指定题材或风格时，先在允许范围内搜索并查看相应视觉资料，提取能搭出来的关系。

**参考图来源**　遵守用户指定的联网和来源范围。允许联网时，优先用中文检索，尽量从米游社、B站、原神官方提瓦特地图（大陆版）和 B站 BWIKI 获取全部参考。按[参考图工作流](references/scene-craftsmanship.md#reference-driven-layouts)选源和控制流量。大陆来源足够时停止检索，仅在仍缺关键证据时少量补查境外来源。

**能力不足时**　用[环境检查](references/getting-started.md)确认所需能力，新后端或大型搭建先做对应冒烟测试。不能执行命令时提供方案或待运行脚本。能渲染但不能读图时，保留待审图和可查的数值，视觉结论写待核。缺网格时标识包围盒代理。必要参考不可访问时，先做可独立完成的测量和准备，说明具体缺口。只有缺失信息会改变结果时才询问。

## 按题材查阅

混合场景选当前要改的部分为主路线。例如山镇客栈只调大堂配色，先看室内指南。

| 题材 | 先读 | 需要时再读 |
|---|---|---|
| 单件道具、载具、家具、雕塑 | [勘探艇的轮廓与拆件](references/hero-props.md) | [家具与结构实测组合](references/prefab-assemblies.md) |
| 建筑、街景、现代城市 | [建筑美术与配色](references/building-art-direction.md) | [同模型配色实验](references/building-art-cases.md) · [多建筑布局与重复](references/macro-worldbuilding-guide.md) |
| 室内、关卡、可进入的建筑 | [室内主景与配色](references/interior-art-direction.md) | [通路、剖视与样板段](references/gameplay-and-interior-guide.md) |
| 山水、打卡点、花园 | [观景构图](references/scenic-composition.md) | [原生素材搭配](references/scenic-prefab-recipes.md) |
| 道路、地形、可玩路线 | [道路与地形](references/roads-and-terrain.md) · [栏杆接缝](references/roads-and-terrain.md#栏杆接缝) | [按行进顺序复看](references/geometry-and-visual-qa.md#follow-the-players-route) |
| 纯图元、限件搭建 | [图元组合与细节](references/primitive-building-and-dressing.md) | [题材提示库](references/primitive-scene-prompts.md) |
| 原画拟合、抠图补底、折叠纸雕 | [分层拟合与折叠](references/folded-painting.md) | 匹配机位看投影，侧面看接触，降预算先保护识别细节 |
| 像素画、几何画、体素 | [二维图元](references/2d-primitive-art.md) 或 `scripts/voxel_art.py` | 检查方向、遮盖顺序和合并后件数 |

## 美术执行卡

**硬约束 MUST** 包括用户指定的范围、件数、用途、参考和导出能力。**默认 DEFAULT** 用于未指定的选择。**诊断 HEURISTIC** 只提示去哪里看。**示例 EXAMPLE** 中的高度、色值、密度和件数按当前题目重新判断。

开工时简记可改范围与预算、主视点与出现时机、两个识别线索、必须保留的空处。长任务每轮补记证据路径和下一步。例如桥头先见长檐和檐下水带，进亭才见茶席，右侧水面和通路留空。

| 时机 | 做什么 | 看不清时先改什么 |
|---|---|---|
| 构思 | 用[造型语言](references/shape-language.md)把使用动作变成大形、开口和节奏。按需查[地区风格](references/region-style-guides.md)或[建模案例](references/modeling-cases.md) | 两版只差颜色时，先换体量关系或空间组织 |
| 白模 blockout | 参考[最小构建](references/getting-started.md#build-a-small-scene)和[尺度与结构](references/scene-craftsmanship.md)。从脚下地面量眼高，用 `b.add_vista(...)` 定机位。保存后另行渲染 | 看缩图。先查遮挡，再调轮廓与负空间。道路和地形一起定，转弯前能找到下一步。地标复刻须先通过[白模布局核对](references/scene-craftsmanship.md#landmark-layout-check)，再做贴合与装饰 |
| 贴合 fit | 先做一个窗跨、入口、家具组或完整路线段。正面看用途，侧面看厚度与连接 | 修这一组再复制。保留结构节奏，在决策点改变开口。多区脚本用分区函数与语义前缀 |
| 配色与布景 | [光影、环境与使用痕迹](references/lighting-and-atmosphere.md)落到具体表面。按[装饰检查](references/decoration-review.md)复看主次和通路 | 临时隐藏最抢眼的一组，固定镜头比较。一次只改一个原因，无效就撤回。见[同机位反例](references/art-comparisons.md) |
| 收尾 | 重看受影响的主视点、邻近机位、背侧和近景。按图任务再比成品 | 若只在特写或展示光下成立，回到玩家机位检查。达到委托目标即停止加装饰 |

## 按需修改关卡存档

只有用户明确要求对已有 `.gil` 操作时才走[存档编辑](references/gil-editing.md)。普通建模、做元件、生成地图或导出 `.gia` 均不自动修改存档。使用指定底本，缺底本先找用户已提供的文件，无法唯一确定再问。支持向元件库添加静态元件、同时摆放一个或多个实例、追加独立静态布景、按实体 ID 移动静态物件。存档写入与校验使用 `scripts/edit_gil.py`，不用启动游戏。

## 单体与场景导出

按交付对象选类型。**一个可整体摆放的固定物件**（装饰、家具、雕塑、单幅画、载具外观、单栋建筑等）在 `build_and_save` 传 `asset_kind="single"` 或更具体的 `"prop"`、`"building"`。纯 JSON 写同名顶层字段与 `name`，旧清单用 `--asset-kind single`。默认 `auto` 按最终零件数选择。

- **1–999 件含边界**，默认直接导出 **1 个自定义静态元件**（`prefab`）。用空模型 `10005018` 作主体，全部零件作为直接装饰物。主体另计。让摆放基点落在原点，通常选底面中心。按[静态元件导出与回读](scripts/offline_gia/使用说明.md#static-prefab)核对类型、双向引用和件数。
- **超过 999 件**，自动保留全部零件为独立静态实体。用户要求必须合成一个元件时用 `--backend prefab` 严格检查，超限先优化件数。禁止截断或把多个宿主称作一个元件。
- **多物件场景、街区、地形、关卡**即使只有几件也按场景处理，默认独立静态实体。尊重明确指定的格式、动态玩法和已有层级。不要仅凭件数合并场景。

## 素材与预算

- 现代城市默认用原生 3D 基础图元。其他风格有库时先查千星素材库，含[动态单位类别中的可用固定模型](references/routes-and-capabilities.md#use-prefabs-from-dynamic-unit-categories)。非道路部位形状或用途不符时可按约束补图元。默认用库的任务缺库时，按上方选库流程询问，用户同意后才可改用纯图元。服从指定素材。
- **素材库场景的道路 MUST**：只要整图以素材库搭建，所有道路的铺设和连接都用库内原生素材，包括支路、路基、桥面、缓坡、阶口、转角、路缘和隐蔽接缝。禁止用体素或基础图元铺路、补角、垫碰撞或藏在饰面下。小坡用斜坡件，转角参考[全原生石板接角](examples/native-corner/build.py)的 20001307 和 20001331，按两侧铺材调色过渡。详见[道路与地形](references/roads-and-terrain.md)。纯图元任务或用户明确允许道路混用时按指定范围执行。
- **搭建三维场景时，植被 MUST 用素材库原生素材。** 本条覆盖乔木、灌木、花草、藤蔓和盆栽，现代城市及以基础图元为主的场景也适用。仅当用户明确指定植被用体素时，才在指定范围内用体素拼搭植被。缺库按上方选库流程处理。批量前和交稿前逐区核对素材编号与实际网格，按[植被检查](references/planting.md)复核落点、穿插、净空、遮挡与碰撞。体素植被也要检查。拼 2D 画（含像素画、图元画）时，画中的植物不受本条限制。
- **植被先选绿地再落根。** 所有地栽须核对[植被落点与素材编号](references/planting.md)。[自然林地](references/planting.md#自然林地与城区树池)优先共用连片草顶岩台（如 `20001040`、`20001041`、`20001038`），铺装区可用圆形绿地 `20002822`。根盘须在裸露草土面内，避开裸岩、石边、道路和台阶。批量前及交稿前按独立清单给审计传 `--request 文件 --expected-plants N`，检查 `grounding.planting_candidates`，逐区记录植物与承托素材编号，修正并复看。
- **城区布景**：从玩家实际视角分配预算。优先打磨原型主街和俯瞰可见街坊，远端减细节。硬铺空地优先考虑建筑与街铺，植被按地域和生长条件布置并关闭碰撞。见[街区空地与植被](references/building-art-direction.md#街区空地与植被)。
- 用 `scripts/prefab_bounds.py` 量陌生或紧配合素材，把本场景测量文件传给 `MiliastraSceneBuilder(bounds_path=...)`。直立或仅偏航时可用 `b.fit(...)` 定高度。倾斜、门洞、支撑看变换后的实际网格。旋转、材质、透明、碰撞及攀爬见[后端兼容](references/backend-compatibility.md)。
- **成组布景。** 先定[街区特征与建筑分层](references/macro-worldbuilding-guide.md#街区辨识与建筑分层)，[按用途和安装位置选型](references/decoration-review.md#按用途和安装位置选型)。反复使用摊位、座位等组合时，保留组号和主件，按玩家路线做[摆法与视野查重](references/dressing-repetition.md)和[三项复核](references/decoration-review.md#成组摆法与三项复核)。保留原型和识路所需的规律。
- **多建筑必须按整栋查重。** 批量铺楼前先并排看相邻楼的白模，检查体量、屋脊、入口和开间。拼装楼按[整栋复核](references/macro-worldbuilding-guide.md#assembled-building-review)统一楼号，在贴合后、布景前及交稿前核对覆盖与候选。换色、换招牌、旋转或加减一层都不能单独证明已经形成不同建筑。复刻保留原型有据可查的重复，不为打散重复改变原型布局。
- 同一整栋预制件默认最多用两次，错开视线和轮廓。规则街区可保留有意重复。完整新场景按 500 件起估，按可见需要调整，禁止为凑数填满留白。具体上限、计数范围与 [classic / unlimited 模式](references/routes-and-capabilities.md#budget-and-export-mode)优先。

## 验证与交付

**新建或修改三维成品必须通过以下交稿检查。** 游戏内导入、实际操控、碰撞手感、运行效果与性能由玩家自行审核，不代测、不等玩家确认、不计入交稿条件。仍须在本地检查碰撞设置、通路、净空与玩家视角。纯咨询、只读审查、草稿和单独导出仍按上方任务范围执行。

1. **核对最终版本。** 在工作目录制作并保留源文件。核对委托的题材、范围、素材、件数、模式及专项要求。重新打开可编辑的 `.blend`，核对依赖、显示网格、外观、变换和源清单的一致性。新建固定内容默认无插件、`unlimited`，按上方单体与场景规则选后端。层级或保留 ID 时按[离线 GIA 指南](scripts/offline_gia/使用说明.md)选分组或匹配基线。核对 T1 源数据、T2 写入、T3 用实际 `.gia` 回读比对最终 `.request`。
2. **几何和构图。** 按[检查与渲染命令](references/geometry-and-visual-qa.md)完整运行 `integrity,grounding,coplanar,clipping,composition`。室内、玩法、单件分别显式传 `--scene-scale interior`、`gameplay`、`prop`。核对覆盖、截断、代理与所有候选。含拼装楼的多建筑场景须传 `--expected-assemblies N`（N 为计划拼装楼栋数）并逐栋对账，漏检、未复核的重复组或无依据的成片复制均须解决。最终审计加 `--require-complete`。查看 acceptance.blockers 与 review，核清碰撞、承托、未分类和跳过的物件。无插件工程要核实 roundtrip.preview。旧版无显示指纹时保留原件，在工作副本上按原清单重建并对照，不能用旧快照替代可见网格验证。只给有意悬浮的对象用 `--expected-float`。
3. **实看成品。** 用 `render_preview.py --require-vista 名称` 确认关键机位，逐批实看全景、玩家视角、背侧、近景及专项机位。用 [compare_vistas.py 做定机位对照](references/art-comparisons.md)，或[定位遮挡物](references/visibility.md)。地标复刻与按图任务须将成品与原始参考同视角复核，不能只比较白模和成品。检查截图、工程、GIA 与网页来自同一版场景。
4. **单文件 WebGL。** 用 `scripts/export_webgl_preview.py` 默认参数生成内嵌模型和运行库的 `preview.html`，不按模型大小自动拆分。将 HTML 单独放到空目录，实际在离线浏览器用 `file://` 打开，验证自动显示模型、取景、旋转、缩放和机位切换。多层或山地场景须提供经实看且位于可走面上的 spawn 或 --eye-vista 机位。无需另选文件、联网或启动服务器。加载失败或材质、构图明显失真时修复并重测。
5. **全部通过才能交稿。** 除玩家游戏实测外，每一项适用验收均须有通过证据。coverage.complete 只表示五项已运行。脚本不会自动批准交稿，须在工作记录分别写明检查覆盖、候选处理、原图及成品复核、最终交稿判断。缺测、失败、结果截断、未审图、未解释的警告或疑似缺陷均阻止交稿。修复源头，重新生成并复核所有受影响的结果。确属误报或符合设计的连接须有覆盖相关对象的网格或视图证据。不得用抽样合格、进程成功、单项回读或批量豁免替代整体验收。能继续修复就继续，确实受阻时只说明阻塞项，保留工作文件，不发未验收成品。

**存档交付例外。** 用户明确要求改 GIL 时交付验证通过的新 `.gil` 副本，简述改动范围、原件保留和客户端验证状态。只做存档编辑时按存档指南验收。若还要新建或修改三维模型，新增模型仍须通过上述适用检查。按用户要求提供其他成品。

**常规三维成品最终输出仅限四类。** 验收通过后，只将以下文件放入本次交付目录。最终回复只展示精选图片和三个成品文件的直达链接，使用简短文件标签。

- 几张最终场景的实景截图或渲染图，默认 3–5 张，优先选全景、玩家视角和代表性细节。
- 经回读比对通过的 `.gia`。
- 可编辑、可重新打开的 `.blend`。
- 双击即看的单文件 `preview.html`。

`.request`、独立 `.glb`、JSON、脚本、白模、调试图、报告和说明文档只留在工作目录。件数、导出模式、整栋素材与变体统计、检查结论及复核证据写入内部记录。各专题中要求报告的数据按此处理。用户明确另要材料时按其要求提供。

维护本技能时见[回归测试](tests/regression/README.md)。
