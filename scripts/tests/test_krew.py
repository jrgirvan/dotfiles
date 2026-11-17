"""Test Krew setup with isolated package-manager fakes, without downloads."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


DOTFILES = Path(__file__).resolve().parents[2]
TEMP = Path(tempfile.gettempdir()) / "opencode"


class KrewSetupTests(unittest.TestCase):
    def setUp(self):
        TEMP.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix="krew-test-", dir=TEMP)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "dotfiles with spaces"
        (self.root / "scripts").mkdir(parents=True)
        (self.root / "krew").mkdir()
        script = DOTFILES / "scripts/krew.sh"
        shutil.copyfile(script, self.root / "scripts/krew.sh")
        self.manifest = self.root / "krew/plugins.txt"
        self.manifest.write_text("ctx\nns\noidc-login\n")
        self.home = Path(self.temp.name) / "home with spaces"
        (self.home / "work").mkdir(parents=True)
        self.bin = Path(self.temp.name) / "bin"
        self.bin.mkdir()
        self.krew_root = self.home / "custom-krew"
        (self.krew_root / "bin").mkdir(parents=True)
        (self.krew_root / "bin/kubectl-krew").write_text("#!/bin/sh\nexit 0\n")
        (self.krew_root / "bin/kubectl-krew").chmod(0o700)
        self.state = Path(self.temp.name) / "installed.json"
        self.state.write_text("[]")
        self.log = Path(self.temp.name) / "calls.jsonl"
        self.env = dict(os.environ, HOME=str(self.home), KREW_ROOT=str(self.krew_root),
                        PATH=f"{self.bin}:/usr/bin:/bin", TEST_STATE=str(self.state),
                        TEST_LOG=str(self.log), TEST_FAIL="")
        self.env.pop("WORK_ENV", None)
        self.executable("mise", '''#!/bin/bash
set -e
[[ "$1" == exec && "$2" == --cd && "$3" == "$HOME/work" && "$4" == -- ]]
cd "$3"
shift 4
export WORK_ENV=1
exec "$@"
''')
        self.executable("kubectl", f"#!{sys.executable}\n" + '''
import json, os, sys
from pathlib import Path
assert os.environ.get("WORK_ENV") == "1", "work mise environment missing"
assert Path.cwd().samefile(Path(os.environ["HOME"]) / "work")
assert os.environ["PATH"].split(":")[0] == os.environ["KREW_ROOT"] + "/bin"
args = sys.argv[1:]
with open(os.environ["TEST_LOG"], "a") as log:
    log.write(json.dumps(args) + "\\n")
assert args[0] == "krew"
state = Path(os.environ["TEST_STATE"])
installed = json.loads(state.read_text())
if args[1] == "list":
    if os.environ["TEST_FAIL"] == "list":
        print("index unavailable", file=sys.stderr)
        sys.exit(17)
    print("\\n".join(["krew"] + installed))
elif args[1] == "install":
    plugin = args[2]
    if os.environ["TEST_FAIL"] == plugin:
        print("download failed: " + plugin, file=sys.stderr)
        sys.exit(23)
    assert plugin not in installed, "attempted to reinstall an existing plugin"
    installed.append(plugin)
    state.write_text(json.dumps(installed))
else:
    raise AssertionError("unexpected operation: " + str(args))
''')

    def executable(self, name, content):
        path = self.bin / name
        path.write_text(content)
        path.chmod(0o700)

    def run_script(self):
        return subprocess.run(["/bin/bash", str(self.root / "scripts/krew.sh")],
                              cwd="/", env=self.env, text=True, capture_output=True, timeout=10)

    def calls(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()] if self.log.exists() else []

    def test_installs_manifest_plugins_in_work_environment(self):
        result = self.run_script()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(["ctx", "ns", "oidc-login"], json.loads(self.state.read_text()))

    def test_repeat_run_skips_installed_plugins_without_upgrading(self):
        self.state.write_text('["ctx", "ns", "oidc-login"]')
        for _ in range(2):
            result = self.run_script()
            self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual([["krew", "list"], ["krew", "list"]], self.calls())

    def test_installs_only_missing_plugins(self):
        self.state.write_text('["ctx", "oidc-login"]')
        result = self.run_script()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(["krew", "install", "ns"], self.calls()[-1])
        self.assertEqual(2, len(self.calls()))

    def test_download_failure_is_visible_and_stops_installation(self):
        self.env["TEST_FAIL"] = "ns"
        result = self.run_script()
        self.assertEqual(23, result.returncode, result.stderr)
        self.assertIn("download failed: ns", result.stderr)
        self.assertEqual(["ctx"], json.loads(self.state.read_text()))

    def test_list_failure_is_not_treated_as_empty_installation(self):
        self.env["TEST_FAIL"] = "list"
        result = self.run_script()
        self.assertEqual(17, result.returncode, result.stderr)
        self.assertIn("index unavailable", result.stderr)
        self.assertEqual([["krew", "list"]], self.calls())

    def test_missing_krew_is_an_actionable_error(self):
        (self.krew_root / "bin/kubectl-krew").unlink()
        result = self.run_script()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("Krew", result.stderr)
        self.assertEqual([], self.calls())

    def test_missing_mise_is_an_actionable_error(self):
        (self.bin / "mise").unlink()
        result = self.run_script()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("mise", result.stderr)
        self.assertEqual([], self.calls())

    def test_manifest_supports_comments_blank_lines_and_no_final_newline(self):
        self.manifest.write_text("# plugins\n\nctx\nns\noidc-login")
        result = self.run_script()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(["ctx", "ns", "oidc-login"], json.loads(self.state.read_text()))

    def test_invalid_plugin_is_rejected_before_package_manager_calls(self):
        self.manifest.write_text("ctx\n--help\n")
        result = self.run_script()
        self.assertNotEqual(0, result.returncode)
        self.assertIn("Invalid plugin", result.stderr)
        self.assertEqual([], self.calls())

    def test_bootstrap_runs_dedicated_step_after_work_tools(self):
        setup = (DOTFILES / "scripts/setup.sh").read_text()
        work = setup.index('mise install --yes --cd "$HOME/work"')
        krew = setup.index('bash "$SCRIPT_DIR/krew.sh"')
        post = setup.index('bash "$SCRIPT_DIR/post-install.sh"')
        self.assertLess(work, krew)
        self.assertLess(krew, post)
        self.assertNotIn("kubectl krew install", (DOTFILES / "scripts/post-install.sh").read_text())

    def test_tracked_manifest_contains_the_three_required_plugins(self):
        lines = (DOTFILES / "krew/plugins.txt").read_text().splitlines()
        self.assertEqual(["ctx", "ns", "oidc-login"],
                         [line for line in lines if line and not line.startswith("#")])


class KrewFixtureTests(unittest.TestCase):
    def test_fixture_creates_its_temp_directory_when_missing(self):
        TEMP.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="krew-fixture-", dir=TEMP) as parent:
            missing = Path(parent) / "new-temp-root"
            fixture = KrewSetupTests("test_installs_manifest_plugins_in_work_environment")
            self.addCleanup(fixture.doCleanups)
            with mock.patch.object(sys.modules[__name__], "TEMP", missing):
                fixture.setUp()
            self.assertTrue(fixture.root.is_dir())


if __name__ == "__main__":
    unittest.main()
