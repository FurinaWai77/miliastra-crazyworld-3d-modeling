# Interior, Gameplay Level & Modular Scene Guide

Use this guide when building **enclosed interiors**, **gameplay levels** (parkour, PvP arenas, mazes, tower defense, racetracks), or **3D voxel/modular assemblies** where outdoor town rules (`flat_skyline`, `disjointed_backdrop`) do not apply.

## 1. Enclosed Interior Scenes (`--scene-scale interior`)

- **Shell & Anti-Light-Leak**: Give exterior/room walls `>= 0.25–0.40 m` thickness and overlap corner joints by `0.05–0.10 m` so oblique seams never leak daylight. Use a dedicated ceiling/roof naming prefix (e.g., `ceiling_`, `roof_`).
- **Room Clearances**: Ceiling height `>= 2.8–3.5 m` (grand halls `>= 5.0 m`), doorway clearance `>= 2.2 m` tall × `>= 1.4 m` wide, furniture walkways `>= 1.2–1.5 m`.
- **Focal Furnishing (`living_detail_ratio >= 0.15`)**: Anchor each room around 1 hero focal group (dining table, study desk + bookshelf, fireplace/bar counter, tea pavilion dais) with layered micro-props (lamps, rugs, screens, plants).
- **Cutaway QA and audit**. [Resolve the Blender executable](./getting-started.md#resolve-the-blender-executable) before running these commands.
  ```powershell
  & $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python scripts/audit_scene.py -- --blend room.blend --request room.request --checks integrity,grounding,coplanar,clipping,composition --scene-scale interior --out audit.json
  & $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python scripts/render_preview.py -- --blend room.blend --request room.request --out-dir renders --hide-cutaway ceiling,roof,天花板,屋顶 --lighting night
  ```
  Always register 1–2 interior human-eye vistas (`b.add_vista("interior_main", ...)`) inside the room so eye-level shots are never blocked by exterior walls.

## 2. Gameplay-Driven Levels (`--scene-scale gameplay`)

Set explicit `collision` and `climbable` flags on `MiliastraSceneBuilder` (`add_entity`, `box`, `fit`, `place_assembly`) rather than leaving everything default:
- **Playable floors / platforms / arena walls**: `collision=True, climbable=False` (prevents wall-climbing skips in parkour/arenas).
- **Climbable ledges / ladders / vines**: `collision=True, climbable=True`.
- **Purely decorative backdrop cliffs, foliage canopies, light shafts, distant murals**: `collision=False, climbable=False` (reduces physics broadphase cost).

| Gameplay Archetype | Spatial & Readability Benchmarks |
|---|---|
| **Parkour / Obby** | Horizontal jump gap `2.0–4.0 m` (sprint `4.5–5.5 m`), step-up `<= 1.2–1.6 m`, landing pad `>= 1.6 × 1.6 m`; checkpoint safety deck every `8–12` jumps; color-code safe pads vs hazard trims. |
| **PvP / Arena** | Symmetrical or mirrored 3-lane layout (`Assembly` + `mirror_x=True`); low cover `1.0–1.2 m` (crouch/peek), high cover `2.4–3.2 m` (full sightline break); spawn pockets shielded from cross-map sightlines. |
| **Maze / Escape Room** | Corridor width `>= 2.5–3.0 m` (camera comfort), wall height `>= 3.2 m`, `climbable=False`; distinct landmark color/lighting per wing so players never lose spatial orientation. |
| **Tower Defense / Track** | Lane width `>= 4.0–6.0 m` with smooth curves (`spline_line`), continuous outer guardrails (`collision=True, climbable=False`), clear high-ground tower pads (`+1.5–2.5 m`). |

## 3. Modular Assemblies, Curves & 3D Voxel Art

- **Reusable Modules (`Assembly` + `place_assembly`)**: Define a multi-part gazebo, arch, furniture set, or arena cover module once in local coordinates and stamp it with yaw/scale/`mirror_x`—expands cleanly into flat independent static entities (no hosts, no parenting).
- **Curved Paths & Exclusion Scatter**: Use `b.spline_line(...)` for winding roads, river quays, fences, and racetracks. With `b.scatter_avoid(..., avoid=[(x0,y0,x1,y1), (cx,cy,r)], min_dist=2.0)`, exclusion and spacing use prefab pivot points. Set `agent_radius` to the maximum horizontal pivot-to-edge distance after scaling to keep a prefab out of the specified exclusion zones. Inspect the actual meshes where clearance matters.
- **3D Voxel Sculptures / Structures (`scripts/voxel_art.py`)**: Merge adjacent, same-color voxels into `10009001` cuboids and export as independent static `.gia`. The greedy result depends on shape and axis order. If it exceeds the budget, try a different decomposition. Supply RGB or opaque RGBA colors and leave empty cells out of the voxel list.
