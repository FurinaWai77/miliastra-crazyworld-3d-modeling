# 可复用预制件组合 · Prefab assemblies

下列配方可直接加入已有的 `MiliastraSceneBuilder`。长度单位为米，局部坐标采用 Blender 的 X、Y、Z 向上；`yaw` 沿用构建器的约定，从上方看顺时针为正。连接点位于通行面或墙端地面，支持整组平移、旋转。每个实例分别计入实体预算。

| 配方 | 原生实例 / 不同 ID | 局部占地 X × Y | 基准点 |
|---|---:|---:|---|
| `terrace` 露台桌椅组 | 4 / 3 | 5.00 × 5.00 | 铺装顶面中心 |
| `wall_corner` 短墙转角收柱 | 5 / 2 | 3.50 × 3.50 | 转角柱底面中心 |
| `stair_gallery` 外楼梯接连廊 | 10 / 4 | 4.20 × 7.65 | 楼梯下口中心 |

进一步看实测构造与玩家视角对照：[直路接弯道与路肩](./road-bend-example.md) · [门洞与跨层楼板](./room-entry-example.md)。

## 露台桌椅组

![圆桌与两条竹凳置于方形石台，两侧留出通道](../assets/kits/terrace.png)

`20001682 木质圆桌2` × 1，`20001510 竹质条凳` × 2，`20001307 方形石质平台2` × 1。条凳沿 X 摆放，中心位于 Y = ±1.50。桌面直径 2.343 m、高 0.770 m，凳高 0.528 m；俯视时桌沿与凳沿最近相距约 0.16 m。桌沿到石台东西边缘各有 1.33 m，可接两侧步道。

连接点 `west = (−2.5, 0, 0)`、`east = (2.5, 0, 0)`。石台底面在 Z = −0.40，独立放在平地上时将组合原点抬高 0.40 m；嵌入铺地时按顶面标高对齐。

## 短墙转角收柱

![两段直角矮墙在角柱两侧收口，两端各有一根略高的柱子](../assets/kits/wall_corner.png)

`20001313 石质护栏` × 2，`20001317 石柱2` × 3。每段墙长 2.50 m、厚 0.50 m、高 1.00 m；原高 2.50 m 的柱子仅沿 Z 缩放为 1.20 m。墙身端面贴到柱面，角柱由两臂共用。

连接点 `west = (−3.25, 0, 0)`、`north = (0, 3.25, 0)` 位于外侧柱面。向北续一段相同的墙时，墙中心取 `(0, 4.50, 0.50)`、`yaw=90`；当前端柱即可作为新墙的起点。

## 外楼梯接连廊

![六级宽石梯接入两侧有护栏、下方用石柱支承的连廊](../assets/kits/stair_gallery.png)

`20002151 石质楼梯` × 1，`20001307 方形石质平台2` × 1，`20001313 石质护栏` × 4，`20001317 石柱2` × 4。沿局部 −Y 上行，梯段宽 4.20 m、进深 2.65 m，顶级高 1.30 m。连廊宽 4.20 m、长 5.00 m，平台底面高 0.90 m，由四根 0.90 m 石柱支承。柱中心在 X = ±1.85 m、Y = −2.90 m 或 −7.40 m，柱底齐下层地面。栏杆内侧净宽 3.20 m。

几何审核能识别连廊柱顶接触。甲板中央跨空，因此可能出现局部悬挑候选。用侧视确认四根柱顶与甲板贴合。

| 连接点 | 局部位置 | 对接方式 |
|---|---|---|
| `foot` | (0, 0, 0) | 下层铺地边缘齐梯脚 |
| `landing` | (0, −2.65, 1.30) | 最高踏面与连廊同高，边缘有约 9 mm 的原生倒角 |
| `exit` | (0, −7.65, 1.30) | 接同高廊道或露台入口，沿 −Y 继续 |

## 在已有场景中复用

从[最小构建示例](./getting-started.md#build-a-small-scene)取得 `skill_dir` 和 `builder` 后，把以下片段放在保存之前。`west` 是露台的局部连接点名；露台转过 180° 后，这个点位于它的世界东侧。示例将这里接到楼梯末端，假设露台下方已有高台，承托面标高为 0.90 m。

```python
import sys
sys.path.insert(0, str(skill_dir / "examples" / "kits"))
from assemblies import add_kit

gallery = add_kit(builder, "stair_gallery", origin=(10, 6, 0), yaw=90, prefix="east-wing")
x, y, z = gallery["ports"]["exit"]  # (2.35, 6.0, 1.3), exit points west
terrace = add_kit(builder, "terrace", origin=(x - 2.5, y, z), yaw=180, prefix="upper-patio")
assert all(abs(a - b) < 1e-6 for a, b in zip(terrace["ports"]["west"], (x, y, z)))
```

## 实测与复核

图中 19 个实例均加载了本地资产库的原生展示网格，包围盒代理为 0。三组共用 6 种 ID。占地来自 Blender 5.3 的求值顶点，图中的影棚地面仅用于呈现接触阴影。通行尺寸是展示网格的几何净距；游戏内角色移动和碰撞仍需在编辑器内试走。

[组合代码](../examples/kits/assemblies.py) · [六种原生网格的局部边界](../examples/kits/bounds.json) · [渲染脚本](../examples/kits/render_kits.py)

从技能根目录运行。先按[准备说明](./getting-started.md#resolve-the-blender-executable)设置 `$blender`，将输出写入自己的工作目录。

```powershell
& $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python scripts/prefab_bounds.py -- --refresh --ids 20001307,20001313,20001317,20001510,20001682,20002151 --out work/kit-bounds.json
& $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python examples/kits/render_kits.py -- work/kit-previews
```
