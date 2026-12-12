# 同机位美术诊断

先指出**该机位应该看见的具体部位**。从下面挑一个最相似的问题，只改一个原因，再回到原位验证。需要的文件和命令在本页下方。

## 展馆入口 · 配色能解决遮挡吗

委托为“从正门认出完整的红色圆盘，保留展板、展品、建筑和相机”。图中每一行左边是修改前，右边是修改后。依次看原色、灰阶、同一区域的局部。

![门口的深色展板遮住圆盘大半。把展板移到左侧后，圆盘的外轮廓和底座同时露出。](../assets/gallery/entry.webp)

- **可见事实**　左图的红色很醒目，但展板右边缘切进圆盘。灰阶中前板和背墙都暗，露出的弧线很短。只把圆盘调亮仍会留下切口。
- **改变一项**　展板连底座从 X = −0.42 m 平移到 −3.28 m。上方檐口、柱列、主景与光照不动。右图正门能读到圆盘轮廓和浅色基座。
- **复核**　横向 240 点采样，正门的圆盘可见采样由 218/982 到 972/982，原来主要被 `panel_face` 与 `panel_trim` 遮挡。侧面的两版均为 1302/1315。支座与圆盘底边相接，保留这一小处遮挡。侧面看得清，无法保证正面也成立。
- **例外**　若用户要求只改颜色，则保持展板位置，说明遮挡限制。若要入内才揭示主景，在揭示机位检查。数字用于定位原因，不能作为通用通过线。

**再看审计中的两个悬空候选。** 这组模型使用轴对齐的长方体。向下抽样会错过挑檐下方的四根细柱，也看不到檐口侧贴的铜边。用实际网格检查，两版柱顶和 `roof_porch` 底面都在 Z = 4.38 m，四个柱头都落在檐板范围内。`beam_lip` 后面与檐板前面同在 Y = −0.65 m，高度在檐板厚度内。保留接触关系并记下复核结果。不要为消警告移动结构或把它们标成有意漂浮。此处的外接框复核只适合这组未旋转的实心长方体。

## 换一种问题再判断

| 对照 | 画面中发生了什么 | 先做的试验 | 不该破坏什么 |
|---|---|---|---|
| [弯道对照](road-bend-example.md) | 最窄处居中净宽从 2.88 m 到 4.78 m，外侧另有灯笼指向弯道 | 隐藏灯笼复看方向，净宽用实测判断。原案例同时改了护栏、种植与路标，不能把变宽归功于灯笼 | 4 m 目标通道与弯外护栏支撑 |
| [地铁口配色](building-art-cases.md) | 前景横条变黄后更像一道路障 | 固定颜色，另试将横条压薄或嵌入铺地，再看第一步。此处是待试的几何方案 | 只准改色时保留厚度与位置 |
| [石门与机关](room-entry-example.md) | 门外只露出部分方碑，进门后能看清方碑和底座 | 先核对目标是门外即见还是逐步揭示。后者在门外检查开口，进入后检查方碑 | 机关位置和实际行走高度 |
| [连续回廊](macro-worldbuilding-guide.md#repetition-at-a-route-decision) | 扶栏跨过门前，玩家无法进入 | 仅在落脚处断开一跨，从上一个转折复看 | 其余跨距、柱列的节奏与临空边防护 |
| [双涵道勘探艇](hero-props.md) | 降件时容易让环口合成实心饼 | 先合并次要叶片，再比较俯视的通孔、侧视的首尾 | 叶轮支架和翼根的真实连接 |

## 用自己的两次渲染比较

从技能根目录执行。两次在不同目录使用 `render_preview.py`，为必需机位重复传 `--require-vista entry` 等参数。按图任务换成 `ref_match`。只要一个必需机位缺失、重复或数据无效，先修机位再继续。每次渲染完成后保留 `render_manifest.json` 和相邻 PNG。

```powershell
python -B scripts/compare_vistas.py work/baseline work/final --vista entry --out work/entry.png
```

对照脚本需要 Pillow。它按原始机位名检查清单、文件校验值、取景、分辨率、灯光和色彩设置，输出两列彩色和灰阶小图。可加 `--crop X Y 宽 高`，从原图左上角按像素截取同一局部。仅比较光照时加 `--lighting-study` 允许灯和背景改变，仍固定镜头和曝光。它无法证明只改动了某个物件，局改需另核源数据。比较图生成后仍须实际看图。按图还原另把用户目标与两个阶段分别对照。

清单只比较已记录的设置，例如灯型、能量、位置、阴影开关、太阳角度和灯面尺寸。自定义灯光节点、世界节点、合成处理和外部贴图还需另行核实。

## 复做展馆案例

用[环境检查](getting-started.md#resolve-the-blender-executable)找到 Blender。示例为基础图元教学片段，生成两份独立的工程、机位和诊断，输出在工作目录。最后一条命令也可用于从源码重新生成图版。

```powershell
$blender = (python -B scripts/doctor.py --skip-blender-probe --json | ConvertFrom-Json).blender.path
$common = @('--factory-startup','--background','--disable-autoexec','--python-exit-code','1','--python')
foreach ($stage in @('blocked','clear')) {
    $f = "work/gallery/$stage"
    & $blender @common examples/gallery/build.py -- --stage $stage --out $f
    & $blender @common scripts/render_preview.py -- --blend "$f/court.blend" --request "$f/court.request" --require-vista entry --require-vista side --width 800 --height 450 --lighting day --out-dir "$f/views"
    & $blender @common scripts/check_visibility.py -- --blend "$f/court.blend" --request "$f/court.request" --subject-prefix sun_disc --width 800 --height 450 --samples 240 --out "$f/visibility.json"
}
python -B scripts/compare_vistas.py work/gallery/blocked/views work/gallery/clear/views --vista entry --crop 216 114 368 224 --out work/gallery/entry.webp
```

[检查脚本的采样范围与局限](visibility.md) · [展馆源码](../examples/gallery/build.py) · [完整审计](geometry-and-visual-qa.md)
