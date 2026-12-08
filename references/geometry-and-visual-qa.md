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

Each `--checks` module is independent and opt-in:

1. **`integrity`**:
   - Reports unpacked image textures (`target: 0`), `unique_prefab_count`, `primitive_ratio`, and `budget_utilization` (when `--budget` is supplied).
   - Emits structured `warnings`: `excessive_primitives` when `primitive_ratio > 0.60` on `>= 30`-entity scenes (pass `--allow-primitives` for intentional 2D pixel art or primitive props), and `budget_exceeded` when the total exceeds the supplied cap. Low utilization remains available as a measurement.
   - When `--request` is supplied, validates file existence (fails explicitly if missing), reports item counts per top-level array (`entities`, `environments`, `lights`, `terrains`), compares against `--budget` if given, and—when `miliastra_ugc` is loadable—runs `build_gia_export_payload` round-trip verification (IDs, environments, max position error, exact payload equality).
   - In plugin-free mode the report checks current Blender entity IDs, prefab/name metadata, parent links, and local transforms against the request. `snapshot_equal` compares the saved documents, while `max_matrix_err` and `changed_entity_count` reflect live scene differences. Appearance and environment fields are compared between saved documents.
   - **Automatic export-mode alignment**: Priority is `--export-mode` > the request's own `export_mode` field > `scene.miliastra_ugc.export_mode` > probing `unlimited` then `classic`. The report records `export_mode`, `export_mode_source`, and `modes_tried`, preventing false `exact_equal=false` alarms when auditing a `classic` request.
2. **`grounding` (True Bottom-Vertex BVH Candidate Probe)**:
   - Evaluates visible instances into world-space triangles via Blender's `depsgraph`. **Only upward-facing triangles (`normal.z > 0.1`) enter the support BVH**, preventing an entity's own bottom face or overhead undersides from creating coplanar ray-hit ties on objects resting flush on a floor slab.
   - Clusters each object's **true lowest mesh vertices** (`v.z <= z_min + 0.05 m`) on a `0.2 m` XY grid (up to 9 real foot/bottom sample points—avoiding blind AABB corner probes on L-shaped or multi-leg meshes).
   - Starts downward rays at `sample_z + 0.05 m` (**strictly below overhead bridge girders/arches**, skipping self), classifying support hits into `solid`, `water`, or `none`.
   - Separates **`full_float_candidates`** (`min_gap > threshold`) from **`partial_overhang_candidates`** (`max_gap > threshold` while some points are supported), reports `skipped_macro_entities` (`> 80 m` sea/sky/terrain volumes), and counts unsupported entities whose bottom sits at/below `--ground-z` (default `0.0`; disable with `--no-world-ground`) in `world_ground_entities`.
   - **Designed floating/hanging annotations, clustering & abuse guard**: Declare only genuinely hanging/mounted/floating-by-design parts with `float_ok=True` in `scene_builder` (auto-loaded via `<request>.expected_float.json`) or `--expected-float "island_,id:20001172,@expected.json"`. Each candidate records `expected` and `rule`; `full_float_clusters` / `partial_overhang_clusters` aggregate **all** candidates by name stem + count + bottom Z range; candidate lists sort unexpected entries first so `--max-findings` never hides real defects. `audit_scene.py` tracks `expected_float_ratio` and emits `excessive_expected_float` (`> 15%` exempted) and `structural_expected_float` (`>= 3` grounded structural/terrain entities such as piers, roads, rocks, trees, roofs exempted) so bulk auto-tagging cannot silently whitewash floating props or unverified supports. Treat `expected_float` as an unverified author declaration—never as a substitute for visual inspection. Pass `--fail-on-unexpected` to exit `3` when `unexpected_full_float_count > 0`.
   - **Limits**: Discrete vertex sampling can still miss narrow mid-span gaps, and default `--gap-threshold 0.25` is intended for structural floats (pass `--gap-threshold 0.02` when auditing tabletop props or furniture feet).
