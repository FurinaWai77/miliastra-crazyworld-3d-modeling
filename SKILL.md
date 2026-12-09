---
name: miliastra-crazyworld-3d-modeling
description: >-
  Build, refine, audit, or export geometry and scene assets for Genshin Impact
  Miliastra Wonderland (千星奇域) using native prefabs or primitives, Blender,
  and .gia. Use this CrazyWorld (疯狂世界) skill for props, pixel or voxel art,
  buildings, routes, scenic layouts, levels, visual reference matching, prefab
  lookup, geometry diagnostics, and GIA export or readback.
  General Blender, Lua, and gameplay-node work belong to their own workflows.
---

# 千星奇域 · 疯狂世界 3D 建模

## Required when matching a specific visual target

Treat requests to reproduce a specific subject's appearance as reference matches. Wording such as 还原、复原、复刻、照着这个搭、按图做、仿建、做得跟图里一样 can signal that intent. Apply the [reference match workflow](./references/scene-craftsmanship.md#reference-driven-layouts) to scenes, props, 2D art, and revisions of existing builds, including when a target image is already supplied.

**Before blockout or edits, search online and open and inspect the actual reference visuals.** Record the viewed images, sources, and features in `work/reference_checklist.md`. Compare the target with the blockout or existing-build baseline before fitting, and with the corrected final result before handoff. Use the workflow's evidence checks when sources are sparse or access is blocked.

## Choose the route first

