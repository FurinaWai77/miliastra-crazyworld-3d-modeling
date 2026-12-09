# 石门与跨层楼板

这个原创机关室从低处石阶进入。沿门廊跨过石门，直走可到上层的水元素方碑，右转可下到侧间。以步行面高度和门洞净空为基准安排墙、梁和楼板，再从玩家视点检查方碑是否容易找到。

![同一机关室的剖视、门外视点和室内视点。剖视可见门外石阶、上层平台和右侧下行楼梯。](../assets/room-entry/room-entry.jpg)

剖视临时隐藏顶板、顶板梁、东墙和入口右侧墙段。右侧两张图使用完整围护，镜头分别在室外地面和室内上层的步行面上方 1.55 m。

## 组装顺序

| 部位 | 摆放与检查 |
|---|---|
| 踏步与楼板 | 石质楼梯 `20002151` 的高端在本地 `−Y`。入口梯旋转 180°，从 0 m 地面沿 `+Y` 上行。石平台 `20001307` 以实测网格对齐高端，门廊、门内落脚区和上层平台的成品顶面统一为 1.30 m。侧间的梯子从同一落脚区降回 0 m。 |
| 门框与墙 | 石质门框 `20003086` 安在 1.30 m 的门廊上。示例的外轮廓宽 4.80 m、高 4.60 m；门洞被内侧石边和多边形拱肩收窄。两翼用石墙 `20001337` 接合，门框上方的横梁各嵌入一侧石墙 0.25 m。 |
| 支承与防护 | 门廊下有短柱和门槛承墙。上层平台由两条墙体和中间短柱托住，临侧间的边沿用 `20001313` 护栏收边。顶板四块分别搭在墙体与顶梁上。 |
| 室内视线 | 把 `10005024` 水元素方碑放在上层尽端，在深色圆台和两盏灯笼之间留出清楚的轮廓。依次检查 `route_01_approach`、`route_02_threshold`、`route_03_relay`。门外先读到石阶和入口，跨入后能看到方碑与右侧平台边沿。 |

## 复做与核对

从技能根目录运行。需要 Blender 和已安装的官方原生展示网格。图版脚本另需 Python 和 Pillow。[环境准备](./getting-started.md#resolve-the-blender-executable)

```powershell
$blender = (python -B scripts/doctor.py --skip-blender-probe --json | ConvertFrom-Json).blender.path
$out = 'work/room-entry'
& $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python scripts/prefab_bounds.py -- --ids "10005024,20001172,20001307,20001313,20001317,20001337,20001338,20001340,20002151,20003086" --refresh --out "$out/bounds.json"
& $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python examples/room-entry/build.py -- --bounds "$out/bounds.json" --out $out
python -B scripts/export_gia.py --verify "$out/room.gia" --compare "$out/room.request"
& $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python scripts/audit_scene.py -- --blend "$out/room.blend" --request "$out/room.request" --checks integrity,grounding,coplanar,clipping,composition --scene-scale interior --ground-z -0.4 --out "$out/audit.json"
& $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python scripts/render_preview.py -- --blend "$out/room.blend" --request "$out/room.request" --out-dir "$out/renders" --width 882 --height 650 --hide-cutaway 'ceiling_,east_cutaway,wall_front_east' --lighting interior --no-sightline-adjust
python -B examples/room-entry/plate.py "$out/renders" "$out/room-entry.jpg"
& $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python scripts/export_webgl_preview.py -- --blend "$out/room.blend" --request "$out/room.request" --out "$out/preview.html"
```

[构建脚本](../examples/room-entry/build.py)对装配后的三角网格以 1 cm 间距沿通行方向投射射线。示例在 2.20 m 净高内测得居中净宽约 **1.96 m**，在 1.60 m 居中净宽内测得净高约 **2.42 m**。`clearance.json` 还记录了四处上层接缝的六点踏面高度（均为 1.30 m），以及墙梁、楼板和顶板的支承测点。下投接地审计可能标出侧向嵌入墙内的两段横梁，实测两端墙梁相交，顶板与梁顶相接。

本例使用 56 个独立静态实体，其中 40 个使用原生展示网格。方碑在这里是空间里的视觉焦点。验证覆盖 Blender 展示网格与本地 GIA 回读。角色通行、游戏镜头碰撞与方碑交互留待编辑器和游戏客户端核验。
