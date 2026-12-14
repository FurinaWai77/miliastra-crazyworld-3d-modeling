# 从油画抠图、椭圆拟合到折叠纸雕

任务提到油画拟合、前景立起、折叠画、纸雕或精简已有椭圆画时，沿用请求或已有工程的参考图、主视角和物件预算。平面画可以从第 2 节直接进入已有的平面导出器。以下命令从技能根目录运行，输入、缓存以外的中间结果和导出物放在项目工作目录。示例变量 `$w` 指向这次拟合的绝对工作路径，`$blender` 为已定位的 Blender 可执行文件。

## 1. 描轮廓，保存前景，补全背景

1. 将参考图转成方向已校正的 RGB 图，裁去画框。保留一份原始裁图；各层共用同一坐标系。用原画检查一次粗分层。为每个要独立站立的对象或同深度物件组描一个蒙版，顶点加在尖角、凹口、转折和基脚处。细船桨和尖塔可在放大图上描，再按比例映回。反射、投影一般留在水平面。
2. 蒙版与输入图同尺寸，白色为前景。也可传多边形 JSON：`{"size":[W,H],"polygons":[{"outer":[[x,y],...],"holes":[[[x,y],...]]}]}`。描点以左上像素中心为整数 (0,0)。孔洞可表达桨与船员之间的水面。一幅蒙版可含多个分离部件；需要不同基脚的对象仍要保存各自蒙版。
3. 色调修边只用于轮廓附近。例：柏树比周围的蓝天更暖、更暗，距离场与局部色差结合，在窄带内推移边界。通用暖暗阈值容易吃掉背景；蓝色屋顶、浅色尖塔优先用描好的多边形。把掩模边缘叠到原画上检查，再单独看树尖、桨、负空间。
4. 分别保存前景的**原画颜色**。对所有待移走的前景蒙版求并集，用这张并集补底一次。行补底从同一行缺口两端采水纹并混合，适合小船。大面积遮挡从边缘向内补，每次用已有重叠像素匹配相近高度的完好图块。默认在重叠处羽化；若拼接缝仍显眼，可用屏蔽泊松融合供体梯度。遮挡后的真实纹理未知，检查是否重复出一颗星、是否弯折了水面倒影。

```powershell
python scripts/prepare_painting_cutout.py "$w/painting.png" --polygons "$w/boats-traced.json" --out-mask "$w/boats.png" --fill rows --margin 2 --out-background "$w/clean.png"
python scripts/prepare_painting_cutout.py "$w/painting.png" --polygons "$w/tree-traced.json" --refine cypress --band 4 --out-mask "$w/tree.png"
python scripts/prepare_painting_cutout.py "$w/painting.png" --mask "$w/foreground-union.png" --out-mask "$w/union-checked.png" --fill patches --seams poisson --out-background "$w/clean-sky.png"
```

脚本按参考图和位图蒙版的 EXIF 方向读取图像。多边形坐标以图像的显示方向为准。

## 2. 按层预算，沿笔触拟合

先切开折线两边的背景，再分别拟合。前景以其**原画和蒙版的相同矩形裁区**输入，记录裁区左上角与原尺寸。这样一根小船桨可以用整块局部工作分辨率。例如下面的 250 件近船样例，先把第 1 节生成的 clean.png 裁出天空与水面，再从原图和该船的单独蒙版裁出同一个局部。多艘船独立放置时，对每船重复最后两行并记录各自偏移。

```python
from pathlib import Path
from PIL import Image

w = Path("work/painting")  # 替换为本次工作目录
boat_box = (278, 334, 359, 395)
clean = Image.open(w / "clean.png")
clean.crop((0, 0, 670, 233)).save(w / "sky.png")
clean.crop((0, 233, 670, 520)).save(w / "water.png")
Image.open(w / "painting.png").crop(boat_box).save(w / "boat-rgb.png")
Image.open(w / "boats.png").crop(boat_box).save(w / "boat-local.png")
```

