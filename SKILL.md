---
name: miliastra-crazyworld-3d-modeling
description: >-
  Build, refine, audit, or export geometry and scene assets for Genshin Impact
  Miliastra Wonderland (千星奇域) using native prefabs or primitives, Blender,
  and .gia. Use this CrazyWorld (疯狂世界) skill for props, pixel or voxel art,
  buildings, routes, levels, prefab lookup, geometry diagnostics, and GIA
  export or readback.
  General Blender, Lua, and gameplay-node work belong to their own workflows.
---

# 千星奇域 · 疯狂世界 3D 建模

## Choose the route first

| Request | Entry point | Needed for this route |
|---|---|---|
| Find Miliastra prefabs | `python -B scripts/search_prefabs.py` and the [prefab cheatsheet](./references/prefab-cheatsheet.md) | Python and the prefab catalog. Add Blender and the display meshes to measure or render a prefab. |
| Export or check a GIA from a `.request` or native components | [Offline GIA commands and compatibility](./scripts/offline_gia/使用说明.md) | Python and the supplied data. `--blend` also needs Blender and a compatible embedded scene snapshot. |
| Build or revise a prop (单件道具), building, road, terrain, or gameplay space | [Minimal Blender build](./references/getting-started.md#build-a-small-scene), [scene craftsmanship](./references/scene-craftsmanship.md), and [geometry checks](./references/geometry-and-visual-qa.md) | Blender for `.blend` work. Add the catalog and native display meshes for real prefab previews. |
| Build native pixel, geometric, or voxel art | [2D primitive art](./references/2d-primitive-art.md) or `scripts/voxel_art.py` | Use Blender for geometry previews and editable `.blend` output. A completed native component list can export to GIA with Python alone. |

Check the prerequisites for the selected route using [setup and Blender executable discovery](./references/getting-started.md). Run the matching smoke test when using a new backend or preparing a substantial build. Proceed with the work supported by available tools. Ask only when installation, an unavailable path, or a fallback materially changes the requested result. Identify any bounding-box proxies before relying on visual or placement checks.

Use the specified artifact types, limits, and export mode. For a one-line request for a finished Miliastra scene, default to a new working folder, an editable `.blend`, a locally verified `.gia` when supported, and an interactive WebGL preview (`preview.html`). Retain the companion `.request` for reproducible export. Default to `unlimited` for add-on export payloads and scale the entity budget generously to match scene scope (for example, `2,000–4,000` entities for a large scene). When the target scale or entity budget is uncertain, ask the user before building; otherwise enforce any explicit cap. See [routes, backend choices, and budgets](./references/routes-and-capabilities.md). Keep original inputs read-only and revise a working copy.

## Build and refine

- Prefer official prefabs for structures and scenery. Use primitives for custom transitions or intentional geometric styles. Measure unfamiliar assets and tight fits with `scripts/prefab_bounds.py`. Pass the [per-scene bounds file](./references/prefab-cheatsheet.md#measure-and-use-prefab-bounds) to `MiliastraSceneBuilder(bounds_path=...)` before placing prefabs. `b.fit(...)` uses those measurements for the Z anchor of upright or yaw-rotated prefabs. Inspect the actual transformed mesh for tight fits.
- **Keep asset repetition low, especially buildings (降低素材重复度，尤其是建筑).** Repeated houses are the most obvious sign of a generated scene. Before placing buildings, shortlist several building prefabs or kitbashed archetypes. By default use each building prefab ID at most twice per scene, never as neighbors or in the same hero view. When the catalog runs short, make each reuse a distinct variant (annex, wing, porch, roof, facade, base); yaw or position jitter alone is not a variant. Alternate prefab IDs for freestanding props, trees and rocks; modular parts such as fences and wall panels may repeat. Follow the [repetition budget](./references/macro-worldbuilding-guide.md#reduce-asset-repetition-降低素材重复度) and fix `repeated_building_prefab` and `clone_army_grid` audit findings unless the brief asks for uniform rows.
- For a small prop, check silhouette, proportions, mounting or grounding, and material from useful angles. Use blockout and fit for scenes with meaningful layout, connectivity, or clearance constraints. Shape natural terrain distribution and build rich material and color variety rather than flat monochrome spans. Read [macro worldbuilding](./references/macro-worldbuilding-guide.md) for multi-building layouts and [interiors and gameplay](./references/gameplay-and-interior-guide.md) for collision, traversal, cutaways, and assemblies.
- For an original scene inspired by a regional style, see the [style guides](./references/region-style-guides.md). When comparing with a supplied reference, read the [reference-driven workflow](./references/scene-craftsmanship.md#reference-driven-layouts). Use `b.add_vista("ref_match", ...)` for a matched camera when framing matters.
- For transform or appearance issues, read [backend compatibility](./references/backend-compatibility.md). Respect handedness, rotation order, parent matrices, and shear limits. Keep prefab IDs and the supported fields `color_argb`, `color_rgb`, `opacity`, `blend_mode`, materials, collision, and climbing distinct. Use native geometry for critical fits. With proxies, state what the preview can show.

## Export and verify

- For new fixed scenery, default to the plugin-free independent-static backend. Use grouped export for compatible host and decoration hierarchies, or a matched-baseline update to preserve existing IDs, hierarchy, environment, and untouched unknown fields. Confirm supported fields before choosing a backend. The [offline GIA guide](./scripts/offline_gia/使用说明.md) covers rejected inputs, grouped options, snapshot limitations, and baseline files.
- Check the applicable verification stages. **T1** checks valid source data, **T2** confirms the expected `.gia` was written, and **T3** records binary readback and the geometry/visual checks applicable to the request. Report readback and preview coverage separately. A Blender preview or wire readback establishes local evidence. Report in-game verification separately if performed.
- For scene builds and edits, run the relevant [audit and render checks](./references/geometry-and-visual-qa.md) and thoroughly self-review multi-angle preview renders (overview, eye-level, rear/side, and detail views). Check terrain distribution, asset repetition, material and color richness, plus grounding, clipping, and coplanar findings. Use `--expected-float` only for documented intentional cases. Iterate and polish until the scene holds up from every angle and rerun the affected checks before handoff. For export-only requests, verify the file without rendering a scene.
- Deliver the requested files, the chosen mode, and any relevant limitations or unresolved diagnostics. For multi-building scenes, state the number of distinct building prefabs and variants used. Always export and deliver the interactive WebGL preview (`preview.html`, plus its sibling `.glb` if not embedded) on scene handoffs, along with QA renders and the audit report when helpful. Keep intermediate blockout artifacts in the working folder.

For maintenance, see the [regression tests](./tests/regression/README.md).
