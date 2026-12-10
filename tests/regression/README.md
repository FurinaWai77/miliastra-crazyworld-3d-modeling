# 千星奇域 · 疯狂世界 3D 建模 — Regression Test Suite

Tests exercise the Python exporters, Blender scene tools, plugin-free and add-on workflows, and the offline WebGL viewer.

## Run the Tests

Run the tests from the skill directory. The `-B` flags keep Python bytecode out of the installed copy.

```bash
python -B tests/regression/run_regression.py
python -B -m unittest discover -s tests/regression -p "test_*.py"
python -B -m unittest discover -s scripts/offline_gia -p "test_*.py"
```

Each scenario run saves its artifacts and `report.json` to a fresh system temporary directory. The runner prints the report path when it finishes. Pass `--out DIR` for a specific location.

Use `--only R2,R3` for selected scenarios or `--only D` for document checks without Blender.

Set `WEBGL_TEST_BROWSER` to a Chromium or Edge executable to include the offline browser and camera test. The Blender exporter tests run independently of this setting.

## Scenarios

| ID | Script | Issues Covered | What It Verifies |
|---|---|---|---|
| **R1** | `scenes/deep_well.py` | 4.2 | `-30 m` shaft + surface houses: `--focus bbox` collapses (negative control), `--focus auto` stays on the ground band, 5 QA PNGs written |
| **R2** | `scenes/alpha_chain.py` | 4.3, 4.4 | Opacity and independent `color_argb`, collision and climbing flags, untinted ice and tinted petrified fill with fractional opacity, `.blend` reopen, `.gia` readback, and alpha vs `--no-alpha` pixel difference |
| **R3** | `scenes/hang_mount.py` | 4.5, 4.8, 4.9 | `prefab_bounds.py` pivot classification (`top`/`center`/`bottom`), `fit(anchor="top"/"bottom")` accuracy `≤ 0.02 m`, `audit_scene.py` upward-support BVH + `float_ok=True` expected vs unexpected classification + cluster summary + `--fail-on-unexpected` exit `3` |
| **R4** | `scenes/ring_layout.py` | 4.6 | `arc_line(facing="tangent"|"radial_out")` + `rx=90` discs (`radial_yaw(φ, RX90_DISC)`): PCA heading error `≤ 2°` + `probe_rotation.py` self-test |
| **R5** | `scenes/stage_flow.py` | 4.1, 4.7, 4.10 | `blockout` gate rejects final build, `allow_blockout=True` produces `640×400` evidence renders, final `fit()` build has 0 blockout entities + verified `.gia`, `classic` >200 warns without silent mismatch, `audit_scene.py` auto-detects mode from `.request` (negative control on wrong mode), one-build-per-process guard |
| **R6** | `scenes/audit_gates.py` | Audit controls | Live object edits against an unchanged snapshot, entity caps, opt-in landscape goals, repeated building prefabs, primitive and grounding warnings |
| **R7** | `run_regression.py` | Plain Blender meshes | Grounding without a `.request`, independent identities for numeric object names and GIL IDs, prefix and ID exemptions, and exit `3` for an unexpected float |
| **R8** | `run_regression.py` | Request sidecars | Rebuilding the same request clears obsolete automatic vistas and floating exemptions when an entity ID is reused. An explicit camera file still loads. |
| **R9** | `scenes/evaluated_geometry.py` | Evaluated geometry | Grounding on a triangular prism and a reflected box, core camera framing, hiding a collection instance, and preserving nested instance geometry through native appearance and QA overlays |
| **D** | `run_regression.py` | Docs | Checks key terms and relative links in the skill documentation |
