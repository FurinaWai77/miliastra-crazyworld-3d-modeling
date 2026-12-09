# 3D Scene Craftsmanship & Structural Standards

Apply these engineering and visual principles when constructing or refining 3D worlds, cities, interiors, or hero props for Miliastra Wonderland (`千星奇域`).

## 1. Human-Scale Reference Benchmarks

Use configurable player-scale checks early so alleys, steps, doors, and plazas feel right on foot (not only from high aerial cameras):

- **Reference eye height**: `~1.55 m` above walkable surface (adjust if the project uses a taller/shorter character rig).
- **Reference camera FOV**: `~45°` for grounded street inspection (pair with wider overviews for layout checks).
- **Walkable step riser**: target `≤ 0.25–0.30 m` per step (flag abrupt vertical lips `> 0.35 m` along walking corridors).
- **Walkable slope**: target `≤ 35°–42°` for smooth ramps; switch to stepped stairs for steeper ascents.
- **Corridor clearance**: keep at least `1.8 m` vertical headroom and `1.5–2.0 m` unobstructed width along main paths.

> Treat these numbers as configurable design and inspection baselines; adjust them to match the target project's character rig and traversal settings.

## 2. Blockout → Fit → Verify & Macro → Meso → Micro Build Order

Use **Blockout → Fit → Verify** for spaces whose layout, connections or clearances need checking before detail work.

1. **Blockout**. Use `b.mass(...)` and `build_and_save(..., allow_blockout=True)`. Check silhouette, routes, elevation changes, and sightlines from useful angles. A `640×400` render is usually enough for this pass.
2. **Fit**. Replace the blockout masses with final primitives or fitted prefabs according to the scene style. For prefabs, measure unfamiliar or tight fits with `scripts/prefab_bounds.py` and place them with `b.fit(...)`, `b.arc_line(...)`, or `b.run_line(...)`. For example, use `anchor="top"` and `float_ok=True` for a lantern hanging from a beam. `build_and_save` rejects blockout entities in a final build.
3. **Verify**. Select audit checks and views from the [geometry and visual QA guide](./geometry-and-visual-qa.md). Keep intermediate renders in the working folder.

Within the layout itself, build **Macro → Meso → Micro**:

1. **Macro (Terrain, Water & Horizon Shell)**:
   - Seal all terrain foundations underneath walkable areas so overhead and street views never expose sky or water holes through ground seams.
   - Extend island/cliff skirts cleanly below the waterline or cliff floor so camera angles near water never reveal hollow undersides.
   - Keep boundary/foundation fill blocks tucked inside perimeter walls and cliffs so flat geometric edges do not poke out into open water or valleys.
2. **Meso (Road Network, Ramps, Stairs & Structural Supports)**:
   - **Route layout**. Connect spawn or arrival points, junctions, entrances, and destinations with a continuous road surface and coherent elevations. Set widths, turning space, and changes of level for the intended player, vehicle, or traffic. Use openings and recognizable landmarks to clarify the way at important turns.
   - **Gentle elevation changes**: use smooth pitched road slabs aligned continuously along the climb direction, avoiding staircase-like jagged steps on mild hills.
   - **Steep elevation changes**: fit verified stepped prefabs or build stepped assemblies from primitives according to the scene style. Inspect the actual walking profile of the finished steps.
   - **Bends & corners**: tuck corner transitions into adjacent road edges and match their material and color. Check for protruding corners, unsupported edges, and obvious patches.
   - **Roadside finish**. Spend detail on shoulders, verges, curbs, and the points where paths meet stairs, buildings, cliffs, or water. Use fitted retaining walls, plants, or props where they belong. Keep the usable road width and the view into each junction clear.
   - **Bridges, viaducts & piers**:
     - Merge shared joints between consecutive arches into a single centered pier (avoid placing duplicate overlapping piers at arch junctions).
     - Never leave flat-bottomed truncated arches hovering above streets or roofs.
     - Extend ground/rock piers at least `0.5 m` into solid terrain; extend water piers solidly below the water surface into the lakebed/foundation.
     - When an elevated span crosses a building or narrow street, either offset slender piers cleanly to sidewalk/alley clearances or seat structural supports cleanly onto a roof/terrace surface without slicing through building interiors or windows.