3. **`coplanar` (Horizontal-Slab Candidate Pre-Filter)**:
   - Identifies nearly flat upward-facing surfaces (`normal.z > 0.85`, upward-vertex vertical span `<= 0.15 m`) whose top planes lie within `0.012 m` and whose horizontal XY bounding boxes overlap by `>= 0.5 m²`, then casts an eye-height (`+1.55 m`) downward visibility ray at the overlap centroid to filter buried pairs.
   - **Explicit Limits**: This fast pre-filter uses horizontal AABB overlap of upward-facing vertices—**not** exact 2D polygon triangle clipping. It may produce false positives on concave/L-shaped meshes and will miss steeply tilted coplanar ramps (`span > 0.15 m`). Treat its output strictly as a shortlist for visual inspection or targeted triangle-pair intersection checks.
4. **`clipping` (Semantic BVH Mesh-Overlap Detector)**:
   - Classifies entities by name into semantic groups (`railing`, `lantern`, `rock`, `foliage`, `furniture`, `window_door`, `sign_awning`, `roof`, `wall`) and tests forbidden cross-pairs (`prop_or_rock_into_railing`, `lantern_into_prop_or_sign`, `sign_awning_or_foliage_blocking_opening`, `foliage_into_roof`, `wall_protruding_through_roof`) with evaluated BVH triangle overlap (`overlap >= 0.015 m³`, `tri_hits >= 2`). For `wall_protruding_through_roof`, only upper-roof intersections (`> roof_z0 + 0.15 m`) are flagged so normal eave seating is ignored.
