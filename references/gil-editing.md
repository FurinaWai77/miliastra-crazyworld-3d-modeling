# 修改现有 GIL 关卡副本

只在用户明确提出检查或修改关卡存档时启用。纯咨询、提供参考文件、普通建模与 GIA 交付不会触发写入。用户只要求检查时仅使用 `--inspect`。保留原始存档，不改游戏目录、不启动客户端、不上传或发布。

## 选择操作

从技能根目录调用 Python 3.10+。使用完整技能目录和标准库。已有原生清单或兼容 GIA 时无需渊星、素材库或 Blender。使用用户指定的底本，避免拿演示模板替代。多份底本或同名实体无法区分时先核对目标。

| 用户意图 | 模式 | 结果 |
|---|---|---|
| 只往元件库放一件家具或建筑 | `gil-prefab` | 新增一个静态空模型元件及 1–999 个装饰物，保留场景摆放 |
| 创建元件并摆放一次或多次 | `gil-place` | 新增一个元件，每个 `--at` 放一个实例，全部引用这个元件 |
| 追加整片街区或独立布景 | `gil-scene` | 按清单的世界坐标逐件新增独立静态实体 |
| 移动已有静态实体 | `gil-move` | 只修改指定实体位置和 Y 轴角度，保留其他轴旋转、缩放与装饰物 |

`gil-place` 每次调用都会新建一个元件。相同物件要摆多次就一次传多个 `--at`。需要复用已有库中元件 ID、覆盖元件、删除物件、改地形数据、改节点图或动态玩法时，当前工具不支持，保留底本并明确说明缺口。

## 查找目标与坐标

```powershell
python -B scripts/edit_gil.py --source work/base.gil --inspect
python -B scripts/edit_gil.py --source work/base.gil --inspect --find 长凳
```

`--find` 按场景实体名包含匹配，最多列前 100 个，核对 `match_count` 和 ID。不要把素材 ID、元件 ID 当成场景实体 ID。位置用游戏坐标 X Y Z，单位米、Y 向上，最后一项为绕 Y 轴的绝对角度（度）。移位时保留原有朝向就传入读取的原始 Y 角。只改朝向时传原坐标。不要从 Blender 的 Z 向上坐标直接照抄。

## 预演、写入和核验

先用 `--dry-run` 看变更，再把同一组参数传给 `--out` 写入新的工作副本。最后用 `--verify` 从原始底本和相同参数重算，核对磁盘文件。此例用长凳清单放置两个朝向不同的实例。

```powershell
$edit = @('scripts/edit_gil.py', '--source', 'work/base.gil', '--mode', 'gil-place',
          '--request', 'examples/no-install/bench.json',
          '--at', '2', '0', '3', '90', '--at', '6', '0', '3', '-90')
python -B @edit --dry-run
python -B @edit --out work/placed.gil
python -B @edit --verify work/placed.gil
```

其他操作沿用相同流程。以下示例中的文件名、ID 和坐标要换成实际值。

```powershell
python -B scripts/edit_gil.py --source work/base.gil --mode gil-prefab --gia work/house.gia --dry-run
python -B scripts/edit_gil.py --source work/base.gil --mode gil-scene --request work/street.request --dry-run
python -B scripts/edit_gil.py --source work/base.gil --mode gil-move --entity-id 1077936135 --at 8 0 4 45 --dry-run
```

- 优先用 `--request` 传扁平静态零件清单或 components JSON。已有兼容 Blender 工程时复用 [GIA 导出](../scripts/offline_gia/使用说明.md)的已核验快照。元件以原点为摆放基点，零件坐标相对主体。独立场景使用世界坐标。按 999 件限制核算每个元件，超限时先优化，不能自行切换成分散实体。
- `--gia` 接受本技能可逐字节重建资产内容的 GIA。元件模式对应 `prefab`，独立场景对应 `static`。分组实体、混合资产、非默认 shell 或 variant、未知字段无法保真时停止，优先找同版原清单。新建静态元件会保留支持的变换、颜色、材质、碰撞和攀爬设置。
- 检查 `before`、`after`、`changed_sections`、分配的 ID 和 `verified`。模板计数含玩家等其他模板，应看增量。N 件元件摆放 K 次会增加 N 个模板装饰记录、K 个场景实体和 N×K 个实例装饰记录。核对 `source_sha256` 不变、预演和写入的 `output_sha256` 一致。仅交付回读通过的副本，失败时不交付测试文件。
- 仅支持已识别的分区和默认页签布局。库写入涉及 4、6、27，摆放另加 5，独立实体涉及 5、6，移动只改 5。保留其他分区、既有记录和未识别字段。工具不新增编辑器预览区记录，不会校验全图预算、原地图建筑穿插、实际游戏表现或发布资格。说明离线验证范围和未实测的客户端行为。

结构资料可参考 [openGil](https://github.com/yang999876/opengil/blob/main/docs/capabilities.md)、[Miliastra-Tools](https://github.com/Ayn1631/Miliastra-Tools) 和 [GIL 分区资料](https://github.com/QHY8IV/miliastra-ugc/blob/main/references/formats/schema/gil.proto)。运行不依赖这些外部项目。