| Request | Entry point | Needed for this route |
|---|---|---|
| Find Miliastra prefabs | `python -B scripts/search_prefabs.py` and the [prefab cheatsheet](./references/prefab-cheatsheet.md) | Python and the prefab catalog. Add Blender and the display meshes to measure or render a prefab. |
| Export or check a GIA from a `.request` or native components | [Offline GIA commands and compatibility](./scripts/offline_gia/使用说明.md) | Python and the supplied data. `--blend` also needs Blender and a compatible embedded scene snapshot. |
| Build a hero prop (单件道具), vehicle, sculpture, or furniture | [Prop construction and worked spacecraft](./references/hero-props.md). For furniture and structural joins, use the [measured assembly recipes](./references/prefab-assemblies.md). | Blender for the editable model. Use native display meshes to check unfamiliar prefab shapes. |
| Build a building, road, terrain, or gameplay space | [Minimal Blender build](./references/getting-started.md#build-a-small-scene), [scene craftsmanship](./references/scene-craftsmanship.md), and [geometry checks](./references/geometry-and-visual-qa.md). For outdoor circulation, use [roads and terrain](./references/roads-and-terrain.md). | Blender for the editable scene. Use the catalog and native display meshes for real prefab previews. |
| Build or refine scenery, an overlook, or a photo spot | [Scenic composition](./references/scenic-composition.md) and [native prefab recipes](./references/scenic-prefab-recipes.md). | Use the intended player or photo camera. Use Blender and native display meshes to verify the fitted scene. |
| Build or refine scenes and props from basic 3D shapes | [Primitive assemblies, variety, and dressing](./references/primitive-building-and-dressing.md). For a brief by scene type, use the [scene prompt library](./references/primitive-scene-prompts.md). | Check assembled silhouettes, detail placement, and the actual export count against the brief. |
| Build native pixel, geometric, or voxel art | [2D primitive art](./references/2d-primitive-art.md) or `scripts/voxel_art.py` | Use Blender for geometry previews and editable `.blend` output. A completed native component list can export to GIA with Python alone. |

Check the prerequisites for the selected route using [setup and Blender executable discovery](./references/getting-started.md). Run the matching smoke test when using a new backend or preparing a substantial build. Proceed with the work supported by available tools. Ask only when installation, an unavailable path, or a fallback materially changes the requested result. Identify any bounding-box proxies before relying on visual or placement checks.

Use the specified artifact types, limits, and export mode. For a one-line request for a finished Miliastra scene, default to a new working folder, an editable `.blend`, a locally verified `.gia` when supported, and an interactive WebGL preview (`preview.html`). Retain the companion `.request` for reproducible export. **Default to at least 500 placed objects for a complete new scene.** Scale up for larger maps and follow explicit scope, entity caps, and target limits. Use `unlimited` as the default add-on payload mode. Clarify before committing to a scope that would materially change the result. See [routes, backend choices, and budgets](./references/routes-and-capabilities.md#budget-and-export-mode). Keep original inputs read-only and revise a working copy.

## Build and refine

- **Default to 3D basic primitives for modern-city scenes.** Use native cuboids, cylinders, spheres, and prisms to build the architecture, street surfaces, and infrastructure. Follow explicit material choices and use suitable library assets for specific details when they improve the result. See the [modern-city archetype](./references/region-style-guides.md#7-universal-non-genshin-scene-archetypes).
- For primitive-built work, vary the whole building or prop assembly before dressing. Repeat compatible structural parts, cluster details by use, and spend the object allowance on details visible from the intended viewpoints. [Primitive assemblies and dressing](./references/primitive-building-and-dressing.md)
- **Use Miliastra asset-library models first for other styles.** Search the catalog with `scripts/search_prefabs.py` before choosing final geometry. Use basic primitives when explicitly requested or when available models fall short of the required shape, appearance, or fit. Keep suitable prefabs in a mixed build.
- **Include models from the editor's dynamic-unit categories** when selecting parts. For fixed geometry, place eligible prefabs directly as static instances by prefab ID using the [plugin-free workflow](./references/routes-and-capabilities.md#use-prefabs-from-dynamic-unit-categories).
- Measure unfamiliar assets and tight fits with `scripts/prefab_bounds.py`. Pass the [per-scene bounds file](./references/prefab-cheatsheet.md#measure-prefab-bounds-and-silhouettes) to `MiliastraSceneBuilder(bounds_path=...)` before placing prefabs. `b.fit(...)` uses those measurements for the Z anchor of upright or yaw-rotated prefabs. Inspect the actual transformed mesh for tight fits.
- For buildings, shortlist several archetypes before placement. Default to at most two uses of a building prefab ID, separated in the player's view; give each reuse a visibly different silhouette or facade. Use purposeful repetition for modular structures or functional groups such as terrace seating. Apply the [repetition budget and visual examples](./references/macro-worldbuilding-guide.md#reduce-asset-repetition-降低素材重复度) when reviewing `repeated_building_prefab` and `clone_army_grid`.
- Use blockout and fit for scenes with meaningful layout, connectivity, or clearance constraints. Read [macro worldbuilding](./references/macro-worldbuilding-guide.md) for multi-building layouts and [interiors and gameplay](./references/gameplay-and-interior-guide.md) for collision, traversal, cutaways, and assemblies.
- For a multi-zone gameplay map, finish one [representative route segment or room](./references/gameplay-and-interior-guide.md#finish-a-representative-section) before dressing the full map. Check how its structure, materials, and landmarks read from the player's camera.
- **Prioritize roads and their surroundings**, especially on gameplay maps. Block out the terrain and route network together. Use the [roads and terrain guide](./references/roads-and-terrain.md) to fit grades, bridgeheads, and junctions and review the route in travel order at blockout and before handoff. For an image match, compare road alignment, elevation changes, and roadside details from the matched camera. [Player-route review](./references/geometry-and-visual-qa.md#follow-the-players-route)
- For scenic maps, overlooks, and photo spots, plan the player views before selecting decoration. Apply [scenic composition and clutter review](./references/scenic-composition.md) to choose a focal subject, group compatible native assets, preserve open views, and compare the fitted and dressed scenes at the same camera.
- When seeking a construction precedent, choose the [worked case closest to the modeling decision](./references/modeling-cases.md). Reuse its method with dimensions and prefabs measured for the current design.
- Organize multi-zone build scripts into modular functions (`build_terrain()`, `build_plaza()`, `build_market_zone()`, etc.) and use consistent semantic name prefixes so iterative Visual QA only edits target zones and pairs cleanly with `Untouched-Entity Diff`.
- For original visual builds guided by a subject or style, search the web and inspect relevant images before blockout. Use the [regional style guides](./references/region-style-guides.md) for scenes inspired by a regional style.
- For transform or appearance issues, read [backend compatibility](./references/backend-compatibility.md). Respect handedness, rotation order, parent matrices, and shear limits. Keep prefab IDs and the supported fields `color_argb`, `color_rgb`, `opacity`, `blend_mode`, materials, collision, and climbing distinct. Use native geometry for critical fits. With proxies, state what the preview can show.

## Export and verify

- For new fixed scenery, default to the plugin-free independent-static backend. Use grouped export for compatible host and decoration hierarchies, or a matched-baseline update to preserve existing IDs, hierarchy, environment, and untouched unknown fields. Confirm supported fields before choosing a backend. The [offline GIA guide](./scripts/offline_gia/使用说明.md) covers rejected inputs, grouped options, snapshot limitations, and baseline files.
- Check the applicable verification stages. **T1** checks valid source data, **T2** confirms the expected `.gia` was written, and **T3** records binary readback and the geometry/visual checks applicable to the request. Report readback and preview coverage separately. A Blender preview or wire readback establishes local evidence. Report in-game verification separately if performed.
- For scene builds and edits, run the relevant [audit and render checks](./references/geometry-and-visual-qa.md) and thoroughly self-review multi-angle preview renders (overview, eye-level, rear/side, and detail views). Check terrain distribution, asset repetition, material and color richness, plus grounding, clipping, and coplanar findings. Use `--expected-float` only for documented intentional cases. Iterate and polish until the scene holds up from every angle and rerun the affected checks before handoff. For export-only requests, verify the file without rendering a scene.
- For dressed scenes, check the focal subject, activity groups, surface transitions, and clear space from the key player views. Apply the [scene dressing review](./references/decoration-review.md#review-each-key-view) before handoff.
- Deliver the requested files, the chosen mode, and any relevant limitations or unresolved diagnostics. For multi-building scenes, state the number of distinct building prefabs and variants used. Always export and deliver the interactive WebGL preview (`preview.html`, plus its sibling `.glb` if not embedded) on scene handoffs, along with QA renders and the audit report when helpful. Keep intermediate blockout artifacts in the working folder.

For maintenance, see the [regression tests](./tests/regression/README.md).
