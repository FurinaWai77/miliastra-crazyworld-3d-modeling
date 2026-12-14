# Roads and Terrain · 道路与地形

Use this workflow when a road, track, trail, or terrain crossing affects navigation or the main view. For a standalone path piece, use the local fit and joint checks. For a playable map, trace the complete route network before furnishing it.

## Block out the route and landforms together

1. Mark spawn, destinations, and the main landforms in plan view. Locate ridges, slope toes, valley floor, waterline, and existing structure levels where they affect the route. Draw the main line, branches, and their actual connections, including the return path or reset location where relevant.
2. Choose how each important stretch deals with the landform. Run along a contour for a gentle traverse, fold onto switchback landings to gain elevation, cut into a hillside with a supported shoulder, or bridge a gap between stable landings. Give a waterfront distinct space for through movement and stopping when both are part of the brief.
3. Mark finished elevations at grade changes, landings, crossings, and merges. Walk the blockout in the intended camera before adding decoration. Record where the player first sees each fork, route exit, or destination. For a multilevel or fixed-camera map, draw the route by layer and check the overlapping projection at the actual camera angle.

Use the [reference-driven workflow](./scene-craftsmanship.md#reference-driven-layouts) for builds based on visual references. In the reference comparison, trace the visible road edges, centerline, junctions, and grade breaks. Seek ground-level or side views to distinguish terrain changes from perspective.

## 素材库场景的铺路与衔接

**必须贯穿整条路网。** 整图以素材库搭建时，主次路、广场通行带、台阶、桥面与接岸、门槛、路缘、铺装下的承托和碰撞面都用库内原生件。即使建筑允许图元补形，道路也不能用体素或基础图元。缺合适尺寸时先查其他库件，调整走线、分段、朝向或比例。确实无解时说明缺口，不得悄悄改用方块。仅纯图元任务或用户明确允许的道路例外可混用。

1. **按原型定线。** 用同方向地图标主街、支巷、路宽变化和建筑退界，用同角度街景校对台阶、高差、铺材与街口。资料缺失处记录推演。先打通房门、桥岸、阶口和平台，再做分缝、排水、边石和局部磨损。
2. **连续缓坡。** 小坡度优先用原生斜坡件，按起终点和实测顶面拟合坡度。必要时倾斜合适的原生铺板，禁止密排水平件模拟缓坡。原型明确为台阶时保留台阶。沿中线和两侧检查坡脚、坡顶的纵断面。
3. **三角收口。** 按内侧交点和外侧切线退让直铺砖、路缘及沟槽。用库内三角铺板接合两段路面，宽弯分段扇铺。逐支处理岔口，避免方角穿出、路缘交叉、三角板被盖住或外缘无支撑。
4. **匹配两端颜色。** 在入弯、出弯各取多处相邻铺材的有效底色，考虑纹理和已有混色，避开阴影、路缘和装饰。用导出支持的配色与材质逐片过渡，延续石纹方向、铺缝尺度和路缘明暗。先修几何再调色，同光照对照俯视、斜视与街面实渲，保留地区差别和有意的材质分界。
5. **核对成品。** 按道路用途和实际落脚面交叉查素材 ID，回读 GIA 时包括被遮挡的路基与碰撞层。分别检查显示网格和启用碰撞的通路、净空、接缝、穿插与共面。沿弯道两侧、坡脚、岸线和桥头连续核对实际网格承托，从低侧面、背面与横剖面查底缘断空。排除预览水面，不能只凭中线采样判断接地。

## Fit the road surface and its supports

- **Measure the finished travel surface.** Distinguish its top elevation from the prefab pivot and the bottom Z passed to `b.fit(...)`. `b.spline_line(...)` changes position along XYZ and rotates in yaw. A rising spline can produce stepped horizontal pieces. For a continuous incline, fit native ramps or turn measured pieces to follow the intended grade. Use native triangular paving at bends in prefab-based scenes. Inspect the transformed mesh at both ends and along both edges.
- **Section the critical joints.** Inspect a longitudinal profile through slope toes, crests, and bridge approaches for gaps, abrupt height steps, and grade changes. At the narrowest bend, steep sections, and merges, take a cross-section perpendicular to travel. Measure the supported top width and the usable width between finished rails, rocks, walls, and planting. Check cross-slope, shoulder bearing, retaining geometry, and water level where applicable. For a bridge, inspect the deck meeting each landing, the approach opening, and how the span meets its supports.
- **Check the traffic the map is built for.** Set width, slope, turning space, and sight distance for the intended camera and character or vehicle. Inspect a representative fitted section before copying its construction across the map. Remeasure the dressed route and check local collision settings. The player reviews traversal and collisions in the game.

## 栏杆接缝

1. 沿外沿画出连续走线，标明阶口、登船口等有意留空处。桥端、岸台、转角与阶顶用同一个接点定位，能共柱时只放一根柱和一盏柱灯。先试拼两段斜栏和一段平栏，包含收口柱，再铺全线。
2. 侧看扶手上沿，量同一条边两端的水平距离和高差。直线斜栏仅偏航和缩放时，令实际高差为原件端点高差乘竖向缩放，实际水平距离为原件端点水平距离乘纵向缩放。两者之比应与目标坡度一致。段间有搭接时，在同一接缝截面比较两条上沿的高度。包围盒总高包含栏身，不能当成爬升量。带转折的构件直接量变换后的接点。
3. 沿每条走线逐接点核对。直拼处查上沿错台、横向偏移和断缝，接柱处查两侧横杆是否都伸入同一柱身。即使两段底梁相交或都碰到路面，扶手仍可能断开。批量生成时保留相邻构件编号和计划开口，定位漏段。用掠视近景看通长上沿，反向走过桥头和阶口，核对通行净宽。

## Dress the route by ground type and decision point

- Place native rocks and vegetation in groups that follow water edges, exposed rock, terraces, or forest edges. Match rock layers and slope direction across the road cut. Seat bridgeheads, retaining walls, and rail ends into the landforms visible from the path.
- Use clear silhouettes, material changes, or a small lighting accent at bends, branch entrances, and destinations. Give quieter stretches room to establish the route edge. At the approach to a fork, check that dressing leaves both relevant openings readable. Compare neutral lighting and the intended look when contrast affects navigation.
- At a scenic stop, use the [scenic composition guide](./scenic-composition.md) to fit framing, the standing or seating area, and the view toward the subject.

## Replay the route at the play camera

| Map use | What to inspect |
|---|---|
| Exploration or scenic walk | Approach and return views, landmarks across the terrain, and space to stop outside the travel band. |
| Racing | A full lap at intended speed, crest and bend visibility, checkpoint order, and a usable merge from each shortcut. |
| Parkour | Check the [district below the route](./building-art-direction.md#街区空地与植被) from player height. When gameplay pieces are in scope, also check takeoff, landing and reset views. |
| Tower defense | Enemy path and player access, visible lane edges at turns, and high ground that preserves the view of the contested route. |

Save the whole-route overview and close views of the relevant joints. Compare the same approach before and after each layout or dressing fix. Use the [player-route review](./geometry-and-visual-qa.md#follow-the-players-route) for recording what is visible at each stop.

**默认素材库示范。** 先试[石板接角](../examples/native-corner/build.py)。渊星实测用两块方形石质平台2（20001307）接一块石质三角墙2（20001331），后者绕游戏 Z 轴转 −90° 放平。三件原比例，顶面同高 0.4 米，两条直角边长 5 米。沿两边内外各 1 厘米取样共 196 点，另查斜边内外方向。切角会减少转角净宽，按路线另验玩家净宽和游戏内碰撞。脚本须从技能目录运行，使用独立工作目录。

~~~powershell
& $blender --factory-startup -b --disable-autoexec --python-exit-code 1 -P examples/native-corner/build.py -- work/native-corner
~~~

**案例适用范围。** [弯道](./road-bend-example.md)演示净宽测量，[溪谷环线](./valley-loop-example.md)演示坡度和接岸测量。二者的铺装均限定在用户明确允许对应例外时使用。前者用矩形石板重叠过弯，后者用基础图元做路面和承托。普通素材库任务只借用测量方法。可先测石质斜坡 `20001028`、`20001029`，再试将石质三角墙 `20001330`、`20001331` 放倒作为三角接片。核实朝向、三角面、接缝、材质和实际碰撞后再定，名称和包围盒无法证明适用。

## Layout precedents

- The waterfront tour of 《流光外滩》 shows a street bounded by the building frontage and a waterfront tree line. A separate bank-side path is visible at 00:18. Use the two levels to evaluate street movement and time spent near the water. [Miliastra tour](https://www.bilibili.com/video/BV1ScsP6xEoq/?t=18)
- The Sunveil Forest blockout reserves a flatter footway within the raised land on either side. Establish the roadbed and banks before committing to the location of each rock or tree. [Environment artist breakdown](https://80.lv/articles/designing-tranquil-forest-environment-inspired-by-the-last-of-us)
- In Nordic Solitude, the hillside, cliffs, fences, and roofs lead the eye down a bending street towards the water. Check that scenery reinforces the route when viewed from its approach. [Environment artist breakdown](https://80.lv/articles/building-a-game-ready-nordic-village-scene-with-day-night-lighting-setups)
- The Speedway Race prototype adds an optional jump shortcut to a figure-eight and uses checkpoints and a visible waterfall to organize progression. Map both exit trajectories and check rejoining from the driver's view. [Epic level design notes](https://dev.epicgames.com/documentation/fortnite/speedway-race-with-verse-persistence-template)
