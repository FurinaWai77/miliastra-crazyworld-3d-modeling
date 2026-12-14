# 3D Scene Craftsmanship & Structural Standards

Apply these engineering and visual principles when constructing or refining 3D worlds, cities, interiors, or hero props for Miliastra Wonderland (`千星奇域`).

## 1. Human-Scale Reference Benchmarks

Use configurable player-scale checks early so alleys, steps, doors, and plazas feel right on foot (not only from high aerial cameras):

- **Reference eye height**: `~1.55 m` above walkable surface (adjust if the project uses a taller/shorter character rig).
- **Reference camera FOV**: `~45°` for grounded street inspection (pair with wider overviews for layout checks).
- **Walkable step riser**: target `≤ 0.25–0.30 m` per step (flag abrupt vertical lips `> 0.35 m` along walking corridors).
- **Walkable slope**: target `≤ 35°–42°` for smooth ramps; switch to stepped stairs for steeper ascents.
- **Corridor clearance**: keep at least `1.8 m` vertical headroom and `1.5–2.0 m` unobstructed width along main paths.

> Treat these numbers as configurable design and inspection baselines; adjust them to match the target project's character rig and traversal settings.

## 2. Blockout → Fit → Verify & Macro → Meso → Micro Build Order

Use **Blockout → Fit → Verify** for spaces whose layout, connections or clearances need checking before detail work.

1. **Blockout**. Use `b.mass(...)` and `build_and_save(..., allow_blockout=True)`. Check silhouette, routes, elevation changes, and sightlines from useful angles. A `640×400` render is usually enough for this pass.
2. **Fit**. Replace the blockout masses with final primitives or fitted prefabs according to the scene style. For prefabs, measure unfamiliar or tight fits with `scripts/prefab_bounds.py` and place them with `b.fit(...)`, `b.arc_line(...)`, or `b.run_line(...)`. For example, use `anchor="top"` and `float_ok=True` for a lantern hanging from a beam. `build_and_save` rejects blockout entities in a final build.
3. **Verify**. Select audit checks and views from the [geometry and visual QA guide](./geometry-and-visual-qa.md). Keep intermediate renders in the working folder.

Within the layout itself, build **Macro → Meso → Micro**:

1. **Macro (Terrain, Water & Horizon Shell)**:
   - Seal all terrain foundations underneath walkable areas so overhead and street views never expose sky or water holes through ground seams.
   - Extend island/cliff skirts cleanly below the waterline or cliff floor so camera angles near water never reveal hollow undersides.
   - Keep boundary/foundation fill blocks tucked inside perimeter walls and cliffs so flat geometric edges do not poke out into open water or valleys.
2. **Meso (Road Network, Ramps, Stairs & Structural Supports)**:
   - **Route layout**. Connect spawn or arrival points, junctions, entrances, and destinations with a continuous road surface and coherent elevations. Set widths, turning space, and changes of level for the intended player, vehicle, or traffic. Use openings and recognizable landmarks to clarify the way at important turns.
   - **Gentle elevation changes**: use smooth pitched road slabs aligned continuously along the climb direction, avoiding staircase-like jagged steps on mild hills.
   - **Steep elevation changes**: fit verified stepped prefabs or, only for primitive builds and explicitly permitted mixed roads, build stepped assemblies from primitives. Inspect the actual walking profile of the finished steps.
   - **Bends & corners**: tuck corner transitions into adjacent road edges and match their material and color. Check for protruding corners, unsupported edges, and obvious patches.
   - **Roadside finish**. Spend detail on shoulders, verges, curbs, and the points where paths meet stairs, buildings, cliffs, or water. Use fitted retaining walls, plants, or props where they belong. Keep the usable road width and the view into each junction clear.
   - **Bridges, viaducts & piers**:
     - Merge shared joints between consecutive arches into a single centered pier (avoid placing duplicate overlapping piers at arch junctions).
     - Never leave flat-bottomed truncated arches hovering above streets or roofs.
     - Extend ground/rock piers at least `0.5 m` into solid terrain; extend water piers solidly below the water surface into the lakebed/foundation.
     - When an elevated span crosses a building or narrow street, either offset slender piers cleanly to sidewalk/alley clearances or seat structural supports cleanly onto a roof/terrace surface without slicing through building interiors or windows.
