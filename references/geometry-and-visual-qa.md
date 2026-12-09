# Geometry Diagnostics & Visual QA

Automated geometry probes and visual inspection are complementary **bug-discovery tools**. Passing a diagnostic probe never replaces visual inspection of multi-angle renders.

## 1. The Three Verification Tiers (`T1–T3`)

Report the evidence from the stages applicable to the task.

| Tier | Evidence |
|---|---|
| **T1 – Source** | Accepted input structure, identities, parent links and transform values |
| **T2 – Export** | The requested `.gia` artifact was written successfully |
| **T3 – Readback and local QA** | Compare the actual GIA against the source using the [offline GIA guide](../scripts/offline_gia/使用说明.md). For scene edits, also report the relevant geometry and visual checks. |

Record wire readback, live Blender state, and rendered observations separately. For example, a source request may match a saved snapshot while the Blender viewport has later material edits. For a binary-only task, report the wire evidence. Report game-client verification only when performed.

## 2. Understanding What `scripts/audit_scene.py` Checks (and Its Limits)

[Resolve the Blender executable](./getting-started.md#resolve-the-blender-executable), then select checks for the scene. This example runs all checks.

```powershell
& $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python scripts/audit_scene.py -- --blend path/to/scene.blend --request path/to/city.request --checks integrity,grounding,coplanar,clipping,composition --out path/to/audit_report.json
```

By default the audit runs integrity, grounding and coplanar checks. Set `--checks` to select the checks for the scene.

Pass `--allow-primitives` when auditing a primitive-built modern city or another style that intentionally uses primitives. This suppresses the high primitive share warning and still reports the share. Check silhouette, facade depth, street-level variation, and all applicable geometry findings.

1. **`integrity`**:
   - Reports unpacked image textures (`target: 0`), `unique_prefab_count`, `primitive_ratio`, and `budget_utilization` (when `--budget` is supplied).
   - Emits structured `warnings`: `excessive_primitives` when `primitive_ratio > 0.60` on `>= 30`-entity scenes without `--allow-primitives`, `budget_exceeded` when the total exceeds the supplied cap, `negative_scale` when any non-primitive official prefab has a negative scale axis, `extreme_nonuniform_scale` when a non-primitive official prefab has `max(|s|)/min(|s|) > 2.5` (prevents UV stretching and hitbox drift), and `opacity_preview_caveat` (informational) when entities use `opacity < 100` (reminding that Yuanxing static-decoration preview treats `color_argb`'s 4th byte as color-blend strength, not alpha transparency). On `--scene-scale gameplay`, also flags `walkable_collision_disabled` if road/stair/bridge/floor entities have `collision=False`. Low utilization remains available as a measurement.
   - When `--request` is supplied, validates file existence (fails explicitly if missing), reports item counts per top-level array (`entities`, `environments`, `lights`, `terrains`), compares against `--budget` if given, and—when `miliastra_ugc` is loadable—runs `build_gia_export_payload` round-trip verification (IDs, environments, max position error, exact payload equality).
   - In plugin-free mode the report checks current Blender entity IDs, prefab/name metadata, parent links, and local transforms against the request. Untracked scene geometry makes the live comparison fail. For Blender-only reference geometry, pass the same repeated `--ignore-object NAME` options to the audit and export. `snapshot_equal` compares the saved documents, while `max_matrix_err` and `changed_entity_count` reflect live scene differences. Appearance and environment fields are compared between saved documents.
   - **Automatic export-mode alignment**: Priority is `--export-mode` > the request's own `export_mode` field > `scene.miliastra_ugc.export_mode` > probing `unlimited` then `classic`. The report records `export_mode`, `export_mode_source`, and `modes_tried`, preventing false `exact_equal=false` alarms when auditing a `classic` request.
2. **`grounding` (True Bottom-Vertex BVH Candidate Probe)**:
   - Evaluates visible instances into world-space triangles via Blender's `depsgraph`. **Only upward-facing triangles (`normal.z > 0.1`) enter the support BVH**, preventing an entity's own bottom face or overhead undersides from creating coplanar ray-hit ties on objects resting flush on a floor slab.
   - Clusters each object's **true lowest mesh vertices** (`v.z <= z_min + 0.05 m`) on a `0.2 m` XY grid (up to 9 real foot/bottom sample points—avoiding blind AABB corner probes on L-shaped or multi-leg meshes).
   - Starts downward rays at `sample_z + 0.05 m` (**strictly below overhead bridge girders/arches**, skipping self), classifying support hits into `solid`, `water`, or `none`.
   - Separates **`full_float_candidates`** (`min_gap > threshold`) from **`partial_overhang_candidates`** (`max_gap > threshold` while some points are supported), reports `skipped_macro_entities` (`> 80 m` sea/sky/terrain volumes), and counts unsupported entities whose bottom sits at/below `--ground-z` (default `0.0`; disable with `--no-world-ground`) in `world_ground_entities`.
   - **Designed floating/hanging annotations, clustering & abuse guard**: Declare only genuinely hanging/mounted/floating-by-design parts with `float_ok=True` in `scene_builder` (auto-loaded via `<request>.expected_float.json`) or `--expected-float "island_,id:20001172,@expected.json"`. Each candidate records `expected` and `rule`; `full_float_clusters` / `partial_overhang_clusters` aggregate **all** candidates by name stem + count + bottom Z range; candidate lists put unexpected entries first. Totals include every candidate; `--max-findings` caps the displayed list. `audit_scene.py` tracks `expected_float_ratio` and emits `excessive_expected_float` (at least five exemptions and `> 15%` for `prop`/`cottage`/`gameplay`, or `> 35%` for `town`/`interior` with the same minimum) and `structural_expected_float` (`>= 3` grounded structural/terrain entities such as piers, roads, rocks, trees, roofs exempted) so bulk auto-tagging cannot silently whitewash floating props or unverified supports. Treat `expected_float` as an unverified author declaration—never as a substitute for visual inspection. Pass `--fail-on-unexpected` to exit `3` when `unexpected_full_float_count > 0`.
   - **Limits**: Discrete vertex sampling can still miss narrow mid-span gaps. Default `--gap-threshold` is auto-selected (`0.02 m` when `--scene-scale prop` or inferred `prop`, `0.25 m` otherwise); pass `--gap-threshold` explicitly to override.
3. **`coplanar` (Horizontal-Slab Candidate Pre-Filter)**:
   - Identifies nearly flat upward-facing surfaces (`normal.z > 0.85`, upward-vertex vertical span `<= 0.15 m`) whose top planes lie within `0.012 m` and whose horizontal XY bounding boxes overlap by `>= 0.5 m²`, then casts an eye-height (`+1.55 m`) downward visibility ray at the overlap centroid to filter buried pairs. Emits a `severe_coplanar_zfight` warning when `dz <= 0.005 m` and `aabb_overlap_xy_m2 >= 1.0 m²`.
   - **Explicit Limits**: This fast pre-filter uses horizontal AABB overlap of upward-facing vertices—**not** exact 2D polygon triangle clipping. It may produce false positives on concave/L-shaped meshes and will miss steeply tilted coplanar ramps (`span > 0.15 m`). Treat its output strictly as a shortlist for visual inspection or targeted triangle-pair intersection checks.
4. **`clipping` (Semantic BVH Mesh-Overlap Detector)**:
   - Classifies entities using official prefab catalog metadata (when available) plus entity name prefixes into semantic groups (`railing`, `lantern`, `rock`, `foliage`, `furniture`, `window_door`, `sign_awning`, `roof`, `wall`, `road_stair`, `pier`, `building`) and reports `unclassified_ratio` so unnamed entities cannot silently bypass checks. Tests forbidden cross-pairs (`prop_or_rock_into_railing`, `lantern_into_prop_or_sign`, `sign_awning_or_foliage_blocking_opening`, `foliage_into_roof`, `wall_protruding_through_roof`, `rock_or_foliage_blocking_path`, `pier_into_wall_or_building`) with evaluated BVH triangle overlap (`overlap >= 0.015 m³`, `tri_hits >= 2`). For `wall_protruding_through_roof`, only upper-roof intersections (`> roof_z0 + 0.15 m`) are tested, and side-wing/waist eaves embedded into taller main walls (`wall_z1 > roof_z1 + 0.35 m`) are downgraded to `roof_embedded_in_wall` (`severity=info`, counted separately in `info_candidate_count`).
5. **`composition` (Macro Spatial & Anti-Slop Heuristics)**:
   - Evaluates scene scale (`--scene-scale auto|prop|cottage|town|interior|gameplay`; `auto` infers `prop` `< 12 m`, `cottage` `< 28 m`, `town` `>= 28 m`) across measurable macro defects: `clone_army_grid` (`>= 4` identical volumetric building masses aligned orthogonally; excludes water/waterfalls/cascades and linear civil infrastructure such as piers, bridges, aqueducts, and seawalls), `repeated_building_prefab` (one non-primitive building prefab ID placed `>= 3` times on `cottage`/`town` builds regardless of yaw, spacing or scale; modular parts named wall/roof/eave/墙/屋顶/檐 are excluded; see the [repetition budget](./macro-worldbuilding-guide.md#reduce-asset-repetition-降低素材重复度)), `adjacent_duplicate_building` (two instances of the same non-primitive building prefab placed as direct neighbors within edge gap `< 6 m` or center distance `< 1.5×` footprint span), `flat_skyline` (`skyline_ratio < 1.8` between hero roofline and median roof), `single_flat_tier` (`terrace_tiers < 2` separated by `>= 1.5 m`), `sparse_living_detail` (`living_detail_ratio < 0.15` for props/foliage on `cottage`/`town` builds), `disjointed_backdrop` (isolated backdrop cliffs/mountains with gaps `> 5 m`, reporting `backdrop_worst_pairs` for exact gap localization; use `--backdrop-prefix` to override default mountain/cliff matching and avoid courtyard rocks), and `excessive_primitives` (`primitive_ratio > 0.60` on `>= 30`-entity `cottage`/`town` builds unless `--allow-primitives` is set). Skyline, terrace and ridge metrics are reported for context. Enable their warnings only for features in the brief with repeatable `--composition-goal landmark|terraces|ridge`. Interpret the other indicators against the intended use and reference.

## 3. Visual Verification Protocol

Render and inspect the views relevant to the changed geometry or requested comparison.

```powershell
& $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python scripts/render_preview.py -- --blend path/to/scene.blend --request path/to/city.request --out-dir path/to/renders
```

1. **Overview & Top-Down Views**: Catch terrain/water holes, stray boundary slabs, and macro layout issues.
2. **Grounded Eye-Level Views** (configurable reference `~1.55 m` above surface, `~45° FOV`): Catch blocked doors/windows, pier encroachment, floating prop feet, dark curb seams, and color mismatches.
   - **Robust Framing (`--focus auto`)**: `render_preview.py` defaults to `--focus auto`, anchoring `ground_z = max(0, lo.z)` and computing `core_h` from the 95th percentile of instance tops above `ground_z` instead of full bbox height—so deep shafts (e.g. `-30 m` wells) or lone spires do not collapse overview framing. It also adapts pullback distance to 3D height (`v_span`), probes elevated front decks (e.g., boardwalks over water) when placing `02_front_eye_level.png`, and automatically nudges cameras past foreground occluders (`sightline_adjustments`; disable via `--no-sightline-adjust`). **Treat any `sightline_adjustments` on eye-level or entry views as a reverse warning signal**: inspect whether a boulder, lamp post, or wall is actually blocking the player entrance before accepting the layout. Override with `--ground-z` / `--focus-z`, or pass `--focus bbox` for legacy behavior.
   - **QA Diagnostic Modes**:
     - `--qa-overlay path/to/audit_report.json`: renders desaturated grey diagnostic views (`qa_overlay_overview.png`, `qa_overlay_top.png`) highlighting defects by color—**red** (`unexpected_full_float`), **magenta** (`clipping`), **cyan** (`coplanar`), **yellow** (`bbox_proxy`).
     - `--scale-mannequin`: temporarily places a non-exported translucent `1.65 m` human-scale silhouette in eye-level renders to verify doorway, stall, and prop proportions.
     - `--preset prop`: switches to a single-prop camera set (front, side, back, 3/4 hero, bottom) and reports origin/pivot grounding & XY centering in `RENDER_PREVIEW_SUMMARY`.
     - `--hide-backdrop` & `--engine eevee|cycles --device gpu|cpu`: standard camera framing automatically excludes outer backdrop mountains from core bbox calculation (pass `--hide-backdrop` to hide them in standard views while keeping them in custom `vista_*.png`). Pass `--engine cycles --device cpu` on GPUs prone to TDR resets. `RENDER_PREVIEW_SUMMARY` reports `colored_applied` (primitives/proxies) and `native_color_applied` separately.
   - **Lighting Presets (`--lighting day|dusk|night|overcast`)**: Defaults to `day`; use `night` or `dusk` for night-market/lantern scenes (auto-spawns warm point lights near lantern entities) and `overcast` for small-voxel pixel-art builds.
   - **Signature Vistas (`add_vista` / `--cameras`)**: Authors can register exact hero sightline cameras via `b.add_vista(name, location, target, lens=35.0)` in `scene_builder.py`, emitting `<request>.vistas.json` (auto-loaded by `render_preview.py`, or specify explicitly with `--cameras`). Vistas render without automatic sightline nudging to `vista_<name>.png`. Names that map to the same filename receive numeric suffixes.
   - **Alpha-aware QA rendering.** The Blender preview approximates `appearance.opacity` (for example, `opacity=60.0` in `add_entity`) on supported display materials by multiplying the shader's existing alpha, including supported native meshes and 6710/6711 fills. `--no-alpha` suppresses the request opacity for a comparison while retaining the source material's alpha. Unsupported native materials are reported. In Yuanxing static-decoration previews, the fourth byte of `color_argb` controls blend strength.
   - **Native Preview Boundary (`use_plugin=False`)**: Available installed native preview meshes are loaded without an add-on; unavailable IDs use bounding-box proxies (`bbox_proxy_entities`). Blender previews approximate 6700/6701 color blending and 6710/6711 fill materials. Preview mesh precision and game appearance/collision may differ.
3. **Before/After Close-Ups**: Re-render every modified spot after fixing to verify zero regressions.
4. **Untouched-Entity Diff**: On refinement tasks, verify unmodified entities kept their original transforms and properties.
5. **Six-Point Visual QA Checklist.** At blockout and handoff, inspect the views that show the intended experience. Use overview, eye-level, rear/side, detail and matched reference views where applicable. Re-render the affected view after each fix.
   - **Framing.** Check whether foreground props block the subject. For a playable approach, compare [consecutive player views](#follow-the-players-route).
   - **Shape.** For terrain, inspect distribution, changes of elevation, edges and undersides. For a hero prop, inspect [the key openings and side profile](./hero-props.md).
   - **Repetition.** Look for conspicuous copies in the same view. Preserve intentional rhythm in structural components and functional groups.
   - **Appearance.** Check whether the subject reads against its surroundings and the palette matches the brief. Inspect important material boundaries from the intended viewing distance.
   - **Fit.** Inspect entrances, paths and attachments on their actual target surfaces. Review each intentional floating or mounted exception in context.
   - **Evidence.** Take entity counts, ratios and opacities from the audit or build summary. Report named warnings and unresolved geometry candidates separately. Inspect suspected side-mounted or embedded supports from a side view or cutaway before classifying them. For a reference match, verify that `work/reference_checklist.md` records the actually viewed sources and the required side-by-side comparisons at blockout or pre-edit baseline and final handoff. In 3D, use the matched `vista_ref_match.png` in each pass. Check the corrections against the target and report remaining differences. [Reference match workflow](./scene-craftsmanship.md#reference-driven-layouts)

   | Camera View | Pass/Fail Checklist |
   |---|---|
   | `Overview / Top` | No terrain/water holes or exposed square pool corners; varied skyline & terrain distribution; clear micro-scene clustering with 30–40% breathing room; low building repetition (no clone grids or adjacent duplicates). |
   | `Spawn / Eye-Level` | `1.65 m` scale proportions read naturally (doors, stalls, stairs); no blocked entrances or unexplained `sightline_adjustments`; wall/cliff seam dressing on `≥ 60%` of visible junctions; clear wayfinding & 3-layer depth (`vista_spawn` / `vista_ref_match`). |
   | `Rear / Side` | No hollow "cardboard" building backs, bare rectangular cake-cut cliffs, wedding-cake towers, or floating water sheets with open air underneath. |
   | `Close-up / QA Overlay` | Zero coplanar flicker, two-point anchorage on beams/rails/signs, no stretched UV/non-uniform scale distortion, and all red/magenta/cyan overlay alerts resolved. |
6. **Interactive WebGL preview (Required on Scene Handoff)**. Always export and deliver `preview.html` when handing off a built or revised 3D scene (only skip for pure binary/export-only requests without a scene).
   ```powershell
   & $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python scripts/export_webgl_preview.py -- --blend path/to/scene.blend --request path/to/city.request --out path/to/deliverables/preview.html
   ```
   - Colored primitives and bounding-box proxies use `.request` RGB and opacity in the exported glTF material. Native tint nodes and procedural fills can differ from Blender renders.
   - Geometry hidden from rendering or the viewport is excluded. The HTML includes Three.js, OrbitControls, GLTFLoader and their license. With a GLB up to 25 MiB it also embeds the model, so double-clicking the HTML opens the preview offline in a WebGL 2 browser.
   - Larger models and `--no-embed` produce a sibling `.glb`. Keep both files together and serve that directory locally with `python -m http.server --bind 127.0.0.1`, or raise `--embed-limit-mb` to deliver a single file.

   - Overview, Eye-Level, Rear and Top presets use the model's bounds in world space. The viewer also offers lighting presets, a ground grid and auto-rotation. Meshes include any bounding-box proxies present in the `.blend`.

### Follow the player's route

For a route-based scene, review the path in travel order at blockout and after dressing. Start at the actual spawn facing the initial direction. Stop before each consequential turn, at thresholds and level changes, and at the destination. Include the return direction where backtracking is part of play.

For gameplay roads, measure the clear width perpendicular to the direction of travel at turns, ramps, bridges, and entrances. Use the closest inside faces of the final rails, pillars, or other obstacles. Record the narrowest sampled location. At a seam or ramp, compare the actual road tops with their intended elevations. After dressing, check for plants, posts, or rock edges that encroach on the road or hide the next route cue. When the game client is available, traverse the critical route with the intended player or vehicle and verify collision at the joins.

Register these positions with the existing `b.add_vista(name, location, target, lens=35.0)` call. Use ordered names such as `route_01_spawn`, `route_02_junction` and `route_03_threshold`. Set camera Z relative to the walking surface at each stop (about 1.55 m above it for a human eye). Aim in the arriving player's travel direction. Keep each location, target, lens and lighting fixed for the before/after pair. Render with the command above and inspect the resulting `vista_route_*.png` in order.

At each decision, identify the next walkable opening **before** taking the turn. If a bend hides the destination, look for a nearer cue such as an opening in a fence or a visible stair landing. Move continuously between the saved views in the 3D preview to catch posts crossing the sightline, treads disappearing behind a lip, or a newly revealed unfinished wall. When the cue disappears, note the last clear position and first obscured position, adjust the offending geometry, and replay that segment. Record the station, observation and outcome (e.g. “junction → porch: moved planter behind post; door and landing visible on approach”). For an in-game traversal claim, also walk the segment with the game camera and player collision.

Two practice routes for Miliastra builds:

- **Shrine approach.** From the approach, use the gate to identify the threshold. From the last gate, check whether a player can pick the onward path while still moving. In a puzzle, preserve the intended concealment of the solution while keeping the playable space legible. [Miliastra escape-stage walkthrough, 4:34](https://www.youtube.com/watch?v=Hr-X_8fK6ms&t=274s)
- **Guesthouse arrival.** Check the sequence from the yard to the porch, then from the doorway into the common room. At a branch, test whether the entrance remains distinguishable from adjacent window bays. The creator describes a sightseeing build with switchable time of day; for a build with that feature, repeat the doorway view under both lighting conditions. [我在千星奇域做了一个民宿建筑](https://www.miyoushe.com/ys/article/73408926)

These routes are design exercises inspired by the linked works. For a same-camera comparison, see [repetition at a route decision](./macro-worldbuilding-guide.md#repetition-at-a-route-decision).
