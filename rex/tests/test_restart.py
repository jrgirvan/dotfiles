"""Exercise restoration through real Rex servers, never the user's server."""

import json
import fcntl
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import shutil
import shlex
import subprocess
import tempfile
import time
import unittest


CONFIG = Path(__file__).resolve().parents[1]
DOTFILES = CONFIG.parent
TEMP = os.environ.get("REX_TEST_TMPDIR", str(Path(tempfile.gettempdir()) / "opencode"))


class RexServer:
    def __init__(self):
        self.root = Path(tempfile.mkdtemp(prefix="rx-test-", dir=TEMP)).resolve()
        socket = str(self.root / "s.sock").replace("/private/var/", "/var/", 1)
        self.endpoint = "unix://" + socket
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("REX_")}
        self.env.update({
            "SHELL": "/bin/zsh",
            "XDG_CONFIG_HOME": str(self.root / "config"),
            "XDG_STATE_HOME": str(self.root / "state"),
            "ZDOTDIR": str(self.root / "zsh"),
            "AGENT_LOG_DIR": str(self.root),
        })
        (self.root / "config").mkdir()
        (self.root / "config/rex").symlink_to(CONFIG, target_is_directory=True)
        (self.root / "bin").mkdir()
        wrapper = self.root / "bin/rex"
        wrapper.write_text(
            f'#!/bin/sh\nexec {shlex.quote(shutil.which("rex"))} --autostart=false '
            f'-S {shlex.quote(self.endpoint)} "$@"\n'
        )
        wrapper.chmod(0o700)
        (self.root / "zsh").mkdir()
        hook = DOTFILES / "zsh/conf.d/95-rex-restore.zsh"
        (self.root / "zsh/.zshrc").write_text(
            f'HISTFILE=/dev/null\npath=("{self.root}/bin" $path)\n'
            f'[[ ! -f "{hook}" ]] || source "{hook}"\n'
        )
        self.repo = self.root / "repo with spaces; literal"
        subprocess.run(["jj", "git", "init", str(self.repo)], check=True, capture_output=True)
        self.log = (self.root / "server.log").open("a")
        self.process = None

    def fake_agent(self, name="opencode"):
        # A real foreground process/argv, without contacting any AI provider.
        source = self.root / "agent.c"
        source.write_text(r'''
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
int main(int argc, char **argv) {
  char path[4096];
  snprintf(path, sizeof(path), "%s/%s.argv", getenv("AGENT_LOG_DIR"), getenv("REX_BLOCK"));
  FILE *file = fopen(path, "a");
  if (!file) return 1;
  fprintf(file, "launch\n");
  for (int i = 1; i < argc; i++) fprintf(file, "%s\n", argv[i]);
  fclose(file);
  for (;;) pause();
}
'''.replace('getenv("AGENT_LOG_DIR")', json.dumps(str(self.root))))
        executable = self.root / "bin" / name
        subprocess.run(["cc", str(source), "-o", str(executable)], check=True, capture_output=True)
        return executable

    def agent_ready(self, bid):
        path = self.root / f"{bid}.argv"
        return path.exists() and path.read_text().startswith("launch\n")

    def cli(self, *args, json_output=True):
        result = subprocess.run(
            [shutil.which("rex"), "--autostart=false", "-S", self.endpoint, *args],
            env=self.env, text=True, capture_output=True, timeout=20,
        )
        if result.returncode:
            raise AssertionError(f"rex {' '.join(args)}: {result.stderr}")
        return json.loads(result.stdout) if json_output else result.stdout

    def start(self):
        self.process = subprocess.Popen(
            [shutil.which("rex"), "server", "run", "--listen", self.endpoint,
             "--state-dir", str(self.root / "server-state"), "--config", "/dev/null"],
            env=self.env, stdout=self.log, stderr=self.log,
        )
        self.eventually(lambda: self.cli("server", "status", "--json"))

    def stop(self):
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            self.process.wait(timeout=20)

    def close(self):
        if self.process is not None and self.process.poll() is None:
            for session in self.cli("ls", "--json").get("sessions", []):
                sid = session["session_id"]
                view = self.cli("session", "inspect", sid, "--json")
                for window in view["windows"]:
                    for layer in window["layers"]:
                        for block in layer["blocks"]:
                            output = self.cli("capture", "-s", sid, "-b", block["block_id"], "--trim", json_output=False)
                            (self.root / (block["block_id"].replace(":", "-") + ".txt")).write_text(output)
        self.stop()
        self.log.close()

    def eventually(self, check, timeout=15):
        deadline = time.monotonic() + timeout
        while True:
            try:
                result = check()
                if result:
                    return result
            except (AssertionError, KeyError, FileNotFoundError) as error:
                last_error = error
            else:
                last_error = AssertionError("condition not met")
            if time.monotonic() >= deadline:
                raise AssertionError(f"{last_error}; diagnostics: {self.root}")
            time.sleep(0.1)

    def foreground(self, sid, bid):
        result = self.cli("block", "call", "-s", sid, "-b", bid, "process")
        return result.get("foreground", {})

    def snapshot(self):
        script = CONFIG / "restore.lua"
        if script.exists():
            self.cli("do", str(script), "mode=snapshot")