5. **`composition` (Macro Spatial & Anti-Slop Heuristics)**:
   - Evaluates scene scale (`--scene-scale auto|prop|cottage|town|interior|gameplay`; `auto` infers `prop` `< 12 m`, `cottage` `< 28 m`, `town` `>= 28 m`) across seven measurable macro defects: `clone_army_grid` (`>= 4` identical volumetric building masses aligned orthogonally; excludes water/waterfalls/cascades and linear civil infrastructure such as piers, bridges, aqueducts, and seawalls), `repeated_building_prefab` (one non-primitive building prefab ID placed `>= 3` times on `cottage`/`town` builds regardless of yaw, spacing or scale; modular parts named wall/roof/eave/墙/屋顶/檐 are excluded; see the [repetition budget](./macro-worldbuilding-guide.md#reduce-asset-repetition-降低素材重复度)), `flat_skyline` (`skyline_ratio < 1.8` between hero roofline and median roof), `single_flat_tier` (`terrace_tiers < 2` separated by `>= 1.5 m`), `sparse_living_detail` (`living_detail_ratio < 0.15` for props/foliage on `cottage`/`town` builds), `disjointed_backdrop` (isolated backdrop cliffs with gaps `> 5 m`), and `excessive_primitives` (`primitive_ratio > 0.60` on `>= 30`-entity `cottage`/`town` builds unless `--allow-primitives` is set). Skyline, terrace and ridge metrics are reported for context. Enable their warnings only for features in the brief with repeatable `--composition-goal landmark|terraces|ridge`. Interpret the other indicators against the intended use and reference.

## 3. Visual Verification Protocol

Render and inspect the views relevant to the changed geometry or requested comparison.

```powershell
& $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python scripts/render_preview.py -- --blend path/to/scene.blend --request path/to/city.request --out-dir path/to/renders
```

1. **Overview & Top-Down Views**: Catch terrain/water holes, stray boundary slabs, and macro layout issues.
2. **Grounded Eye-Level Views** (configurable reference `~1.55 m` above surface, `~45° FOV`): Catch blocked doors/windows, pier encroachment, floating prop feet, dark curb seams, and color mismatches.
   - **Robust Framing (`--focus auto`)**: `render_preview.py` defaults to `--focus auto`, anchoring `ground_z = max(0, lo.z)` and computing `core_h` from the 95th percentile of instance tops above `ground_z` instead of full bbox height—so deep shafts (e.g. `-30 m` wells) or lone spires do not collapse overview framing. It also adapts pullback distance to 3D height (`v_span`), probes elevated front decks (e.g., boardwalks over water) when placing `02_front_eye_level.png`, and automatically nudges cameras past foreground occluders (`sightline_adjustments`; disable via `--no-sightline-adjust`). Override with `--ground-z` / `--focus-z`, or pass `--focus bbox` for legacy behavior.
   - **Lighting Presets (`--lighting day|dusk|night|overcast`)**: Defaults to `day`; use `night` or `dusk` for night-market/lantern scenes (auto-spawns warm point lights near lantern entities) and `overcast` for small-voxel pixel-art builds.
   - **Signature Vistas (`add_vista` / `--cameras`)**: Authors can register exact hero sightline cameras via `b.add_vista(name, location, target, lens=35.0)` in `scene_builder.py`, emitting `<request>.vistas.json` (auto-loaded by `render_preview.py`, or specify explicitly with `--cameras`). Each vista renders cleanly to `vista_<name>.png` without automatic sightline nudging so composed hero framing is inspected faithfully.
   - **Alpha-Aware QA Rendering (Preview Approximation Only)**: `render_preview.py` and plugin-free `scene_builder._apply_preview_material` map `appearance.opacity` (passed via `add_entity(..., color=..., opacity=60.0)`) to Principled BSDF `Alpha` (`DITHERED` alpha materials) and report `semi_transparent_applied` (use `--no-alpha` only as an A/B control). This is an offline Blender preview approximation—**not** identical to Yuanxing static-decoration preview (where `color_argb`'s 4th byte encodes color-blend strength rather than transparency).
   - **Native Preview Boundary (`use_plugin=False`)**: Available installed native preview meshes are loaded without an add-on; unavailable IDs use bounding-box proxies (`bbox_proxy_entities`). Blender previews approximate 6700/6701 color blending and 6710/6711 fill materials. Preview mesh precision and game appearance/collision may differ.
3. **Before/After Close-Ups**: Re-render every modified spot after fixing to verify zero regressions.
4. **Untouched-Entity Diff**: On refinement tasks, verify unmodified entities kept their original transforms and properties.
5. **Multi-Angle Self-Audit & Polish Gate (Blockout & Final — Before Handoff)**: Render and self-review every angle (overview, eye-level, rear/side, detail close-ups, and `vista_ref_match.png` when applicable) and iterate thoroughly before delivering. Check all of the following: (1) no camera clipping or foreground occluders (bollards, boulders, ship masts blocking hero vistas), (2) natural **terrain distribution**—varied elevation, smooth transitions, and no bare rectangular cake-cut cliff backs/sides, thin floating water sheets with hollow air underneath, or exposed water-pool corners, (3) **low asset repetition**—varied official prefab mixes, non-uniform orientations/scales/clusters, and no wedding-cake / bare-cylinder tower silhouettes or Lego primitive-stacked buildings/cliffs, (4) **rich material & color diversity**—balanced palette hierarchy, warm/cool accents, and varied textures/tints rather than flat monochrome spans, (5) unobstructed entrances, walkable paths, and all braces/supports/lanterns/signs/rocks seated cleanly on their real targets (never trusting `float_ok` without eye-checking the render), and (6) all reported counts/ratios/opacities copied verbatim from `audit_report.json` and `BUILD_SUMMARY` (never hand-typed from memory). Do not hand off a rough first pass—fix visual, terrain, repetition, and palette weaknesses and re-render until clean. For a layout matched to a user-authored design or a real-world site, use `work/reference_checklist.md` to compare `vista_ref_match.png` with the reference. Record which features the reference supports and which came from design choices.
6. **Interactive WebGL preview (Required on Scene Handoff)**. Always export and deliver `preview.html` when handing off a built or revised 3D scene (only skip for pure binary/export-only requests without a scene).
   ```powershell
   & $blender --factory-startup --background --disable-autoexec --python-exit-code 1 --python scripts/export_webgl_preview.py -- --blend path/to/scene.blend --request path/to/city.request --out path/to/deliverables/preview.html
   ```
   - Colored primitives and bounding-box proxies use `.request` RGB and opacity in the exported glTF material. Native tint nodes and procedural fills can differ from Blender renders.
   - The HTML includes Three.js, OrbitControls, GLTFLoader and their license. With a GLB up to 25 MiB it also embeds the model, so double-clicking the HTML opens the preview offline in a WebGL 2 browser.
   - Larger models and `--no-embed` produce a sibling `.glb`. Keep both files together and serve that directory locally with `python -m http.server --bind 127.0.0.1`, or raise `--embed-limit-mb` to deliver a single file.
   - Overview, Eye-Level, Rear and Top presets use the model's bounds in world space. The viewer also offers lighting presets, a ground grid and auto-rotation. Meshes include any bounding-box proxies present in the `.blend`.