3. **Micro (Architecture Details, Roofs, Stalls, Foliage & Props)**:
   - **Layered roof overlays**: when layering decorative roof shells onto base building prefabs, seat eaves cleanly onto the base structure with zero midair gap, while checking that dormer windows, doors, and balconies remain unobstructed.
   - **Street props & stalls**: seat all legs/bases (tables, racks, crates, baskets, signs, lamp posts) firmly on the local floor surface (`gap ≤ 0.02 m`) with clean horizontal spacing between neighboring props and retaining walls.
   - **Foliage & rocks**: keep rock outcrops, tree trunks, bushes, and cliff layers clear of walkable stair treads, road centers, railways, and shop awnings.

### Reference-driven layouts

**大陆来源优先。** 在用户允许的范围内，按缺少的证据选站。用原神官方提瓦特地图（大陆版）定位岸线、道路、地标和建筑占地，用 B站实机漫游、航拍或多角度视频核对高差、转折和遮挡，用米游社的实景截图和建筑考据补立面细节，用 B站 BWIKI 的地理志和地标条目核对主视角。先用中文地名、建筑名和视角站内检索。某站不可用时先换适用的大陆来源。仅在大陆资料无法覆盖关键视角或版本时，针对缺口补查境外来源，并在 `work/reference_checklist.md` 记明补查原因。无需为凑图数遍搜各站。

**节省代理流量。** 先看标题、缩略图和时间点，按需查看原图或关键帧，复用已核实的本地资料，避免整段视频、批量原图和重复下载。可控的第三方参考资料请求先直连，直连失败、不稳定或明显过慢时才用已配置的 Clash。保持全局代理设置和 OpenAI 官方端点路由不变，路由无法控制或核实时如实说明。

