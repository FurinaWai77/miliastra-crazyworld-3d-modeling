# Verified Official Prefab Cheatsheet (`高频预制件速查`)

The official catalog (2,950 prefabs) uses generic Chinese names rather than region names (e.g., searching `"璃月"` returns 0 hits, while authentic Liyue roofs, doors, lanterns, bamboo, and pines live under generic names). Use this empirically verified shortlist to start fast, and measure unfamiliar prefabs before relying on their dimensions.

> The measured bounds in Sections 1–3 use evaluated Blender world-space meshes at scale `(1,1,1)` and rotation `(0,0,0)`, in `(X, Y, Z_up)` coordinates. Sections 4–8 list catalog dimensions.
>
> **Pivot semantics (`pivot_kind`)**: Every prefab falls into one of four Z-origin classes: `bottom` (`|lo.z| ≤ 0.06`), `top` (`|hi.z| ≤ 0.06`, hanging props like `20001172`), `center` (`|lo.z + hi.z| ≤ max(0.1, 0.1·h)`, slabs/rails/primitives), or `offset` (buried roots/foundations). Use `scene_builder.fit(..., anchor="bottom"|"center"|"top")` to place a measured prefab.
>
> **Tinting (`custom_color_enabled`)**: In Blender's native prefab preview, replace (`6700`) at full ARGB blend strength gives affected base colors the same tint. Multiply (`6701`) or a lower blend strength retains more of the original color variation. Inspect detailed foliage and buildings after tinting. See [appearance fields](./backend-compatibility.md#2-prefab-identity--appearance-preservation) for game and preview differences.
>
> **Catalog name & silhouette gotcha**: Official names and AABBs do not always reveal the actual mesh silhouette. In particular, all four triangular gable prefabs (`20001330 石质三角墙`, `20001331 石质三角墙2`, `20001332 石质三角墙3`, `20001368 木质三角墙2`) are empirically **right triangles** (`extruded_right_triangle`, vertical leg at local `+Y`, hypotenuse descending to `-Y`)—not isosceles gables. To build a symmetric Λ-shaped gable without piercing roof tiles, place **two mirrored pieces** whose vertical legs meet on the ridge centerline (`±half_w/2`, yaw `0°` and `180°`). Use `scripts/prefab_shape.py` to inspect silhouettes and curved roof envelopes before tight fits.

## 按画面用途初选素材

从当前目录运行 `python -B scripts/search_prefabs.py --art-role frame --json`。这个小索引从[观景搭配](scenic-prefab-recipes.md)和[机关室](room-entry-example.md)挑选 32 个预制件，只返回本机目录存在的候选。用 `--role` 查通用类别，省略 `--art-role` 搜整个目录。

| 要解决的问题 | `--art-role` | 选材时确认 |
|---|---|---|
| 拉开远景、辨认地标 | `ridge`、`landmark` | 比较高宽和支点，风车叶与塔身分件 |
| 留出视口、做入口 | `frame`、`threshold` | 树冠与门框的实际空隙、台阶高端朝向 |
| 接岸、跨水、停留 | `shore`、`crossing`、`overlook` | 两端支撑、岸面埋入量、护栏视线 |
| 组织植物、强调色、水景 | `canopy`、`accent`、`water` | 近景遮挡、灯具挂点、动态效果的验证范围 |

测量后加 `--bounds work/bounds.json` 读取 `measurement.size`、`pivot`、`measurement_backend`。无记录为 `null`。`size_xyz` 与宽高筛选仍按目录元数据。用途来自案例建议，朝向、空隙与真实接触需另看网格。

## Measure prefab bounds and silhouettes

