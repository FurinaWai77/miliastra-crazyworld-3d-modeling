# 单件道具 · 从轮廓到可导出的模型

先确定玩家通常从哪里、隔多远看到这件道具。选出最能说明用途的两三个形状，例如机甲肩甲与手臂之间的空隙、飞船翼下的开口、椅背和座面之间的比例。保留这个机位贯穿草模与精修。遇到单张目标图，按[参考图搜索与比对流程](./scene-craftsmanship.md#reference-driven-layouts)补搜同一对象的侧面、背面、底面和局部，逐项对照草模与成品。补搜后仍看不到的形体记为推断。

## Skyfin · 双涵道勘探艇

这是一件原创静态陈列模型。设计目标是从斜上方能看到两侧涵道的开口，从侧面能凭前置驾驶舱和翘起的尾翼分辨首尾。下面的草图记录构形意图，尺寸以最终构建为准。

![Skyfin 原创设计意图，俯视标出驾驶舱、开放涵道、后斜撑，侧面标出机头与抬高的尾翼](../assets/skyfin/design.svg)

### 拆成可复用的部件

![Skyfin 分解图，标出驾驶舱、机身、动力段、短翼、尾翼、涵道外壳和叶轮](../assets/skyfin/exploded.jpg)

| 部分 | 做法 | 检查位置 |
|---|---|---|
| 中央机身 | 用拉长的球体建立龙骨和外壳，前段放玻璃舱盖，尾部叠短圆柱做喷口。 | 侧面看舱盖是否突出，后面看喷口与尾翼是否分开。 |
| 半翼 | 在局部坐标建立一组短三角翼、后斜撑和尾翼，把连接涵道的端点作为装配基准。 | 从上方看翼根接入机身、翼尖止于外壳；从后方看尾翼抬升。 |
| 涵道与叶轮 | 短盒沿圆周围出通孔，内层单独安排叶片、轮毂和轴承支架。 | 从正上方检查开口；隐藏叶轮可单查外壳与翼尖。缩小看，环口仍要读得出来。 |

完整构建含 **192 个零件**：中央组 26 个，两侧各 83 个。实际使用长方体 `10009001` × 162、球体 `10009002` × 15、圆柱 `10009008` × 9、三棱柱 `10009004` × 6。涵道的分段占了主要预算。若作品常以远景出现，优先对比减段后的外轮廓和环口，再决定保留多少段。

[构建源码](../examples/skyfin/build.py)中的 `make_half()` 返回完整的半翼总成。机头沿世界 −Y，左右以 X = 0 为镜面。复用时让两次放置共用基准点：

```python
half = make_half()
builder.place_assembly("wings", "R.", half, 0, 0)
builder.place_assembly("wings", "L.", half, 0, 0, mirror_x=True)
```

`mirror_x` 镜像位置并调整朝向，导出时作为同一个静态元件的装饰物。替换成自带单侧舱门、刻字或不对称截面的预制件时，另查左右可见面。活动机构需要在相应后端设置挂点和运动，本例的叶轮保持静态。

### 固定机位检查一次真实修改

![同一镜头下的草模、修订前和成品](../assets/skyfin/stages.jpg)

草模用机身、短翼和两圈涵道建立读形。修订前两侧涵道各向内靠了 0.85 m，翼尖挤进叶片区域；主视图里很难发现。最终把涵道外移，调整短翼和后斜撑的连接。以叶轮轴心为基准，俯视投影中叶片最远到 1.496 m，翼板最近到 1.609 m，两者相差 0.113 m；内圈内缘半径 1.560 m，留出 0.064 m。这是本例的几何测量。

把预览缩到道具在游戏画面中的常见大小，再决定是否继续细分。这个例子优先保留橙色涵道唇边、尾尖和前舱色块；绕模型转到背面时，喷口依然能说明首尾方向。

### 本地复现

在技能根目录运行以下命令，[准备说明](./getting-started.md#resolve-the-blender-executable)给出了定位 Blender 的方法。`--out` 是成品目录，`--renders` 是可选的教学视图目录。两者使用新的工作目录即可。

```powershell
& $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python examples/skyfin/build.py -- --out work/skyfin --renders work/skyfin-renders
python -B scripts/export_gia.py --backend prefab --verify work/skyfin/model.gia --compare work/skyfin/model.request
& $blender --factory-startup --background --disable-autoexec work/skyfin/model.blend --python-exit-code 1 --python examples/skyfin/check_clearance.py
```

构建会写出可编辑的 `model.blend`、静态元件 `model.gia`（空模型主体和 192 个装饰物）、`model.request` 和可离线打开的 `preview.html`。示例渲染使用构建器内置的基本体展示网格。GIA 回读核对实体、变换与外观字段；游戏内材质、角色碰撞和实际镜头由玩家自行审核。

维护本页配图时，可在带 Pillow 的 Python 环境运行 `python examples/skyfin/plates.py work/skyfin-renders assets/skyfin`，从上述视图重新生成爆炸图和同机位对照图。
