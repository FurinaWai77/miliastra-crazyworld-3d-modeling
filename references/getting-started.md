# Getting Started From Scratch

Use commands from the skill directory, or pass absolute paths to the scripts. On Windows, verify Python 3.10+ with `python --version` (or `py -3 --version`). On macOS or Linux, try `python3 --version` and substitute `python3` in the examples as needed. Blender includes a Python interpreter if you need a local fallback.

## Check only the required capabilities

| Task | Check |
|---|---|
| Export or verify a GIA with a `.request` or native components | Run the [Python exporter](../scripts/offline_gia/使用说明.md) on the data. Use `--mode primitive-json` for a first-time smoke test. |
| Search for prefabs | Use `python -B scripts/search_prefabs.py --query "台阶" --limit 20`. Set `MILIASTRA_ASSET_LIBRARY_ROOT` or pass `--library` if discovery needs a path. |
| Edit Blender scenes, measure prefabs, or render | Resolve Blender below. Check the catalog and native display meshes as well if building with official prefabs. |
| Use the optional add-on | Check whether `miliastra_ugc` loads in the selected Blender installation. The native prefab preview and offline GIA routes work without it. |

For environment diagnosis use `python -B scripts/doctor.py --json`. Add `--skip-blender-probe` to check files without opening a scene in Blender. The report distinguishes `found` files, `loadable` modules or catalog, `verified` executable probes, and `missing` dependencies. For a prefab scene, inspect both `prefab_catalog` and `native_meshes`. A verified mesh probe loads one recorded sample, so also check `present_files` against `referenced_files` and the actual scene's native/proxy counts.

Use `BLENDER_BIN` / `--blender` for a custom Blender path, `MILIASTRA_ASSET_LIBRARY_ROOT` / `--library` for the folder holding `official_prefab_blender_library.json`, and `MILIASTRA_HOST_DIR` / `--host-dir` for the optional `resources/host` with the add-on. When a route's prerequisite is unavailable, use a compatible route for the requested output or clarify a fallback that would change it. Installing software and signing in require authorization.

## Resolve the Blender executable

Use the actual path from the doctor's `blender.path` field. These PowerShell examples also work when Blender is installed outside `PATH`.

```powershell
$blender = (python -B scripts/doctor.py --skip-blender-probe --json | ConvertFrom-Json).blender.path
if (-not $blender) { throw 'Set BLENDER_BIN to the path to blender.exe.' }
& $blender --version
```

Use `& $blender` in the PowerShell examples. On macOS/Linux, set `blender` to the detected path and invoke it with `"$blender"`. Place `--python-exit-code 1` before `--python` so a script exception gives the shell a failure code. Use `--factory-startup --background --disable-autoexec` for headless work on supplied files.

## Smoke-test the selected route

```powershell
# Python export only
python -B scripts/smoke_test.py --mode primitive-json
# Plugin-free Blender editing and export
python -B scripts/smoke_test.py --mode blender-basic
# Optional add-on APIs and populated prefab catalog
python -B scripts/smoke_test.py --mode blender-ugc
```

Use `--mode auto` for broad environment checks. Export probes use asymmetric sample data and verify static and grouped wire readback. Blender-based probes additionally check parent-child transforms and save/reopen behavior. Use `doctor.py` to check native display meshes. Verify the user's scene and any requested in-game behavior separately.

## Build a small scene

In a new working directory, save this as `build_example.py`. It uses one native primitive and needs only Python and Blender.

```python
import sys
from pathlib import Path

sys.dont_write_bytecode = True
skill_dir = Path(sys.argv[sys.argv.index("--") + 1])
sys.path.insert(0, str(skill_dir / "scripts"))
from scene_builder import MiliastraSceneBuilder, build_and_save

builder = MiliastraSceneBuilder("Example prop")
builder.box("prop", "Example block", -0.5, 0.5, -0.5, 0.5, 0.0, 1.0, [0.3, 0.6, 0.8, 1.0])
build_and_save(
    builder,
    blend_path="model.blend",
    request_path="model.request",
    gia_path="model.gia",
    native_preview=False,
)
```

From that directory, set `$skill` to the absolute path of this skill and run the build and readback.

```powershell
$skill = 'C:\path\to\miliastra-crazyworld-3d-modeling'
$blender = (python -B "$skill/scripts/doctor.py" --skip-blender-probe --json | ConvertFrom-Json).blender.path
& $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python build_example.py -- "$skill"
python -B "$skill/scripts/export_gia.py" --verify model.gia --compare model.request
```

Open `model.blend` to inspect the block. The readback compares `model.gia` against `model.request`. For a prefab build, remove `native_preview=False` and [pass your measured bounds](./prefab-cheatsheet.md#measure-prefab-bounds-and-silhouettes) to the builder.

## Project layout

Keep input files read-only, store build scripts, bounds caches and intermediate checks in a working folder, and put only requested final files in the deliverables folder. Reuse the project's existing layout when available.