3. **Micro (Architecture Details, Roofs, Stalls, Foliage & Props)**:
   - **Layered roof overlays**: when layering decorative roof shells onto base building prefabs, seat eaves cleanly onto the base structure with zero midair gap, while checking that dormer windows, doors, and balconies remain unobstructed.
   - **Street props & stalls**: seat all legs/bases (tables, racks, crates, baskets, signs, lamp posts) firmly on the local floor surface (`gap ≤ 0.02 m`) with clean horizontal spacing between neighboring props and retaining walls.
   - **Foliage & rocks**: keep rock outcrops, tree trunks, bushes, and cliff layers clear of walkable stair treads, road centers, railways, and shop awnings.

### Reference-driven layouts

For scenery or a photo spot, compare references that show the planned view, how the player reaches it, and how the foreground meets the ground. Use the [scenic composition guide](./scenic-composition.md) for choosing asset families and reviewing clutter after dressing.

**Search the web before blockout.** For a visual build guided by a subject, style, or image, inspect about 8–12 useful images from several sources. Search for distinct views or details, such as a street-level entrance, roof profile, rear elevation, material close-up, or a known human-scale element. Keep images that answer a modeling question. For an original scene inspired by an existing game, study palette, materials, or architectural motifs and design an original layout and assets.

**For a faithful match to a specific image, broaden the search and compare in detail.** This applies to a user-authored design or real-world subject. Treat the target image as the primary reference for its framing and visible features. Search for about 15–25 distinct reference images, starting with other views of the same subject and version, then looking for close-ups and scale references. Record what each view supports in `work/reference_checklist.md`, along with source links, approximate dimensions, and features still unconfirmed. Count duplicate crops and reposts as one view. If few images exist, record the searches and gaps. Use related examples to inform plausible design choices for unseen areas and label them as inferred.

Compare the target and the build side by side at blockout and again before handoff. For 3D work, use `b.add_vista("ref_match", ...)` to match the reference camera and render `vista_ref_match.png`. For 2D work, compare both images at the same crop and scale. Check silhouette, landmarks and their relative sizes and spacing, negative space, perspective, color and material, plus recognizable details. Compare measurable proportions using the full width, height, or another shared anchor. Record discrepancies, make the corrections supported by the references, and rerender the affected views. Report consequential differences that remain because the reference coverage or native pieces are limited.

When the target image shows a road, give it a dedicated comparison in both passes. Trace its visible centerline, bends, junctions, and endpoints. Compare width against nearby doors or buildings, and use supporting views to check slopes and level changes. Then match visible paving, curbs, walls, and planting along the route. Mark parts beyond the visible route as inferred where supporting views are unavailable.

## 3. Preventing Visual Artifacts

- **Z-Fighting / Coplanar Flicker**: When two upward-facing slabs overlap horizontally by more than a small seam, either trim the overlap edge cleanly or separate their top surfaces by `~10 mm` (`0.01 m`) so depth-buffer fighting cannot occur.
- **Material & Color Richness**: Build deliberate material and color variety across stone, wood, roof tiles, foliage, cloth, and warm lighting accents—avoid flat monochrome spans. When cloning slabs or rocks to patch gaps or build transition wedges, clone from an adjacent visible asset with matching material and color tint—never patch dark stone roads with raw bright white blocks, or warm sandstone cliffs with flat cool-grey boxes.
- **Terrain Distribution & Low Asset Repetition**: Distribute landforms, rock clusters, vegetation, and architectural dressing organically across varied elevations and sightlines rather than flat uniform grids. Break up repetition by combining multiple official prefab families, varying yaw/pitch/scale where physically natural, and pairing hero focal pieces with secondary and micro dressing.
- **Wall & Cliff Seam Dressing (Skirt Transitions)**: Because Miliastra lacks terrain vertex-blend decals, break up at least **60%** of eye-level junctions where building walls or cliff bases meet roads/ground using stepped plinths, low planters, shrubs, rocks, or leaned props so structures never read as pasted stickers.
- **Intentional Art Direction**: Preserve deliberate stylized elements (such as floating mystical rock strata or multi-tier eaves) when they belong to the design intent; distinguish structural bugs from intentional fantasy geometry before editing.

