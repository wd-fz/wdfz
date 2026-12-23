from contextlib import redirect_stdout
import io
import sys
from pathlib import Path
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from ci.quality import code_only, rule_errors, rendering_errors, unrun_tests
from ci.common import run


class BoundaryTests(unittest.TestCase):
    def test_vulkan_contract_rejects_fallbacks_and_feature_overrides(self):
        project = (Path(__file__).resolve().parents[2] / "project.godot").read_text()
        self.assertEqual(rendering_errors(project), [])
        for broken in [project.replace('driver.android="vulkan"', 'driver.android="opengl3"'),
                       project.replace('driver.ios="metal"', 'driver.ios="vulkan"'),
                       project.replace('fallback_to_vulkan.ios=false', 'fallback_to_vulkan.ios=true'),
                       project.replace('fallback_to_opengl3=false', 'fallback_to_opengl3=true'),
                       project.replace('fallback_to_d3d12=false', 'fallback_to_d3d12=true'),
                       project.replace('rendering_method.mobile="mobile"', 'rendering_method.mobile="gl_compatibility"'),
                       project.replace('[rendering]', '[rendering]\nrendering_device/driver.windows.debug="d3d12"')]:
            with self.subTest(broken=broken):
                self.assertTrue(rendering_errors(broken))

    def test_a_test_the_full_run_leaves_out_is_reported(self):
        suite = "func test_a():\n\tawait test_b()\nfunc test_b():\n\tpass\nfunc test_c():\n\tpass\n"
        one = 'preload("res://tests/suites/one.gd").new(self)'
        runner = f"var first := {one}\nawait first.test_a()\nawait other.test_c()\n"
        self.assertEqual(unrun_tests("one", suite, runner), ["test_c"])
        self.assertEqual(unrun_tests("one", suite, f"{runner}await {one}.test_c()\n"), [])

    def test_helpers_are_rules_too(self):
        self.assertTrue(rule_errors("game/features/story/helper.gd", "extends RefCounted\nvar data = FileAccess.open('x', 1)", {}))

    def test_indirect_adapter_dependency(self):
        self.assertTrue(rule_errors("game/features/story/dread.gd", 'var scale = CampusData.layout("out")',
                                    {"CampusData": "game/infrastructure/content/campus_data.gd"}))

    def test_core_cannot_depend_on_a_feature(self):
        self.assertTrue(rule_errors("game/core/session/session.gd", "var module: InventoryModule",
                                    {"InventoryModule": "game/features/items/inventory_module.gd"}))

    def test_comments_strings_and_multiline_literals_are_not_dependencies(self):
        source = '# FileAccess\nvar label = "Input # get_tree()"\nvar s = """Node\nCampusData"""\n'
        self.assertEqual(rule_errors("game/features/demo/example.gd", source, {}), [])
        self.assertEqual(code_only(source).count("\n"), source.count("\n"))

    def test_zero_exit_with_script_error_fails(self):
        with tempfile.TemporaryDirectory() as directory, redirect_stdout(io.StringIO()):
            with self.assertRaises(RuntimeError):
                run("printed-error", [sys.executable, "-c", "print('SCRIPT ERROR: parse failed')"], Path(directory))

    def test_nonzero_exit_fails_and_retains_log(self):
        with tempfile.TemporaryDirectory() as directory, redirect_stdout(io.StringIO()):
            with self.assertRaises(RuntimeError):
                run("exit-error", [sys.executable, "-c", "print('diagnostic'); exit(2)"], Path(directory))
            self.assertIn("diagnostic", (Path(directory) / "exit-error.log").read_text())

    def test_printed_error_stops_a_process_that_does_not_exit(self):
        with tempfile.TemporaryDirectory() as directory, redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, "printed an engine error"):
                run("stuck-script", [sys.executable, "-c",
                    "import time; print('SCRIPT ERROR: parse failed', flush=True); time.sleep(30)"],
                    Path(directory), timeout=3)


if __name__ == "__main__":
    unittest.main()