拟合需要 Pillow 和 NumPy，抠图补底还需要 SciPy。有需要时可在普通 Python 环境运行 `python -m pip install pillow numpy scipy`。拟合器初次通过 PATH 上的 g++ 或 clang++ 编译 C++17 核心，之后复用本机缓存。

```powershell
python scripts/fit_painting_ellipses.py "$w/sky.png" --output "$w/sky.json" --budget 120 --max-side 335
python scripts/fit_painting_ellipses.py "$w/water.png" --output "$w/water.json" --budget 90 --max-side 335
python scripts/fit_painting_ellipses.py "$w/boat-rgb.png" --mask "$w/boat-local.png" --output "$w/boat.json" --budget 40 --preview "$w/boat-fit.png" --report "$w/boat-fit-report.json"
```

- **方向场。** 对亮度求梯度，局部累加梯度的二阶乘积（结构张量）。让多数椭圆长轴沿边缘切线，另留随机方向供搜索。这样《星夜》的笔触能随涡旋转向，水面横纹也能自然延展。
- **选片。** 从高残差处抽取候选中心，尝试不同长短轴与角度。每个候选在其覆盖范围内求最佳 RGB 均值，以替换前后的 RGB 平方误差下降量评分。为未覆盖像素设初始代价，前期优先铺形，后期追踪细节。用局部扫描、增量误差和固定随机种子控制开销；对得分最高的候选微调位置、尺度、旋转。蒙版边界参与打分和约束，最终几何保持在画幅内。
- **遮挡与指标。** 按输出顺序重绘，记录每个像素最终属于哪片。去掉完全被遮住的片，按剩余可见像素重算颜色。检查 `mask_coverage`、`outside_mask_pixels`、`min_visible_pixels`、`covered_rgb_rmse` 和透明底预览。覆盖率按工作栅格统计，RMSE 仅覆盖区有效。一条桨只占几像素，整体覆盖率很高也可能丢桨。
- **低预算的细尖。** 有蒙版时比较报告中 `mask_topology_8.components` 与 `covered_mask_topology_8.components`（8 邻接）。用同一工作分辨率比较，原本分开的多艘船应保持分开。一次 25 片的柏树小样覆盖了 86.7%，但原蒙版的一个连通块变成了两个，树尖已断开。此时把树尖或桨单独圈出，给它沿轮廓且与主体搭接的椭圆，或从低对比背景调入预算；复核连通数和局部投影。
- **可选精修。** 在轮廓与分层通过后加 `--refine-passes 1`；还需细化时可试 2–4 轮。按上层遮挡更新当前可见面积，仅在能改善局部拟合的区域试改位置、角度和半轴。700 片《星夜》在本机四轮后，可见 RGB RMSE 从 28.23 降至 26.28。25 片柏树四轮后覆盖升到约 92.9%，断尖仍在，说明连通性要单独检验。
- **件数和速度。** `--budget` 为单次拟合上限；实际件数读 `shape_count`。总预算严格时，先给树、船、尖塔及关键天体留量，再分给大面积底色。件数不足时可提高局部分辨率，或把余额分给有真实残差的层。减件时以新预算重新求解，保留遮挡前后的颜色与轮廓。从短边只有几像素的特征开始检查，优先裁区或提高 `--max-side`；候选方向或尺度不佳时再增加 `--candidates`。需要精修局部涡旋时，给该区域单独的掩模及预算，并在合成图上复核重叠顺序。
- **两画的分配实例。** 《日出·印象》5000 片中，三船及人物占 900 片，港口占 480 片，留住桨旁的空隙与船底倒影。《星夜》从 8000 片重拟合到 2000 片时，天空 1080、地面 265、山脊 75、柏树 320、村庄 260。这些是具体构图的分配例子。内置快速拟合器在 384 像素长边、96 个候选下测试《星夜》整画，700 片和 50 片都覆盖超过 99%，但可见像素 RGB RMSE 分别约为 28 和 39，减件主要损失细笔触。本机暖缓存实测 700 片《星夜》整画约 1 秒、120 片柏树蒙版约 0.2 秒，只计拟合命令内部处理；工作分辨率、候选数、CPU 和编译器都会影响耗时。

## 3. 将二维椭圆折成立体

