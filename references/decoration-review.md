# Scene Dressing Review · 美术装饰验收

Use this guide when dressing matters to the appearance or readability of a scene. Review the stops the player will actually use, such as the main approach, an important turn, a viewing spot, or the arrival. For a small edit, review the affected stops and the neighboring view.

## Review each key view

1. **Save the intended camera and decide what it should show.** Use `b.add_vista(...)` or the [saved camera file](./geometry-and-visual-qa.md#3-visual-verification-protocol). Start with an overview for overall grouping, then review the eye-level or fixed photo view. Keep the position, focal length, aim, and lighting consistent for the fitted and dressed comparison.
2. **Record one line for each consequential view.** Identify the primary subject or next destination and the opening, route, or negative space that should stay readable. If activity groups are present, note their purpose and how they meet the ground or building. Use the row to decide where detail would help.
3. **Test the crowded spots at the same camera.** Temporarily hide a competing group or reduce its height, brightness, or footprint. Compare the effect on the subject, opening, and route. Inspect the actual approach and return view before keeping a placement. Recheck the affected view after each significant change.

| Key view | First read | Activity and transition | Keep clear | Evidence or change |
|---|---|---|---|---|
| Market corner from the player route | Shop entrance and the next turn | Counter, sign and light grouped at the shop wall. Curb and paving show the direction. | Inside of the turn, walking strip, and entrance opening | Compare the same camera after moving a crate group outward. |

## Reuse activity groups and vary their setting

For furnished rooms, use the [interior examples](./interior-art-direction.md#五种室内的判断示例) to choose a representative group before repeating it.

Choose a small set of pieces that makes an action readable. For a teahouse, a tray, pot and cups can identify service at a counter, communal seating at a long table, and quiet seating at a low table. Vary what supports the group, its spacing, and how players reach it. Let repeated structural parts or route lights establish rhythm between these smaller groups.

Check the actual support where feet, bottles, planters, lamps, or hanging ornaments make contact. A slatted shelf or planter rim can have the same outer bounds as a solid table. Place objects on supported areas of the evaluated surface. Inspect attachments and overhangs from the side or below where players can see them. Use the [measured prefab workflow](./prefab-cheatsheet.md#measure-prefab-bounds-and-silhouettes) where the contact is tight.

## 按用途和安装位置选型

在素材库场景中，对玩家反复看到的道具，先查同用途的不同名称，再并排看候选的实际轮廓、尺寸与挂点。例如 `python -B scripts/search_prefabs.py -q 灯笼 -q 挂灯 -q 路灯 -q 挂饰 --limit 80` 会合并命中任一词的结果。检查总命中数和显示数，必要时再按用途细分。先试一段从街口到店门的路线，再决定哪些地方沿用同款、哪些地方换形。

- 对高频或近景物件，用 `search_prefabs.py` 按用途、部件和相邻类别交叉检索，合并相同编号。需要反复比选时，在工作目录按本地库版本保留候选小图，标出编号、[实测尺寸](./prefab-cheatsheet.md#measure-prefab-bounds-and-silhouettes)、正面、支点或挂点、适用区域及搭配件。先按轮廓和原型筛选，再试装到实际梁柱、柜台或墙面。只有索引时标明外形待核。
- 连续路段可用同款引路灯，店檐按梁下净空选长灯或圆灯，跨街灯串要有两端承托，门楼和桥头可用多头灯架标出入口。核对吊绳上端、柱脚、灯串最低点以及转角视线。挑选与原型和场合相符的款式，保留有意重复。
- 同样按用途选货物，例如鱼市的鱼筐、茶铺的坛架。预算固定时先替换通用占位件。用同一玩家机位检查能否从形状和摆位认出用途。换色、加亮或增加素材编号数都不能单独证明布景更好。统计灯具时分开记录款式、实例和支撑件，避免把灯柱底座算作新款。

## 成组摆法与三项复核

沿玩家路线选几处显眼的地点试摆。根据人从哪里来、到哪里取放物品，安排主件、配件和空处。下列例子按原型取舍。

| 场合 | 摆法 | 留空 |
|---|---|---|
| 到岸卸鱼 | 鱼筐靠船侧，低案朝街，空筐退到侧后 | 从船到柜台的搬运带 |
| 廊下饮茶 | 茶案退到檐下，座椅朝景，灯挂梁下 | 入座缺口和看水视线 |
| 转角布铺 | 两侧开口共用转角柱，布卷靠墙，招幌朝来路 | 转弯视线与店门 |
| 收摊 | 遮棚收起，箱笼靠墙集中 | 空出的台面和步道 |

对照不同组时，以主件为原点，从使用者接近的方向看前后、左右、围合与空缺。留意「每个摊位都左灯右盆」和「每种棚子总配同一盆花」。素材有限时，先用同一套物件试不同承托和开口，允许省去无用途的配件。用[布景查重与视角检查](./dressing-repetition.md)定位疑点，回到玩家机位判断。

1. **去装饰测试。** 在工作副本临时隐藏招牌、挂饰和零碎陈设，同机位比较相邻楼的主体、屋面和入口。若轮廓难以区分，按[建筑分层](./macro-worldbuilding-guide.md#街区辨识与建筑分层)复核。
2. **区域辨识测试。** 恢复布景，遮掉文字。从路口前、经过时和回望时看，能否凭空间、材质和活动辨认去处。连续路灯或对称门楼若能引路，保留其节奏。
3. **布景互换测试。** 设想互换两处用途不同的整组布景。若互换后仍毫无违和感，检查柜台朝向、取放路线或挂点是否体现了场地用途。原型规定的重复、通用设施或刻意整齐的街区可保留，记录依据。

沿用关键视角记录，恢复临时隐藏项。修改后在原机位复查承托、通路和视线。

## Finish visible transitions before adding small objects

Walk the intended route and look at paving ends, grade changes, wall toes, curbs, retaining faces, and the principal entrance. Place the structural pieces that close visible breaks and support the intended surface. Use planting or props where they explain the terrain or activity. Reserve fine trim and small accessories for the close views where their shape, depth, or material reads. In a budgeted scene, use the [placed-object count](./routes-and-capabilities.md#budget-and-export-mode) to compare the cost of visible fixes.

Keep the material character of focal surfaces where it supports the brief. Use tints, strong accents, and glow where they help the viewer find a subject or distinguish zones. Review good and weak materials in neutral light and the target look. Night preview lights, reflections, and animated effects need separate client evidence for an in-game appearance claim.

## Measuring palette coverage in a saved view

Choose the measurement that answers the brief:

| Question | Evidence and denominator |
|---|---|
| Which colors were assigned? | Count distinct explicit RGB overrides in the request. Native materials may also contribute texture colors. This is an inventory. |
| How much of the entrance view is wood, plaster or fabric? | Group objects or faces by the agreed material family. Use a visible-surface ID mask, or sample the first visible surface along camera rays. Divide each group's samples by the stated image region. Include native instances and the objects that occlude them. A multi-material prefab may require face-level IDs. |
| What color areas does the finished image actually show? | Measure the final render after its view transform. For a named accent use representative swatches or a reviewed color mask. For an overall three-color summary, use a documented clustering method and report clusters by area with representative swatches. A shadow can split a material into two groups; similar colors from different materials can merge. |

For comparisons, keep the camera, crop, resolution or sampling grid, exposure, color management and grouping method consistent. State whether the denominator includes windows, outdoor views and background. For glass or water, specify whether the measurement concerns the front surface, the material seen through it, or the finished pixel. Keep the same boundary in both versions. Object counts and box surface-area sums include hidden geometry and cannot establish on-screen coverage.

Use a numerical target when the brief supplies one. If it says “60% white walls”, establish whether that means wall area or the whole entrance image. If it also specifies a wood/plaster/fabric split, report those material families separately from any three-color pixel summary. When an exact measurement is unavailable, identify the visual estimate and its view.

## Check the intended reveal and the usable opening

- **Framing or gradual reveal.** Decide what each stop should show. An early stop may show a route cue, a later one the main body, and the destination the full outline. A portal or rail can overlap the outside of a subject at a chosen moment. Check the feature that lets the player recognize the subject when it is meant to appear.
- **Navigation and blocking.** Check the landing, door, junction, or return view from the actual player position. Keep the required opening and usable width clear. If a bell, flower group, or sign dominates the view, first compare its placement at that same stop. If the playable stop changes, record the new position and check the approach again. Camera-adjustment telemetry and numerical probes provide supporting evidence. Use the actual view for visual approval. [Player-route review](./geometry-and-visual-qa.md#follow-the-players-route)

Treat `living_detail_ratio` and related counts as inventory and triage signals. They can help choose which views to inspect. For visual acceptance, use the scene's brief and the saved views to check recognizable activity, coherent transitions, clear space, and intentional reveal.