Shortlist by source, caption and angle before opening images. Inspect relevant visuals in [small local batches](geometry-and-visual-qa.md#low-traffic-review) and use targeted crops for uncertain details. Reuse an existing observation for the same image and question. A caption, image hash or generated sheet alone does not establish what was seen. Keep source URLs and feature notes in the checklist.

For scenery or a photo spot, compare references that show the planned view, how the player reaches it, and how the foreground meets the ground. Use the [scenic composition guide](./scenic-composition.md) for choosing asset families and reviewing clutter after dressing.

**For an original build that takes visual inspiration**, search the web before blockout, or stay within the user's specified sources. Inspect references for the missing design decisions. For complex scenes, 8–12 distinct images is a planning estimate. Stop when you can explain the relevant shapes, surfaces, scale and views. Look for views and details that answer a modeling question, such as street-level entrances, roof profiles, material close-ups, or a human-scale element. When the user asks only for the style of a game, study its palette, materials and architectural motifs to design an original layout. A request to build a specific existing location follows the matching workflow below.

**For a requested match to a specific target**, complete the following steps for a user-authored design, a real-world subject or a specific depicted location, including a named game landmark. The target can be a supplied image, a named subject, or a visual shown in a linked source. Use the primary target to settle its visible features and framing.

1. **Before blockout or edits, search and inspect.** Open and inspect the supplied target, or select and inspect a primary public view of the named target. Search online even when a primary image is attached unless the user limits sources to supplied material. Respect that limit throughout. For a complex subject, **15–25 distinct useful images** can help plan effort. Judge readiness by coverage of the requested views and features. Stop when the relevant decisions are supported. Omit irrelevant angles, e.g. the back of a flat painting. Start with other angles of the same subject and version. Broaden to source-language names, front, side, rear and overhead views, detail shots, dimensions, and human-scale references as needed. For a one-off design, search related construction and details by what is visible in the supplied view. Open the images or specific video frames at enough resolution to see the relevant features. Use search results and captions to locate visuals. Count only visuals you actually inspected, with reposts and duplicate crops counted once.
2. **Record what each image supports.** In `work/reference_checklist.md`, record the target and version, search queries when used, source links or local files, angle or timestamp, and visible features or proportions learned from the inspected views. Distinguish same-subject evidence from analogous examples used to infer unseen details. If same-subject imagery is sparse, document the coverage, inspect related views separately where useful, and label inferred features. Use an accessible browser or image viewer when a dedicated image search tool or the first source is unavailable. If search or essential visual inspection is still blocked, record the incomplete step and mark the affected match as pending verification. Continue independent preparation, such as checking input files, measuring assets, or rendering the pre-edit model. Resume the affected matching work once the evidence is accessible or the user sets a narrower scope.
3. **Compare before fitting.** For each consequential gap, record the decision, visible evidence and inferred part. For example, a frontal view can support a portal's width but leave the depth of its passage unknown. Set the target beside a blockout render, or beside a pre-edit render of the existing build. For 3D match camera position, framing, and perspective and render `vista_ref_match.png`. Use `b.add_vista("ref_match", ...)` when building with the scene builder or `render_preview.py --cameras` with a saved camera file for an existing scene. Pass `--require-vista ref_match` for both renders, then follow the [comparison example](art-comparisons.md). For 2D use the same crop, orientation, and scale. Compare silhouette, relative proportions, layout, major openings and negative space. Use a shared visible width, height, or known feature as a scale anchor. Check other views where they establish depth or details. Log discrepancies and correct the structure before detailed fitting or decoration. [Camera setup](./geometry-and-visual-qa.md#3-visual-verification-protocol)
4. **Compare the finished result before handoff.** Rerender the same matched view and compare it side by side with the target and the supporting views relevant to the changed parts. Compare landmark spacing, outline, visible details, color and material boundaries. Save the first and final renders under separate output directories such as `work/renders/baseline/` and `work/renders/final/`. Record the comparison paths, differences, corrections, and recheck results in the checklist. Report consequential gaps that remain due to source coverage, view uncertainty, or native piece limits.

When the target image shows a road, give it a dedicated comparison in both passes. Trace its visible centerline, bends, junctions, and endpoints. Compare width against nearby doors or buildings, and use supporting views to check slopes and level changes. Then match visible paving, curbs, walls, and planting along the route. Mark parts beyond the visible route as inferred where supporting views are unavailable.

#### Landmark layout check

**地标复刻的白模验收。** 按委托范围核对以下内容，证据与复查结果记入 `work/reference_checklist.md`。

- **先定位。** 确认原型、版本和范围。街区或整城优先取得同版本地图或俯视图，统一朝向，用可辨认的桥头、路口等共同点校准比例。对照同向白模俯视图，逐区核对岸线、水道、山脊、主次道路、广场留白以及主要建筑的占地、朝向和间距。缺平面图时用多角度影像交叉定位，标记推断部分。
- **再核高差和形体。** 用沿街、侧面或高处视角确认坡道、台阶、桥岸和各层落点。主要建筑逐栋对应参考，核对层数、屋顶轮廓、入口与相邻建筑的连接。单体任务聚焦外形、比例和与场地的衔接。
- **纠偏后再细化。** 将原图与 `ref_match` 白模并排检查，辅以俯视或侧视核对深度。地形、道路走向、主要建筑位置或轮廓明显不符时，先改白模再复看。关键关系缺证据时先补查，仍无法核实则标记待核，不得擅自改成原创布局。件数紧时先减次要装饰，保留可识别的空间关系。成品沿用同一组原始参考复核。几何审计、件数和文件回读不能替代相似度验收。

**可执行证据复核。** 三维地标白模或修改前的基线和成品分别跑以下命令。需要 Pillow，与 compare_vistas.py 共用渲染清单读取逻辑。缺少依赖时保留原图、记录和对应手查证据，注明待测。命令只读取本地文件。

~~~powershell
python -B scripts/check_landmark.py work/landmark.json --stage blockout
python -B scripts/check_landmark.py work/landmark.json --stage final
~~~

在 `work/reference_checklist.md` 中记来源、版本、图像裁切与对应视角、量点依据、覆盖区域、容差选择理由、偏差和处理。将下列清单保存在 `work/landmark.json`，路径相对清单。示意值均须换成实测。白模时可省略所有 final 项，复核成品时保留白模证据。先定主要地标、控制点及容差，不能为过检事后增大容差或删掉偏差大的点。

~~~json
{
  "target": "单体入口及版本",
  "scope": "building",
  "pending": [],
  "blockout": "renders/baseline",
  "final": "renders/final",
  "views": {
    "ref_match": {
      "role": "detail",
      "source": "原始来源、角度或时间点",
      "image": "refs/front.png",
      "sha256": "原始对照图的 SHA256 小写十六进制",
      "tolerance": 0.03,
      "blockout": {"sha256": "白模图哈希", "review": "说明实际差异和修正结果"},
      "final": {"sha256": "成品图哈希", "review": "说明复看结论和剩余推断"},
      "points": {
        "左门柱脚": {"reference":[0.21,0.83], "blockout":[0.20,0.82], "final":[0.21,0.82]},
        "右门柱脚": {"reference":[0.79,0.83], "blockout":[0.80,0.83], "final":[0.79,0.83]},
        "屋脊顶": {"reference":[0.50,0.12], "blockout":[0.51,0.12], "final":[0.50,0.12]}
      }
    }
  }
}
~~~

- 街区、整城及多层场地用 `scope=site`。保留 `ref_match` 主视角，另加具名机位确保包含相互独立的 `role=plan` 平面或高处布局证据以及 `role=height` 侧面或沿街高差证据。主视角可兼任其一，`detail` 用于局部。多区增补对应机位。按机位名分别用 --require-vista 渲染到两套目录。仅一张照片无法确定绝对高程，无法证实的关键关系列入 pending，未获支持的次要细节单列为推断。
- 原图沿用未改内容的对应视角，需裁切时保留原件和裁切记录。图像长宽比与渲染一致。每个机位至少选三个相互分散、不共线的对应点，如桥头、路口、楼角。坐标从左上角起，向右和向下，按各自图宽、高归一化。误差为两个归一化坐标间的欧氏距离。tolerance 是该视角按图像精度和用途约定的上限。实看后用 Get-FileHash -Algorithm SHA256 取小写哈希，写明本次所见。两版机位、焦距与剖切状态须保持一致。
- 退出码 0 表示已声明证据齐全且偏差在限内。1 表示量点超限或 pending 中有未决事项，2 表示清单、图片、哈希或机位错误。非零时先修正并重跑。工具不识别图中对象，不能代替对原始参考、控制点真实性、未覆盖街区和视线遮挡的人工核对。

## 3. Preventing Visual Artifacts

- **Z-Fighting / Coplanar Flicker**: When two upward-facing slabs overlap horizontally by more than a small seam, either trim the overlap edge cleanly or separate their top surfaces by `~10 mm` (`0.01 m`) so depth-buffer fighting cannot occur.
- **Material & Color Richness**: Build deliberate material and color variety across stone, wood, roof tiles, foliage, cloth, and warm lighting accents—avoid flat monochrome spans. When cloning slabs or rocks to patch gaps or build transition wedges, clone from an adjacent visible asset with matching material and color tint—never patch dark stone roads with raw bright white blocks, or warm sandstone cliffs with flat cool-grey boxes.
- **Terrain Distribution & Low Asset Repetition**: Distribute landforms, rock clusters, vegetation, and architectural dressing organically across varied elevations and sightlines rather than flat uniform grids. Break up repetition by combining multiple official prefab families, varying yaw/pitch/scale where physically natural, and pairing hero focal pieces with secondary and micro dressing.
- **Wall and cliff junctions.** Inspect the visible base at eye level. Where a change of surface looks pasted on, seat a plinth, vary the bank or group planting where soil would collect. Keep continuous joints on designed facades, clear paths and quiet backgrounds.
- **Intentional Art Direction**: Preserve deliberate stylized elements (such as floating mystical rock strata or multi-tier eaves) when they belong to the design intent; distinguish structural bugs from intentional fantasy geometry before editing.

### Standard Naming Prefixes (For Reliable Automated Audits)

`audit_scene.py` classifies entities using prefab catalog metadata first and entity names as fallback. Use clear semantic prefixes so `clipping`, `composition`, and `cutaway` checks never silently skip unnamed props (`prop_01`, `obj_a`):

| Role | Recommended Prefix | Role | Recommended Prefix |
|---|---|---|---|
| Terrain / ground / road | `ground_`, `road_`, `stair_` | Building / wall / roof | `house_`, `wall_`, `roof_`, `ceiling_` |
| Bridges & piers | `bridge_`, `pier_` | Openings | `door_`, `window_` |
| Railings & fences | `rail_`, `fence_` | Lighting | `lantern_`, `lamp_` |
| Foliage & rocks | `tree_`, `bush_`, `rock_`, `cliff_` | Street props & signs | `stall_`, `table_`, `crate_`, `sign_`, `awning_` |

## 4. Common Modeling Anti-Patterns & Composition Guardrails

Avoid the recurring failure modes observed in automated multi-scene builds:

- **No bare rectangular "cake-cut" bases or water tanks**: Never leave a single large box exposed as natural terrain, cliff plinth, or water body—break straight silhouettes with overlapping offset discs, stepped rock skirts, or perimeter reefs.
- **No "wedding-cake" stacked towers or thick-block walls**: Avoid uniform outward-flaring ledges on every tier of a tower/cylinder; express structure through taper, vertical seams, or slender spaced rings.
- **Seal underground shafts & cliffs with a solid outer shell**: Wrap deep pits or vertical cliff faces with an exterior fill volume so orbiting never reveals a hollow thin cylinder.
- **Plan a readable hierarchy.** When there is a landmark, use silhouette, location, negative space or local contrast to distinguish it. A low shrine can stand out against a quiet hill. Preserve deliberate low contrast, ordered repetition or multiple color groups when the brief calls for them. Test [shape](shape-language.md) and [light](lighting-and-atmosphere.md) separately.
- **Review heavy use of basic primitives against the intended style.** Modern-city scenes default to 3D basic primitives. Use the [primitive assembly guide](./primitive-building-and-dressing.md) to inspect facade depth, skyline variation, and street-level dressing. For other architectural or landscape scenes where primitives are incidental and `primitive_ratio` exceeds `60%`, check whether catalog assets improve the intended appearance or fit.
- **No stepped-cube gables, mansards, or arches**: Clip gable/side walls strictly below the exact roof slope plane (`z <= roof_z(y) - margin`), and keep bridge stair treads strictly above the arch intrados.
- **Region-authentic roof curvature & under-eave envelope**: Never approximate Chinese roofs with convex helmet/loaf domes—use verified curved tile prefabs (`20002144` + `20002143`). Note that `20002144`'s main stepped tile slope bows **above** the straight ridge-to-eave chord by `~0.12–0.25` rise while only the final ~10% eave tip curves upward (`飞檐翘角`). Measure curved roofs and gables with `scripts/prefab_shape.py` and keep under-eave gables/bargeboards strictly below `roof_envelope` `h_low(t)`.
- **Two-point anchorage on every beam, lintel, brace, and rail**: Never leave horizontal rails, lintels, or underside struts terminating in mid-air; snap both endpoints inside supporting posts/walls.
- **No disc-pasted water, bare-stone planting, or placeholder bar "calligraphy"**: Never stack flat cyan discs on grass for streams/ponds, never plant bamboo/trees on bare stone slabs without planters, never simulate signboard calligraphy with blank yellow rectangles, and always seat standalone statues/Paifang on a dressed plaza/courtyard base.
- **Lighting & voxel QA hygiene**: Use `render_preview.py --lighting night|dusk` for night-market/lantern scenes and `--lighting overcast` for small-voxel pixel-art builds (prevents harsh 45° diagonal shadows from mimicking triangulated creases).