采用从 −Y 朝 +Y 的正交主视角，俯视角为 θ。设每原图像素宽 s 米，图宽 W，折线行 f，竖立对象基脚行 b。令 x、y 为同一原图的连续边界坐标，图像 y 向下。拟合器 JSON 的第一个像素中心已是 (0.5,0.5)。把裁区拟合坐标按尺寸缩放后加裁区偏移，半像素换算一次即可。

| 部位 | Blender 中心坐标 (X,Y,Z)，未加叠层厚度 |
|---|---|
| 水或地面 | ((x−W/2)s, (f−y)s/sinθ, 0) |
| 天空背景 | ((x−W/2)s, 0, (f−y)s/cosθ) |
| 竖立对象 | ((x−W/2)s, (f−b)s/sinθ, (b−y)s/cosθ) |

θ=30° 时，水平纵深放大 2 倍，竖直高度放大约 1.155 倍。中心和**两条半轴向量**都必须经过相同的线性变换。斜椭圆经非等比缩放后，两条向量可能不再正交；用 3×2 矩阵的 SVD 还原主轴及半径，再用原生可染色圆柱 `10009008` 的两个直径及薄厚放置。叠片向镜头方向小幅错开以保持正面投影，需复查斜视时的累计深度。

下面是一份可直接按尺寸替换的清单。示例的原画 670×520，折线在第 233 行边界。天空裁区为 (0,0)–(670,233)，水面为 (0,233)–(670,520)，近船为 (278,334)–(359,395)。`fit_size` 取各输出 JSON 的 width/height，`source_size` 是该裁区在原画中的尺寸；`baseline_y` 用船壳实际接水点确定。文件路径相对清单。

```json
{
  "image_width":670, "image_height":520, "fold_y":233,
  "canvas_width":26.8, "elevation_deg":30, "expected_count":250,
  "layers":[
    {"name":"Sky","plane":"backdrop","shapes":"sky.json","fit_size":[335,117],"source_size":[670,233],"count":120},
    {"name":"Water","plane":"ground","shapes":"water.json","offset_px":[0,233],"fit_size":[335,144],"source_size":[670,287],"count":90},
    {"name":"Boat","plane":"upright","shapes":"boat.json","baseline_y":383,"offset_px":[278,334],"fit_size":[81,61],"source_size":[81,61],"count":40}
  ]
}
```

```powershell
& $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python scripts/build_folded_painting.py -- --manifest "$w/painting.json" --out-dir "$w/out" --name painting
& $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python scripts/export_webgl_preview.py -- --blend "$w/out/painting.blend" --request "$w/out/painting.request" --out "$w/out/preview.html"
```

## 4. 用中间结果定位故障

| 观察到的现象 | 优先检查 |
|---|---|
| 桨、树尖或建筑间隙在黑白图中已经消失 | 修描点、保留孔洞，缩小修边范围。 |
| 蒙版正确，拟合预览丢了尖端 | 裁小局部、提高该层工作分辨率或调整预算，查未覆盖像素的位置。 |
| 物件立起来，背后还出现一艘船或一棵树 | 单独查看干净背景，核对前景并集及需要保留的倒影。 |
| 正面月亮变窄或出现斜插的薄片 | 先核对 JSON 主视图，再查半轴 SVD、旋转约定及普通启动 Blender 的实际网格顶点。 |
| 正面已对齐，侧面有悬空、穿底或乱序 | 核对真实椭圆边缘到**该位置的地面上表面**的距离，调整基脚、层序或接触深度；必要时沿主相机视线移动并复测。 |

导出报告的 layer_support 记录真实椭圆相对名义折线、基脚的越界数量与像素距离。upright 的 bottom_minus_baseline_px 为负时，最低轮廓仍高于名义基线。它不含当地地面上表面高度；两层都很厚或地面有洞时，另查真实接触位置。

完成时用 `.blend` 保存的正交视角与原画对齐，用 WebGL 透视预览检查斜视近景和薄片接触。回读 GIA 核对实际件数、颜色与空间变换。游戏内显示由玩家自行审核。
