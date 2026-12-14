# 布景查重与视角检查

摊车换了款，灯、盆栽、货箱仍可能总在相同位置。批量铺设前先按[用途和安装位置](./decoration-review.md#按用途和安装位置选型)选一段试摆。铺开后从玩家来路、拐角和回望处比较同类组合。先看会连续遇到的不同实例，再看远景。保留原型规定的重复和用于引路的规律。

## 记录参与比较的物件

在生成布景的循环里为每个组合保存一行，统一使用者接近的方向。主件可选摊车、柜台或长椅，按角色给配件命名。把清单放在工作目录，独立于楼号、导出层级和 GIA。已有工程无法确认组合归属时，用视图人工复核，避免按最近距离把邻摊拼进来。

保存工程后，在同一构建脚本里用本次生成的组写清单。以下示例假定已把技能的 `scripts` 目录加入 Python 搜索路径，工作目录下已有本次构建的两个文件。

```python
import json
from pathlib import Path
from check_dressing import bind_groups

groups = [
    {"id":"东市01","kind":"摊位","zone":"东市","anchor":"东市01摊车","members":{"灯":"东市01檐灯","货":"东市01鱼筐"}},
    {"id":"西埠02","kind":"摊位","zone":"西埠","anchor":"西埠02木案","members":{"灯":"西埠02挂灯","货":"西埠02酒坛"}},
]
plan = bind_groups(groups, "work/scene.blend", "work/scene.request")
Path("work/groups.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
```

- `bind_groups` 记录工程和请求文件的 SHA-256。仅用 `--cameras` 时可以省略第三个参数。检查工具会拒绝缺少对应指纹或版本不符的清单。用 `--request` 时还要核对每个成员的实体编号、原名和素材编号。工程重新保存后，先从本次构建记录核实各组归属再生成清单。旧编号可能已被其他物件占用，不能直接给旧清单补新指纹。
- 每组有唯一 `id`、类别 `kind`、主件 `anchor` 和至少一个 `members` 成员。可加区域 `zone`、有意重复的依据 `intent`。依据会随报告保留，仍须看图。
- 对象引用用唯一的工程实体原名（对应清单的 `name`），重名时用最终 `entity_id` 整数。生成阶段的 `local_id` 和素材 `prefab_id` 不代表最终实例。每个实例只在一组出现一次。独立比较不同层次时分开建清单。
- 以同一口径挑主件和关键配件。角色键按功能统一，如「灯」「货」，同角色多件可按用途区分「在售」「待补」。工具只比较同类别且角色键完全相同的组。若另有少量点缀，先对照各组共有的核心角色，再在图中看增减的物件。
- 逐区将清单组数与计划核对。未登记的组合不会被自动发现。工具与[整栋查重](./macro-worldbuilding-guide.md#assembled-building-review)、承托及碰撞审计分别使用。

## 用保存的工程复核

在技能目录运行，示例路径和机位按工程替换。分辨率比例与实际渲染一致。依次重复 `--vista` 指定行进顺序，省略时按相机文件顺序。可用 `--cameras 相机.json` 替换 `--request`，后者用于定位同名的 `.vistas.json`。

```powershell
& $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python scripts/check_dressing.py -- --blend work/scene.blend --request work/scene.request --groups work/groups.json --out work/dressing.json --vista entry --vista corner --width 1152 --height 648 --samples 320
```

1. 看 `summary` 的组数、素材组合数和摆法数。脚本在主件的水平局部坐标中，按实际网格包围盒底面中心比较各配件相对位置。整体平移、偏航、换款不直接产生新布局，左右镜像标为 `mirror_x`。同类按组号排序，与各已有样板逐个比对。每个角色的三维距离容差 `--tolerance` 默认 0.25 米，按道具尺度调整。材质、配件自身朝向、实际挂点和围合效果另看实景。
2. 看 `candidates` 的同屏机位 `together` 和首次看到各组的 `first_seen`。工具逐对比较实际可见的组，候选内各组均相互匹配。不同候选可能共享成员，统计重复对数时按组号对去重。按同屏第二显眼组的射线命中数 `second_hits` 排查。未同屏时沿路对照首次位置。未命中的组只参加全局统计。
3. 用 `views[].object_hits` 找出具体可见的成员。命中数除以 `grid` 两维之积是画面面积估计。工具按可见网格作不透明首命中采样，小物件、遮罩、玻璃和仅渲染可见物件可能失真。检查 `render_only_candidates`，必要时提高采样或补近景。不能用命中数直接判定造型雷同。
4. 回到[三项复核](./decoration-review.md#成组摆法与三项复核)，记录机位、组号、重复的空间关系，以及保留依据或更改结果。先试改变服务面、承托或开口，再考虑替换素材。改完按原机位重看，复查通行与连接。报告只标候选，不给场景打分。

## 设计参考

[Valve 的区域形态与材质对照，第 25–29 页](https://cdn.fastly.steamstatic.com/apps/valve/2008/GameFest08_ArtInSource.pdf#page=25) · [Epic 的分层建筑规则](https://dev.epicgames.com/documentation/zh-cn/unreal-engine/city-sample-project-unreal-engine-demonstration) · [Embark 的建筑变体与识路规律](https://www.sidefx.com/community/making-the-procedural-buildings-of-the-finals-using-houdini/) · [Red Blob Games 的林木间距示例](https://www.redblobgames.com/maps/terrain-from-noise/#trees)
