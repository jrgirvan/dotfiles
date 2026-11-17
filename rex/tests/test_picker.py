"""Exercise the picker with real Rex API responses on an isolated server."""

import json
import unittest

from test_restart import CONFIG, RexServer


class PickerTests(unittest.TestCase):
    def setUp(self):
        self.server = RexServer()
        self.addCleanup(self.server.close)
        self.home = self.server.root / "home"
        for path in [self.home / ".hidden", self.home / "work/existing", self.home / "personal/new ' project"]:
            path.mkdir(parents=True)
        self.server.env.update({"HOME": str(self.home), "REX_WORKSPACE_DISABLE": "1"})
        self.server.env.pop("XDG_CACHE_HOME", None)
        self.history = self.home / ".cache/rex/session-history.json"
        self.server.start()
        session = self.server.cli("new", "custom label", "-c", str(self.home / "work/existing"), "--json")
        self.sid = session["session_id"]
        bid = session["initial_windows"][0]["block_ids"][0]
        self.server.eventually(
            lambda: self.server.foreground(self.sid, bid).get("cwd") == str(self.home / "work/existing")
        )

    def script(self, code, session_id=None):
        modules = json.dumps(str(CONFIG / "?.lua"))
        return self.server.cli("do", "-s", session_id or self.sid, "-e",
                               f'package.path = {modules} .. ";" .. package.path; local picker = require("picker"); '
                               'assert(rex.call("session.attach_all", {event_scope="session"})); ' + code,
                               "--json")

    def action(self, name, current, choice=None):
        config = json.dumps(str(CONFIG / "init.lua"))
        search_path = json.dumps(str(CONFIG / "?.lua"))
        pick = json.dumps(choice) if choice is not None else 'nil, "cancelled"'
        return self.script(
            f'package.path = {search_path} .. ";" .. package.path; '
            'local actions, selected = {}, nil; rex.action = function(spec) actions[spec.name] = spec.run end; '
            f'dofile({config}); rex.ui.pick = function() return {pick} end; '
            'rex.client.queue = function(name, args) if name == "session.select" then selected = args.session_id end end; '
            f'assert(actions[{json.dumps(name)}], "missing Rex action")({{ session_id = rex.session_id }}); return selected',
            current,
        )

    def test_picker_and_toggle_persist_four_visits_including_repeats(self):
        other = self.server.cli("new", "other", "--json")["session_id"]
        self.assertEqual(other, self.action("project_picker", self.sid, other))
        self.assertEqual([other, self.sid], json.loads(self.history.read_text()))
        self.assertEqual(self.sid, self.action("last_session", other))
        self.assertEqual(other, self.action("last_session", self.sid))
        self.assertEqual(self.sid, self.action("last_session", other))
        self.assertEqual([self.sid, other, self.sid, other], json.loads(self.history.read_text()))

    def test_cancel_does_not_record_a_visit_and_reselect_does_not_duplicate_it(self):
        self.assertIsNone(self.action("project_picker", self.sid))
        self.assertFalse(self.history.exists())
        self.action("project_picker", self.sid, self.sid)
        self.assertEqual([self.sid], json.loads(self.history.read_text()))
        self.assertIsNone(self.action("last_session", self.sid))

    def test_toggle_skips_closed_sessions_and_the_current_session(self):
        other = self.server.cli("new", "other", "--json")["session_id"]
        closed = self.server.cli("new", "closed", "--json")["session_id"]
        self.history.parent.mkdir(parents=True)
        self.history.write_text(json.dumps([self.sid, closed, self.sid, other]))
        self.server.cli("kill", closed, json_output=False)
        self.assertEqual(other, self.action("last_session", self.sid))

    def test_picker_records_a_new_session_even_after_a_corrupt_cache(self):
        self.history.parent.mkdir(parents=True)
        self.history.write_text("interrupted")
        selected = self.action("project_picker", self.sid, "dir:" + str(self.home / ".hidden"))
        self.assertIsNotNone(selected)
        self.assertEqual([selected, self.sid], json.loads(self.history.read_text()))

    def test_native_rows_include_hidden_directories_and_deduplicate_the_existing_session(self):
        items = self.script("local items = picker.collect(); return items")
        first_session = next(item for item in items if item["detail"] == "Session")
        self.assertEqual(self.sid, first_session["id"])
        self.assertEqual("existing", first_session["title"])
        ids = {item["id"] for item in items}
        self.assertIn("dir:" + str(self.home / ".hidden"), ids)
        self.assertIn("dir:" + str(self.home / "personal/new ' project"), ids)
        self.assertNotIn("dir:" + str(self.home / "work/existing"), ids)

    def test_bookmarks_appear_first_without_duplicate_directory_rows(self):
        path = self.home / "work/datasync"
        path.mkdir()
        items = self.script("local items = picker.collect(); return items")
        self.assertEqual(["dotfiles", "nvim", "obsidian", "datasync", "operational-data-layer"],
                         [item["title"] for item in items[:5]])
        self.assertEqual(["star"] * 5 + ["terminal"], [item["icon"] for item in items[:6]])
        self.assertNotIn("dir:" + str(path), {item["id"] for item in items})
        self.assertTrue(any(item["icon"] == "folder" for item in items))

    def test_bookmark_opens_a_session_once_and_then_reuses_it(self):
        path = self.home / "work/operational-data-layer"
        path.mkdir()
        bookmark = "bookmark:" + str(path)
        selected = self.action("project_picker", self.sid, bookmark)
        self.assertIsNotNone(selected)
        view = self.server.cli("session", "inspect", selected, "--json")
        bid = view["windows"][0]["layers"][0]["blocks"][0]["block_id"]
        self.server.eventually(lambda: self.server.foreground(selected, bid).get("cwd") == str(path))
        queued = self.script(
            'rex.client.queue = function() end; '
            f'return picker.select_id({json.dumps(bookmark)})'
        )
        self.assertEqual(selected, queued)
        self.assertEqual(2, len(self.server.cli("ls", "--json")["sessions"]))

    def test_selection_creates_a_real_session_in_the_exact_directory(self):
        path = self.home / "personal/new ' project"
        result = self.script(
            f'rex.ui.pick = function(_) return {json.dumps("dir:" + str(path))} end; '
            'local result; rex.client.queue = function(name, args) result = args; result.action = name end; '
            'picker.run(); return result'
        )
        self.assertEqual("session.select", result["action"])
        view = self.server.cli("session", "inspect", result["session_id"], "--json")
        self.assertEqual("new ' project", view["label"])
        bid = view["windows"][0]["layers"][0]["blocks"][0]["block_id"]
        self.server.eventually(
            lambda: self.server.foreground(result["session_id"], bid).get("cwd") == str(path)
        )


if __name__ == "__main__":
    unittest.main()
