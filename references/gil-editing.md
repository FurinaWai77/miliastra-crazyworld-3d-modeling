# Edit a copy of an existing GIL level save

Use this workflow only when the user explicitly asks to inspect or edit a level save. General advice, a reference file, routine modeling, and GIA delivery alone never authorize a write. If the user requests inspection only, use only `--inspect`. Keep the original save intact. Leave the game directory untouched and do not launch the client, upload files, or publish anything.

## Choose an operation

Run Python 3.10+ from the skill root with the complete skill directory and the standard library. With a native manifest or compatible GIA, you can work without Yuanxing, an asset library, or Blender. Use the base file specified by the user. Never substitute a demo template. If several base files or entities with the same name could match, confirm the target first.

| User goal | Mode | Result |
|---|---|---|
| Add one piece of furniture or one building to the prefab library only | `gil-prefab` | Adds one static prefab with an empty-model host and 1–999 decorations. Existing scene placements stay unchanged. |
| Create a prefab and place it one or more times | `gil-place` | Adds one prefab and places an instance for each `--at`. All instances reference the same prefab. |
| Append an entire district or independent scene dressing | `gil-scene` | Adds each item as an independent static entity at the world coordinates in the manifest. |
| Move an existing static entity | `gil-move` | Changes only the specified entity's position and Y-axis angle. Preserves rotation about the other axes, scale, and decorations. |

Each call to `gil-place` creates a new prefab. To place the same object several times, supply multiple `--at` arguments in one call. The tool cannot reuse existing library prefab IDs, overwrite prefabs, delete objects, or edit terrain data, node graphs, or dynamic gameplay. For these requests, preserve the base file and explain the specific limitation.

## Locate the target and check coordinates

```powershell
python -B scripts/edit_gil.py --source work/base.gil --inspect
python -B scripts/edit_gil.py --source work/base.gil --inspect --find Bench
```

Replace `Bench` with a substring of the actual scene entity name. `--find` lists up to the first 100 matches. Check `match_count` and the IDs. Use the scene entity ID, keeping it distinct from the asset ID and prefab ID. Supply X Y Z in meters in the game's Y-up coordinate system, followed by the absolute angle around Y in degrees. To move an entity without changing its orientation, pass its original Y angle from inspection. To change only the orientation, pass the original coordinates. Convert Blender's Z-up coordinates before use.

## Preview, write, and verify

Preview the changes with `--dry-run`, then use the same edit arguments with `--out` to write a new working copy. Finally, use `--verify` to recompute the result from the original base file and the same arguments, then check the file on disk. This example places two instances of the bench manifest facing different directions.

```powershell
$edit = @('scripts/edit_gil.py', '--source', 'work/base.gil', '--mode', 'gil-place',
          '--request', 'examples/no-install/bench.json',
          '--at', '2', '0', '3', '90', '--at', '6', '0', '3', '-90')
python -B @edit --dry-run
python -B @edit --out work/placed.gil
python -B @edit --verify work/placed.gil
```

Follow the same steps for other operations. Replace the filenames, IDs, and coordinates below with the actual values.

```powershell
python -B scripts/edit_gil.py --source work/base.gil --mode gil-prefab --gia work/house.gia --dry-run
python -B scripts/edit_gil.py --source work/base.gil --mode gil-scene --request work/street.request --dry-run
python -B scripts/edit_gil.py --source work/base.gil --mode gil-move --entity-id 1077936135 --at 8 0 4 45 --dry-run
```

- Prefer `--request` with a flat manifest of static parts or a `components` JSON file. For an existing compatible Blender project, reuse the verified snapshot from [GIA export](../scripts/offline_gia/%E4%BD%BF%E7%94%A8%E8%AF%B4%E6%98%8E.md). Prefab placement uses the origin as the pivot, with part coordinates relative to the host. Independent scene entities use world coordinates. Check each prefab against the 999-part limit. Optimize over-budget prefabs first. Never switch to separate entities without the user's agreement.
- `--gia` accepts GIA files whose asset contents the skill can reconstruct byte for byte. Use `prefab` files for prefab operations and `static` files for independent scenes. Stop if the tool cannot faithfully preserve grouped entities, mixed assets, nondefault shell or variant values, or unknown fields. Look first for the original manifest from the same version. New static prefabs retain supported transforms, colors, materials, collision, and climbing settings.
- In a dry run, `verified` indicates only that the in-memory structure matches the expected changes. A version field alone cannot guarantee client compatibility. Check `before`, `after`, `changed_sections`, the assigned IDs, and `verified`. Template counts include other templates such as the player, so check the increase. Placing an N-part prefab K times adds N template decoration records, K scene entities, and N×K instance decoration records. Confirm that `source_sha256` stays unchanged and that `output_sha256` matches between the dry run and the write. Deliver only a copy that passes readback. Withhold test files if verification fails.
- The tool supports only recognized sections and the default tab layout. Library writes touch sections 4, 6, and 27. Placement also touches 5. Independent entities use 5 and 6. Moves change only 5. Preserve all other sections, existing records, and unrecognized fields. The tool adds no editor preview records and does not check the whole-map budget, intersections with existing buildings, in-game behavior, or publishing eligibility. State what the offline checks covered and which client behaviors remain untested.

For format details, see [openGil](https://github.com/yang999876/opengil/blob/main/docs/capabilities.md), [Miliastra-Tools](https://github.com/Ayn1631/Miliastra-Tools), and the [GIL section schema](https://github.com/QHY8IV/miliastra-ugc/blob/main/references/formats/schema/gil.proto). The tool runs independently of these external projects.