### Standard Naming Prefixes (For Reliable Automated Audits)

`audit_scene.py` classifies entities using prefab catalog metadata first and entity names as fallback. Use clear semantic prefixes so `clipping`, `composition`, and `cutaway` checks never silently skip unnamed props (`prop_01`, `obj_a`):

| Role | Recommended Prefix | Role | Recommended Prefix |
|---|---|---|---|
| Terrain / ground / road | `ground_`, `road_`, `stair_` | Building / wall / roof | `house_`, `wall_`, `roof_`, `ceiling_` |
| Bridges & piers | `bridge_`, `pier_` | Openings | `door_`, `window_` |
| Railings & fences | `rail_`, `fence_` | Lighting | `lantern_`, `lamp_` |
| Foliage & rocks | `tree_`, `bush_`, `rock_`, `cliff_` | Street props & signs | `stall_`, `table_`, `crate_`, `sign_`, `awning_` |

## 4. Common Modeling Anti-Patterns & Composition Guardrails

Avoid the recurring failure modes observed in automated multi-scene builds:

- **No bare rectangular "cake-cut" bases or water tanks**: Never leave a single large box exposed as natural terrain, cliff plinth, or water body—break straight silhouettes with overlapping offset discs, stepped rock skirts, or perimeter reefs.
- **No "wedding-cake" stacked towers or thick-block walls**: Avoid uniform outward-flaring ledges on every tier of a tower/cylinder; express structure through taper, vertical seams, or slender spaced rings.
- **Seal underground shafts & cliffs with a solid outer shell**: Wrap deep pits or vertical cliff faces with an exterior fill volume so orbiting never reveals a hollow thin cylinder.
- **Enforce 3-tier scale & value hierarchy in blockout**: Separate Hero / Secondary / Filler masses (hero landmark `≥ 1.4×` secondary), establish a clear lightness ladder (`≥ 0.30` sRGB spread from hero stone to base rock/shadow), and limit high-saturation focal accents to 1–2 colors.
- **Review heavy use of basic primitives against the intended style.** Modern-city scenes default to 3D basic primitives. Inspect their facade depth, skyline variation, and street-level details. For other architectural or landscape scenes where primitives are incidental and `primitive_ratio` exceeds `60%`, check whether catalog assets improve the intended appearance or fit.
- **No stepped-cube gables, mansards, or arches**: Clip gable/side walls strictly below the exact roof slope plane (`z <= roof_z(y) - margin`), and keep bridge stair treads strictly above the arch intrados.
- **Region-authentic roof curvature & under-eave envelope**: Never approximate Chinese roofs with convex helmet/loaf domes—use verified curved tile prefabs (`20002144` + `20002143`). Note that `20002144`'s main stepped tile slope bows **above** the straight ridge-to-eave chord by `~0.12–0.25` rise while only the final ~10% eave tip curves upward (`飞檐翘角`). Measure curved roofs and gables with `scripts/prefab_shape.py` and keep under-eave gables/bargeboards strictly below `roof_envelope` `h_low(t)`.
- **Two-point anchorage on every beam, lintel, brace, and rail**: Never leave horizontal rails, lintels, or underside struts terminating in mid-air; snap both endpoints inside supporting posts/walls.
- **No disc-pasted water, bare-stone planting, or placeholder bar "calligraphy"**: Never stack flat cyan discs on grass for streams/ponds, never plant bamboo/trees on bare stone slabs without planters, never simulate signboard calligraphy with blank yellow rectangles, and always seat standalone statues/Paifang on a dressed plaza/courtyard base.
- **Lighting & voxel QA hygiene**: Use `render_preview.py --lighting night|dusk` for night-market/lantern scenes and `--lighting overcast` for small-voxel pixel-art builds (prevents harsh 45° diagonal shadows from mimicking triangulated creases).