Use `$skill` and `$blender` from the [small scene example](./getting-started.md#build-a-small-scene). Run measurement and build commands from the same scene working directory. If the catalog is in a custom location, set `MILIASTRA_ASSET_LIBRARY_ROOT` to its library directory before running both commands, so placement and preview resolve the same library. Quote comma-separated `--ids` in PowerShell so commas are not parsed as an array:

```powershell
& $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python "$skill/scripts/prefab_bounds.py" -- --ids "20001008,20002144" --refresh --out work/bounds_measured.json
& $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python "$skill/scripts/prefab_shape.py" -- --ids "20001332,20002144" --out work/shape.json
```

`prefab_shape.py` classifies evaluated silhouettes (`box`, `extruded_right_triangle`, `extruded_isoceles`, `extruded_curve`, `freeform`) and emits `roof_envelope` (`t=0` ridge to `t=1` eave, normalized `[h_low, h_high]`) for curved roofs such as `20002144`. Keep gable walls, bargeboards, and soffits strictly below `h_low(t)` rather than a straight ridge-to-eave chord.

The command records bounds, pivot and `measurement_backend` in the project file. Pass `--refresh` for a critical fit or when the library changes. Without it, IDs in the project file or bundled seed are reused. Missing display meshes are listed under `no_mesh` with a reason and a nonzero exit status. For add-on calibration, pass `--backend plugin --refresh` and use a separate output file when comparing both measurements.

Load the saved file when you create the builder. Use one measurements file per scene.

```python
builder = MiliastraSceneBuilder("Example scene", bounds_path="work/bounds_measured.json")
builder.fit("prop", "Fitted prefab", 20001008, 0.0, 0.0, z_ref=0.0, anchor="bottom")
```

Setting `MILIASTRA_BOUNDS` to the measurement file path before launching Blender also works. An explicit `bounds_path` takes precedence. `fit()` uses the measured bounds at zero rotation. `w`, `d` and `h` set local dimensions before yaw, while `x` and `y` place the prefab pivot. `anchor` aligns the measured bottom, center or top to world Z. For tilted prefabs or a tight horizontal fit, check the transformed native mesh.

## 1. Colorable Official Primitives (`[其他]`)

All support official `appearance.custom_color_enabled` + `color_rgb` via `scripts/scene_builder.py` (`MiliastraSceneBuilder`):

| `prefab_id` | Name | Evaluated Size (`X×Y×Z m`) | Local Bounds | Typical Use |
|---|---|---|---|---|
| `10009001` | 长方体 | `1.00 × 1.00 × 1.00` | `[-0.5, +0.5]` all axes | Walls, beams, trim, plinth aprons, flagstones, coping, plaques |
| `10009008` | 圆柱 | `1.00 × 1.00 × 1.00` | `[-0.5, +0.5]` all axes | Round pillars, stone column bases (`柱础`), posts |
| `10009002` | 球体 | `1.00 × 1.00 × 1.00` | `[-0.5, +0.5]` all axes | Roof ridge pearls (`宝珠`), gate pier finials |
| `10009004` | 三棱柱 | `0.87 × 0.75 × 1.00` | centered | Gable triangles, eave wedges |
| `10009009` | 圆锥 | `1.00 × 1.00 × 1.00` | `[-0.5, +0.5]` all axes | Spire caps, lantern roofs |

## 2. Liyue / East-Asian Architecture (`建筑结构` & `灯具`)

| `prefab_id` | Name | Evaluated Size (`X×Y×Z m`) | Pivot & Orientation Notes (Verified in Blender) |
|---|---|---|---|
| `20002144` | 瓦片屋顶3 | `5.00 × 2.30 × 3.20` | Stepped curved dark-slate tile slope (`extruded_curve`). `Z=[0, 3.2]`, **HIGH ridge at `Y=-1.12`**, LOW eave at `Y=+1.18`. Main tile slope bows **above** the straight chord by `+0.12–0.25` rise, with upturned eave tip in the final 10%—use `prefab_shape.py` `roof_envelope` when fitting gables underneath. Use `yaw=0` for Back (`+Y`) slope, `yaw=180` for Front (`-Y`) slope. |
| `20002143` | 瓦片屋顶2 | `2.30 × 2.30 × 3.20` | Matching curved hip corner. **HIGH apex at `(0, 0, 3.2)`**, LOW eave in `(-X, +Y)` at `yaw=0`. GIL yaw rotates clockwise from top: `0°=(-X,+Y)`, `90°=(+X,+Y)`, `180°=(+X,-Y)`, `270°=(-X,-Y)`. Swap `sx`/`sy` on `90°`/`270°` when non-uniformly scaled! |
| `20001832` | 木质门扉2 | `2.80 × 0.50 × 3.20` | Authentic Liyue carved double lattice door with gold hardware. `Z=[0, 3.2]` (base flush). |
| `20001833` | 木质门扉3 | `1.20 × 0.23 × 2.90` | Single carved lattice door. `Z=[0, 2.9]` (base flush). |
| `20002135` | 木质窗户3 | `1.00 × 0.10 × 1.80` | Dark-wood arched lattice window. `Z=[0, 1.8]`. Rotate `yaw=90` for side walls. |
| `20001307` | 方形石质平台2 | `5.00 × 5.00 × 0.40` | Crisp cut bluestone slab (`青石台基`). `Z=[-0.2, +0.2]` (origin at vertical center). Tile edge-to-edge to avoid coplanar overlap. |
| `20002151` | 石质楼梯 | `4.20 × 2.65 × 1.30` | Stepped stone stair flight. `Z=[0, 1.3]`, **HIGH top step at `-Y`**. Use `yaw=180` to climb toward `+Y`. |
| `20001313` | 石质护栏 | `2.50 × 0.50 × 1.00` | Clean bluestone low wall (`矮石墙`). `Z=[-0.5, +0.5]` → place at `Z=0.50` for flush `Z=[0, 1.0]`. |
| `20001172` | 灯笼 | `0.36 × 0.42 × 1.40` | Authentic Liyue red silk tassel lantern. **Origin at TOP** (`Z=[-1.38, +0.03]`): hangs downward from eave beam! |
| `20001015` | 石质路灯2 | `0.76 × 0.76 × 2.84` | Tall carved stone pillar lantern. `Z=[0, 2.84]` (base flush). |
| `20001014` | 石质路灯 | `1.10 × 1.02 × 1.30` | Low garden stone lantern. `Z=[-0.09, +1.22]`. |

## 3. Courtyard Landscape & Props (`树木`, `植被`, `岩石`, `人造装饰`)

| `prefab_id` | Name | Evaluated Size (`X×Y×Z m`) | Pivot & Grounding Notes |
|---|---|---|---|
| `20002184` | 竹子2 | `3.31 × 3.30 × 10.16` | Liyue bamboo clump. Clean base at `Z=[0, 10.16]` (prefer over `20001003`, whose root goes to `Z=-2.52`). |
| `20001198` | 乔木3 | `4.42 × 3.13 × 4.71` | Authentic Liyue gnarled pine tree (`古松`). `Z=[-0.12, 4.59]`. Also scales nicely (`0.32`) for potted bonsai! |
| `20001199` | 乔木4 | `4.49 × 4.70 × 4.14` | Delicate jade-leafed courtyard tree. `Z=[-0.02, 4.13]`. |
| `20002634` | 山石 | `2.00 × 2.45 × 1.19` | Warm Liyue terracotta/ochre garden rock. `Z=[-0.07, 1.12]`. |
| `20001187` | 灌木3 | `2.29 × 2.22 × 1.58` | Compact garden shrub. `Z=[-0.11, 1.47]`. |
| `20002331` | 盆景 | `2.70 × 2.33 × 1.04` | Hexagonal carved stone planter. `Z=[+0.02, 1.06]` → place at `Z=-0.02` to seat flush. |
| `20002242` | 石质花盆 | `1.07 × 1.09 × 1.53` | Carved stone pedestal flower pot. `Z=[0, 1.53]` (base flush). |
| `20001510` | 竹质条凳 | `1.39 × 0.34 × 0.53` | Liyue bamboo bench. `Z=[-0.02, 0.51]`. |

## 4. Mondstadt / Tavern (`蒙德与欧式木石建筑`)

> Note: Bounds in Sections 4–8 come from **catalog display metadata**; run `scripts/prefab_bounds.py` before tight fits or anchor placement.

| `prefab_id` | Name | Catalog Size (`X×Y×Z m`) | Typical Use |
|---|---|---|---|
| `20001844` | 坡屋顶 | `5.00 × 4.43 × 2.67` | Pitched Mondstadt slate/blue-tile roof section |
| `20002223` | 木质房屋屋顶 | `3.02 × 4.86 × 2.23` | Dormer / half-timbered gable roof cap |
| `20002070` | 石质烟囱 | `0.97 × 0.94 × 2.93` | Carved stone chimney cap |
| `20002197` | 玻璃窗户2 | `1.00 × 0.11 × 1.30` | Framed glass window |
| `20001016` | 木质路灯 | `0.97 × 0.52 × 3.59` | Street timber post lamp |
| `20001078` | 木质壁灯 | `0.72 × 0.91 × 1.39` | Wall-mounted lantern sconce |
| `20001019` | 木质酒桶 | `0.95 × 0.95 × 1.11` | Standing tavern barrel |
| `20001430` | 木质酒桶2 | `0.88 × 1.11 × 0.85` | Horizontal / tap barrel |
| `20001128` | 木质桶架 | `1.82 × 0.89 × 2.32` | Stacked barrel rack |
| `20001169` | 木质招牌3 | `1.00 × 0.48 × 1.63` | Hanging tavern signboard |
| `20001094` | 木质花箱 | `1.65 × 0.97 × 1.02` | Window / patio flower planter |
| `20001682` | 木质圆桌2 | `2.34 × 2.34 × 0.77` | Round wooden tavern table |
| `20001508` | 木质座椅 | `0.55 × 0.65 × 1.00` | Wooden tavern chair |

## 5. Fontaine / Café (`枫丹与欧式街角`)

| `prefab_id` | Name | Catalog Size (`X×Y×Z m`) | Typical Use |
|---|---|---|---|
| `20002154` | 玻璃窗户 | `2.50 × 0.50 × 4.10` | Tall arched Fontaine stained-glass window |
| `20001062` | 石质栏杆 | `5.00 × 0.67 × 1.00` | Ornate carved stone street balustrade |
| `20001119` | 金属路灯 | `0.88 × 0.76 × 5.22` | Tall ornate Fontaine streetlamp |
| `20002970` | 阳伞 | `4.28 × 4.50 × 4.04` | Café patio sun parasol |
| `20002308` | 木质圆桌 | `1.46 × 1.46 × 0.76` | Bistro round table |
| `20002986` | 木质椅子 | `0.52 × 0.65 × 1.15` | Café bistro chair |
| `20003286` | 金属长椅 | `2.38 × 0.79 × 0.93` | Wrought-iron park/street bench |
| `20001987` | 金属告示牌 | `1.13 × 0.51 × 1.45` | Menu stand / street notice board |
| `20001991` | 金属咖啡壶 | `0.25 × 0.22 × 0.58` | Tabletop coffee pot |
| `20001992` | 金属咖啡杯 | `0.31 × 0.30 × 0.23` | Tabletop coffee cup |
| `20002258` | 喷泉组件 | `0.79 × 0.79 × 2.03` | Fountain finial / centerpiece |

## 6. Inazuma / Shrine (`稻妻与神社`)

| `prefab_id` | Name | Catalog Size (`X×Y×Z m`) | Typical Use |
|---|---|---|---|
| `20001137` | 木质鸟居 | `7.77 × 0.91 × 6.08` | Vermilion shrine Torii gate |
| `20001138` | 木质鸟居2 | `9.03 × 1.75 × 8.17` | Grand Inazuma Torii gate |
| `20001180` | 木质神龛2 | `1.15 × 1.04 × 1.58` | Roadside wooden hokora shrine |
| `20001170` | 木质路灯3 | `1.70 × 1.56 × 2.82` | Tall Inazuma wooden lantern post |
| `20001171` | 木质路灯4 | `1.13 × 0.83 × 2.21` | Medium wooden shrine lantern |

## 7. Sumeru / Forest (`须弥与林间木屋`)

| `prefab_id` | Name | Catalog Size (`X×Y×Z m`) | Typical Use |
|---|---|---|---|
| `20001551` | 树叶顶棚棚屋2 | `4.46 × 3.00 × 2.68` | Leaf-canopy forest shelter |
| `20001625` | 木质叶形桌 | `4.11 × 2.18 × 0.84` | Leaf-shaped wooden table |
| `20001616` | 树叶指示牌 | `3.21 × 1.08 × 3.73` | Botanical leaf-banner signpost |
| `20001191` | 藤蔓 | `1.03 × 4.04 × 6.54` | Hanging/climbing vine cluster |
| `20002432` | 藤蔓 | `4.66 × 2.49 × 3.81` | Spreading vine drape |
| `20002182` | 乔木18 | `14.77 × 17.72 × 16.35` | Giant Sumeru canopy tree |
| `20002702` | 木质楼梯 | `3.71 × 3.94 × 2.43` | Timber stair flight for elevated decks |

## 8. Market, Kitchen & Smithy Props (`市集、食肆与铁匠铺`)

| `prefab_id` | Name | Catalog Size (`X×Y×Z m`) | Typical Use |
|---|---|---|---|
| `20001501` | 石质灶台 | `2.38 × 1.41 × 1.74` | Masonry cooking stove / hearth |
| `20001499` | 木质蔬菜展柜 | `2.75 × 1.59 × 1.29` | Market produce stall display |
| `20002010` | 茶炉 | `0.53 × 0.48 × 0.84` | Tea brazier stove |
| `20002557` | 布质门帘 | `2.28 × 0.00 × 3.12` | Hanging cloth shop curtain |
| `20002409` | 木质招牌 | `1.27 × 0.07 × 1.38` | Hanging shop sign (variant 1) |
| `20002410` | 木质招牌 | `1.45 × 0.07 × 1.24` | Hanging shop sign (variant 2) |
| `20001482` | 竹篓 | `0.61 × 0.64 × 0.67` | Woven bamboo basket |
| `20001483` | 竹筐 | `0.76 × 0.76 × 0.83` | Wide bamboo crate |
| `20002418` | 铁砧 | `0.36 × 0.73 × 0.23` | Blacksmith anvil |
| `20001146` | 木质刀剑架 | `1.44 × 0.31 × 1.11` | Weapon display rack |
| `20001144` | 木质矿物箱 | `1.88 × 1.16 × 1.24` | Wooden ore crate |
| `20001530` | 木柄大锤 | `0.21 × 1.71 × 0.43` | Long-handled smithing sledgehammer |

## 9. Reference Liyue Palette (sRGB `0..1`)

- **Vermilion Lacquer (`朱红柱/栏`)**: `[0.56, 0.14, 0.10, 1.0]`
- **Deep Walnut Timber (`深木构梁柱`)**: `[0.20, 0.12, 0.08, 1.0]`
- **Warm Lime Plaster (`暖白粉墙`)**: `[0.89, 0.85, 0.77, 1.0]`
- **Dark Charcoal Slate (`黛瓦/正脊`)**: `[0.16, 0.19, 0.23, 1.0]`
- **Bluestone (`青石`) / Dark Dado (`勒脚`)**: `[0.40, 0.44, 0.49, 1.0]` / `[0.28, 0.31, 0.36, 1.0]`
- **Antique Gold (`鎏金匾额/宝珠`)**: `[0.82, 0.63, 0.22, 1.0]`
- **Courtyard Moss-Earth (`苔地`) / Gravel (`碎石坪`)**: `[0.27, 0.34, 0.22, 1.0]` / `[0.46, 0.43, 0.37, 1.0]`
