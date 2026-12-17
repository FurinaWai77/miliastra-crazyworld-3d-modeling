"""Optional offline integration tests with 8itlab's tools and openGil's test1.gil."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
MCP = os.environ.get("MILIASTRA_MCP")
FIXTURE = os.environ.get("MILIASTRA_TEST_GIL")


def scene(tool, **args):
    return {"tool": "scene_" + tool, "args": args}


@unittest.skipUnless(MCP and (Path(MCP) / "src/tool-registry.mjs").is_file()
                     and FIXTURE and Path(FIXTURE).is_file(),
                     "Set MILIASTRA_MCP and MILIASTRA_TEST_GIL for offline integration")
class GilMcpTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.source = self.folder / "original.gil"
        self.original = Path(FIXTURE).read_bytes()
        self.source.write_bytes(self.original)
        self.plan = self.folder / "steps.json"
        self.out = self.folder / "edited.gil"
        self.addCleanup(lambda: self.assertEqual(self.source.read_bytes(), self.original))

    def cli(self, *args, error=None):
        result = subprocess.run(
            [sys.executable, "-B", "scripts/gil_tools.py", *args],
            cwd=ROOT, capture_output=True, encoding="utf-8", timeout=180,
            env={**os.environ, "PYTHONUTF8": "1"})
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def run_plan(self, steps, *mode, error=None, source=None):
        self.plan.write_text(json.dumps({"steps": steps}), encoding="utf-8")
        report = self.cli("--source", source or self.source, "--plan", self.plan,
                          *(mode or ("--dry-run",)), error=error)
        if not error:
            self.assertTrue(report["verified"])
            self.assertEqual(report["operations"], [step["tool"] for step in steps])
            self.assertEqual(len(report["results"]), len(steps))
            self.assertEqual(report["in_game"], "not_tested")
        return report

    def test_describe_and_reject_unsafe_operations(self):
        names = self.cli("--describe")
        self.assertIn("scene_set_player_count", names)
        self.assertNotIn("scene_set_client_script", names)
        props = self.cli("--describe", "scene_set_player_count")["schema"]["properties"]
        self.assertEqual(set(props), {"min", "max"})
        for bad in (scene("set_client_script"), scene("remove_entities"),
                    scene("list_entities", mapPath=str(self.source)),
                    scene("set_player_count", max=2, outputName="override"),
                    scene("set_player_count", max=99)):
            with self.subTest(step=bad):
                self.run_plan([bad], "--out", self.out, error="Step 1")
                self.assertFalse(self.out.exists())
        self.run_plan([scene("set_player_count", max=3), scene("update_prefab", prefab="Absent", scale=2)],
                      "--out", self.out, error="Step 2")
        self.assertFalse(self.out.exists())

    def test_preview_publish_replay_and_read_saved_copy(self):
        steps = [scene("set_player_count", min=2, max=4), scene("set_revive", seconds=4, auto=True),
                 scene("add_respawn_point", name="Checkpoint", position=[2, 0, 3]),
                 scene("list_respawn_points")]
        preview = self.run_plan(steps)
        self.assertTrue(preview["dry_run"])
        self.assertFalse(self.out.exists())
        written = self.run_plan(steps, "--out", self.out)
        replay = self.run_plan(steps, "--verify", self.out)
        digest = hashlib.sha256(self.out.read_bytes()).hexdigest()
        for report in (preview, written, replay):
            self.assertEqual(report["output_sha256"], digest)
        read = self.run_plan([steps[-1]], source=self.out)
        self.assertEqual(read["output_sha256"], digest)
        state = read["results"][0]
        self.assertEqual(state["players"], {"min": 2, "max": 4})
        self.assertTrue(state["revive"]["auto"])
        self.assertEqual(state["revive"]["seconds"], 4)
        self.assertEqual(state["respawnPoints"][0]["position"], [2, 0, 3])
        self.run_plan(steps, "--out", self.out, error="already exists")
        self.run_plan([scene("set_player_count", max=1)], "--verify", self.out, error="differs")
        self.assertEqual(hashlib.sha256(self.out.read_bytes()).hexdigest(), digest)

    def test_world_settings_and_readback(self):
        result = self.run_plan([
            scene("list_entities"), scene("add_preset_point", name="Marker", position=[4, 0, 1]),
            scene("set_spawn", position=[0, 0, 2], rotation=[0, 90, 0]), scene("list_preset_points"),
            scene("set_level_settings", loadTier="high", aggroMode="custom"), scene("get_level_settings"),
            scene("set_camera", distance=12, fieldOfView=50), scene("list_cameras"),
            scene("set_class", allowClimb=False), scene("list_classes"),
            scene("set_faction_hostility", hostilePairs=[[1, 3]]), scene("list_factions"),
            scene("set_terrain", cells=[{"cell": [108, 109], "layers": 2}]), scene("get_terrain"),
            scene("add_environment", name="Dusk", hour=19, stars=True),
            scene("add_light", name="Lamp", environment="Dusk", position=[1, 2, 3]),
            scene("list_environments")])["results"]
        self.assertGreater(result[0]["total"], 0)
        points = result[3]["points"]
        self.assertEqual(next(p for p in points if p.get("spawn"))["rotation"], [0, 90, 0])
        self.assertIn("Marker", [p["name"] for p in points])
        self.assertEqual(result[5]["loadTier"], "high")
        self.assertEqual(result[5]["aggroMode"], "custom")
        self.assertEqual(result[7]["cameras"][0]["distance"], 12)
        self.assertFalse(result[9]["classes"][0]["allowClimb"])
        self.assertEqual(result[11]["factions"][0]["hostileTo"], [3])
        cell = next(c for c in result[13]["terrain"]["cells"] if c["cell"] == [108, 109])
        self.assertEqual(cell["layers"], 2)
        dusk = next(e for e in result[-1]["environments"] if e["name"] == "Dusk")
        self.assertEqual((dusk["hour"], dusk["lights"]), (19, 1))

    def test_prefabs_components_and_shop(self):
        result = self.run_plan([
            scene("add_prefab", asset=10005009, name="Coin", scale=0.5),
            scene("update_prefab", prefab="Coin", scale=0.75),
            scene("add_shape_prefab", name="Beacon", parts=[
                {"shape": "cube", "position": [0, 0.5, 0], "color": "#AE6240"}]),
            scene("list_prefabs"), scene("add_components", prefab="Coin", solid=False),
            scene("list_components", prefab="Coin"),
            scene("add_currency", name="Gold", startAmount=10), scene("list_currencies"),
            scene("add_item", name="Firewood", value={"currency": "Gold", "amount": 5}),
            scene("add_shop", name="Store", prefab="Coin",
                  sell=[{"item": "Firewood", "currency": "Gold", "price": 5}]),
            scene("list_items")])["results"]
        prefabs = {p["name"]: p for p in result[3]["prefabs"]}
        self.assertEqual(prefabs["Coin"]["scale"], [0.75] * 3)
        self.assertEqual(prefabs["Beacon"]["assetId"], 10005018)
        self.assertEqual(result[5]["found"][0]["prefabId"], result[0]["prefabId"])
        self.assertEqual(result[7]["characterBackpack"]["holdings"][0]["amount"], 10)
        offer = result[-1]["shops"][0]["sell"][0]
        self.assertEqual(offer["itemId"], result[8]["itemId"])
        self.assertEqual(offer["currencyId"], result[6]["currencyId"])

    def test_interface_events_and_skills(self):
        # Discover allocated graph IDs instead of assuming an empty graph library.
        created = self.run_plan([
            scene("add_graph", name="Dash", kind="characterSkill"),
            scene("add_graph", name="Swing", kind="creatureSkill")], "--out", self.out)["results"]
        dash, swing = [graph["graphId"] for graph in created]
        result = self.run_plan([
            scene("add_skill", name="Dash", graphId=dash), scene("list_skills"),
            scene("add_creature_skill", name="Swing", creature=30006002, graphId=swing, animation=6002003),
            scene("list_creature_skills"), scene("add_signal", name="Start"), scene("list_signals"),
            scene("add_unit_status", name="Sprint", speedPercent=30), scene("list_unit_statuses"),
            scene("add_global_timer", name="Clock", seconds=60), scene("list_global_timers"),
            scene("add_timer_display", name="Countdown", timer="Clock"),
            scene("add_text_box", name="Label", text="Hello"), scene("add_image", name="Badge"),
            scene("add_button", name="StartButton"), scene("add_progress_bar", name="Score", variable="Points", max=12),
            scene("add_card_selector", name="Choice", cards=[
                {"title": "A", "description": "Go"}, {"title": "B", "description": "Stay"}]),
            scene("list_interface")], source=self.out)["results"]
        self.assertEqual(result[1]["skills"][0]["graphId"], dash)
        self.assertEqual(result[3]["skills"][0]["graphId"], swing)
        self.assertIn("Start", result[5]["signals"])
        self.assertEqual(result[7]["statuses"][0]["effects"], ["speedPercent"])
        self.assertEqual(result[9]["timers"][0]["seconds"], 60)
        self.assertEqual(len(result[15]["cards"]), 2)
        controls = result[-1]["layouts"][0]["controls"]
        self.assertTrue({"Countdown", "Label", "Badge", "StartButton", "Score"} <= {c["name"] for c in controls})

    def test_client_controls_on_newer_save(self):
        fixture = Path(MCP) / "tests/fixtures/editor-2026-10-13-handui.gil"
        if not fixture.is_file():
            self.skipTest("Upstream handui fixture unavailable")
        result = self.run_plan([
            scene("list_client_scripts"),
            scene("add_client_template", template={"name": "Dot", "kind": "image", "size": [24, 24]}),
            scene("add_client_ui", name="HUD", controls=[{"name": "Panel", "kind": "image", "size": [30, 30]}]),
            scene("get_client_ui", ui="HUD")], source=fixture)["results"]
        self.assertEqual(result[0]["scripts"], [])
        self.assertEqual(result[2]["templates"][0]["templateIndex"], result[1]["templateIndex"])
        self.assertEqual(result[3]["interface"]["controls"][0]["size"], [30, 30])

    def test_creature_decision_graph_on_official_sample(self):
        fixture = next((Path(MCP) / "knowledge/samples/gil").glob("mh6riq9wvxqq_*.gil"), None)
        if not fixture:
            self.skipTest("Upstream complex creature sample unavailable")
        prefabs, skills, graph = self.run_plan([
            scene("list_prefabs"), scene("list_creature_skills"),
            scene("add_graph", kind="creatureDecision", name="Think")],
            "--out", self.out, source=fixture)["results"]
        target = next(p for p in prefabs["prefabs"] if p["assetId"] == 30006002)
        skill = next(s for s in skills["skills"] if s["creatureAssetId"] == target["assetId"])
        step = scene("set_creature_logic", prefab=target["name"], decisionGraphId=graph["graphId"],
                     skills=[{"skill": skill["skillId"]}], sharedCooldownSeconds=0.5)
        result = self.run_plan([step], source=self.out)["results"][0]
        self.assertEqual(result["prefabIds"], [target["prefabId"]])
        self.assertEqual(result["decisionGraphId"], graph["graphId"])
        self.assertEqual(result["skills"][0]["skillId"], skill["skillId"])
        self.assertEqual(result["sharedCooldownSeconds"], 0.5)


if __name__ == "__main__":
    unittest.main()