class RestartTests(unittest.TestCase):
    def setUp(self):
        self.server = RexServer()
        self.addCleanup(self.server.close)
        self.server.start()

    def test_normal_app_exit_clears_its_restart_record(self):
        server = self.server
        created = server.cli("new", "Exit test", "--keep-open", "-c", str(server.repo), "--shell=none",
                             "--json", "--", shutil.which("nvim"), "--clean")
        sid = created["session_id"]
        bid = created["initial_windows"][0]["block_ids"][0]
        server.eventually(lambda: server.foreground(sid, bid).get("name") == "nvim")
        server.snapshot()
        record = server.root / "state/rex-workspace/apps" / (bid.removeprefix("block:") + ".json")
        self.assertTrue(record.exists())
        server.cli("send", "-s", sid, "-b", bid, ":qa!", json_output=False)
        server.cli("send-key", "-s", sid, "-b", bid, "enter", json_output=False)
        server.eventually(lambda: server.cli("block", "call", "-s", sid, "-b", bid, "process")["last_exit"] is not None)
        server.snapshot()
        self.assertFalse(record.exists(), "a deliberately exited app must not reopen on restart")

    def test_only_one_tracker_runs_per_server_instance(self):
        server = self.server
        instance = server.cli("server", "status", "--json")["instance_id"]
        script = str(CONFIG / "restore.lua")
        server.cli("do", script, "mode=start")
        lock_path = server.root / f"state/rex-workspace/watch-{instance}.lock"
        server.eventually(lock_path.exists)
        with lock_path.open("r+") as lock:
            def locked():
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    return True
                fcntl.flock(lock, fcntl.LOCK_UN)
                return False
            server.eventually(locked)
            server.cli("do", script, "mode=start")
            self.assertTrue(locked())

    def test_agent_panes_resume_distinct_ids_and_keep_a_last_moment_session_switch(self):
        server = self.server
        executable = server.fake_agent()
        created = server.cli("new", "Agents", "-c", str(server.repo), "--shell=none", "--json", "--", str(executable))
        sid = created["session_id"]
        first = created["initial_windows"][0]["block_ids"][0]
        second = server.cli("split", "-s", sid, "-b", first, "-c", str(server.repo),
                            "--shell=none", "--json", "--", str(executable))["block_ids"][0]
        identities = server.root / "state/rex-workspace/identities"
        identities.mkdir(parents=True, mode=0o700)
        for bid, session_id in [(first, "ses_alpha"), (second, "ses_beta")]:
            server.eventually(lambda: server.foreground(sid, bid).get("name") == "opencode")
            server.eventually(lambda: server.agent_ready(bid))
            record = {"app": "opencode", "pid": server.foreground(sid, bid)["pid"], "session_id": session_id}
            (identities / (bid.removeprefix("block:") + ".json")).write_text(json.dumps(record))
        server.snapshot()
        path = identities / (first.removeprefix("block:") + ".json")
        record = json.loads(path.read_text())
        record["session_id"] = "ses_gamma"
        path.write_text(json.dumps(record))
        server.stop()
        server.start()
        for bid, session_id in [(first, "ses_gamma"), (second, "ses_beta")]:
            log = server.root / f"{bid}.argv"
            server.eventually(lambda: log.read_text().count("launch\n") == 2)
            self.assertEqual(["launch", "launch", "--session", session_id], log.read_text().splitlines())

    def test_stale_agent_identity_reopens_the_app_without_selecting_another_conversation(self):
        server = self.server
        executable = server.fake_agent()
        created = server.cli("new", "Stale identity", "-c", str(server.repo), "--shell=none", "--json", "--", str(executable))
        sid = created["session_id"]
        bid = created["initial_windows"][0]["block_ids"][0]
        server.eventually(lambda: server.agent_ready(bid))
        identities = server.root / "state/rex-workspace/identities"
        identities.mkdir(parents=True, mode=0o700)
        (identities / (bid.removeprefix("block:") + ".json")).write_text(
            json.dumps({"app": "opencode", "pid": -1, "session_id": "ses_wrong"}))
        server.snapshot()
        server.stop()
        server.start()
        log = server.root / f"{bid}.argv"
        server.eventually(lambda: log.read_text().count("launch\n") == 2)
        self.assertEqual(["launch", "launch"], log.read_text().splitlines())

    def test_restore_plan_is_one_shot_and_never_reopens_on_the_same_server(self):
        server = self.server
        created = server.cli("new", "Plans", "-c", str(server.repo), "--shell=none", "--json", "--", "/bin/zsh", "-df")
        sid = created["session_id"]
        bid = created["initial_windows"][0]["block_ids"][0]
        status = server.cli("server", "status", "--json")
        apps = server.root / "state/rex-workspace/apps"
        apps.mkdir(parents=True, mode=0o700)
        path = apps / (bid.removeprefix("block:") + ".json")
        entry = {"app": "nvim", "cwd": str(server.repo), "pid": 1, "block_id": bid,
                 "session_id": sid, "host_id": status["host_id"], "instance_id": status["instance_id"]}
        restore = lambda: server.cli("do", "-s", sid, "-b", bid, str(CONFIG / "restore.lua"))
        path.write_text(json.dumps(entry))
        self.assertEqual({}, restore())
        entry["instance_id"] = "older-instance"
        path.write_text(json.dumps(entry))
        self.assertEqual({"command": ["nvim"], "cwd": str(server.repo)}, restore())
        self.assertEqual({}, restore())
        self.assertEqual("zsh", server.foreground(sid, bid)["name"], "return plans; never type into the terminal")
        for invalid in ["not JSON", "[]", json.dumps({**entry, "app": "sh"}),
                        json.dumps({**entry, "host_id": "other-host"}),
                        json.dumps({**entry, "cwd": "/bad\npath"}),
                        json.dumps({**entry, "session_id": "other-session"})]:
            path.write_text(invalid)
            self.assertEqual({}, restore())
        identities = server.root / "state/rex-workspace/identities"
        (identities / (bid.removeprefix("block:") + ".json")).write_text(
            json.dumps({"app": "opencode", "session_id": "ses_unbound"}))
        path.write_text(json.dumps({**entry, "app": "opencode", "pid": None}))
        self.assertEqual({"command": ["opencode"], "cwd": str(server.repo)}, restore(),
                         "missing PIDs must not count as a matching agent identity")

    def test_switching_to_an_untracked_command_clears_the_previous_app_record(self):
        server = self.server
        created = server.cli("new", "Unknown command", "-c", str(server.repo), "--shell=none", "--json", "--", "/bin/sleep", "600")
        sid = created["session_id"]
        bid = created["initial_windows"][0]["block_ids"][0]
        status = server.cli("server", "status", "--json")
        apps = server.root / "state/rex-workspace/apps"
        apps.mkdir(parents=True, mode=0o700)
        path = apps / (bid.removeprefix("block:") + ".json")
        path.write_text(json.dumps({"app": "nvim", "cwd": str(server.repo), "pid": -1, "block_id": bid,
                                   "session_id": sid, "host_id": status["host_id"], "instance_id": status["instance_id"]}))
        server.eventually(lambda: server.foreground(sid, bid).get("name") == "sleep")
        server.snapshot()
        self.assertFalse(path.exists(), "a previously used app is not the currently running command")

    def test_tracker_detects_an_app_started_manually_inside_a_shell(self):
        server = self.server
        executable = server.fake_agent()
        created = server.cli("new", "Shell launched app", "-c", str(server.repo), "--shell=none", "--json", "--", "/bin/zsh", "-df")
        sid = created["session_id"]
        bid = created["initial_windows"][0]["block_ids"][0]
        server.cli("do", str(CONFIG / "restore.lua"), "mode=start")
        server.cli("send", "-s", sid, "-b", bid, shlex.quote(str(executable)), json_output=False)
        server.cli("send-key", "-s", sid, "-b", bid, "enter", json_output=False)
        record = server.root / "state/rex-workspace/apps" / (bid.removeprefix("block:") + ".json")
        server.eventually(lambda: record.exists() and json.loads(record.read_text())["app"] == "opencode")
        server.eventually(lambda: server.agent_ready(bid))
        server.stop()
        server.start()
        log = server.root / f"{bid}.argv"
        server.eventually(lambda: log.read_text().count("launch\n") == 2)

    def test_claude_uses_the_panes_exact_conversation_id(self):
        server = self.server
        executable = server.fake_agent("claude")
        created = server.cli("new", "Claude", "-c", str(server.repo), "--shell=none", "--json", "--", str(executable))
        sid = created["session_id"]
        bid = created["initial_windows"][0]["block_ids"][0]
        server.eventually(lambda: server.agent_ready(bid))
        identities = server.root / "state/rex-workspace/identities"
        identities.mkdir(parents=True, mode=0o700)
        session_id = "01234567-89ab-cdef-0123-456789abcdef"
        (identities / (bid.removeprefix("block:") + ".json")).write_text(json.dumps({
            "app": "claude", "pid": server.foreground(sid, bid)["pid"], "session_id": session_id}))
        server.snapshot()
        server.stop()
        server.start()
        log = server.root / f"{bid}.argv"
        server.eventually(lambda: log.read_text().count("launch\n") == 2)
        self.assertEqual(["launch", "launch", "--resume", session_id], log.read_text().splitlines())

    def test_tracker_start_failure_preserves_an_unclaimed_restore_plan(self):
        server = self.server
        created = server.cli("new", "Failed startup", "-c", str(server.repo), "--shell=none", "--json", "--", "/bin/zsh", "-df")
        sid = created["session_id"]
        bid = created["initial_windows"][0]["block_ids"][0]
        status = server.cli("server", "status", "--json")
        apps = server.root / "state/rex-workspace/apps"
        apps.mkdir(parents=True, mode=0o700)
        path = apps / (bid.removeprefix("block:") + ".json")
        entry = {"app": "nvim", "cwd": str(server.repo), "pid": 1, "block_id": bid,
                 "session_id": sid, "host_id": status["host_id"], "instance_id": "older-instance"}
        path.write_text(json.dumps(entry))
        code = ('rex.exec.start = function() return nil, "simulated watcher failure" end; '
                f'return dofile({json.dumps(str(CONFIG / "restore.lua"))})')
        with self.assertRaisesRegex(AssertionError, "simulated watcher failure"):
            server.cli("do", "-s", sid, "-b", bid, "-e", code)
        self.assertTrue(path.exists(), "a failed bootstrap must not consume the app's plan")

    def test_concurrent_snapshots_do_not_share_a_temporary_state_file(self):
        server = self.server
        created = server.cli("new", "Concurrent snapshots", "-c", str(server.repo), "--shell=none", "--json", "--", shutil.which("nvim"), "--clean")
        sid = created["session_id"]
        bid = created["initial_windows"][0]["block_ids"][0]
        server.eventually(lambda: server.foreground(sid, bid).get("name") == "nvim")
        code = ('local encode = rex.json.encode; rex.json.encode = function(value, opts) '
                'local text = encode(value, opts); rex.sleep(0.3); return text end; '
                f'rex.args.mode = "snapshot"; return dofile({json.dumps(str(CONFIG / "restore.lua"))})')
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: server.cli("do", "-e", code), range(2)))
        self.assertEqual([1, 1], [result["tracked"] for result in results])

    def test_workspace_reopens_neovim_and_lazyjj_in_their_original_panes(self):
        server = self.server
        created = server.cli("new", "Restore test", "-c", str(server.repo), "--shell=none",
                             "--json", "--", shutil.which("nvim"), "--clean")
        sid = created["session_id"]
        nvim = created["initial_windows"][0]["block_ids"][0]
        split = server.cli("split", "-s", sid, "-b", nvim, "--ratio", "30",
                           "-c", str(server.repo), "--shell=none", "--json", "--", shutil.which("lazyjj"))
        lazyjj = split["block_ids"][0]
        server.cli("window", "new", "-s", sid, "Shell", "-c", str(server.repo), "--json")
        for bid, name in [(nvim, "nvim"), (lazyjj, "lazyjj")]:
            server.eventually(lambda: server.foreground(sid, bid).get("name") == name)
        before = server.cli("session", "inspect", sid, "--json")
        server.snapshot()
        server.stop()
        server.start()
        after = server.cli("session", "inspect", sid, "--json")
        self.assertEqual([w["window_id"] for w in before["windows"]],
                         [w["window_id"] for w in after["windows"]])
        self.assertEqual(before["windows"][0]["layers"][0]["layout"],
                         after["windows"][0]["layers"][0]["layout"])
        for bid, name in [(nvim, "nvim"), (lazyjj, "lazyjj")]:
            server.eventually(lambda: server.foreground(sid, bid).get("name") == name)
            self.assertEqual(str(server.repo), server.foreground(sid, bid)["cwd"])


if __name__ == "__main__":
    unittest.main()
