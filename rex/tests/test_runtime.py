import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from test_restart import CONFIG, TEMP


class ClaudeIdentityTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="rx-hook-", dir=TEMP))
        self.block = "01234567-89ab-cdef-0123-456789abcde1"
        self.env = {**os.environ, "XDG_STATE_HOME": str(self.root), "REX_BLOCK": f"block:{self.block}"}

    def hook(self, payload, env=None):
        result = subprocess.run(
            ["python3", str(CONFIG / "runtime.py"), "claude"],
            input=payload, text=True, capture_output=True, env=env or self.env, timeout=5,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual("", result.stdout, "a persistence hook must not add agent instructions")

    def test_records_the_exact_claude_conversation_and_parent_pid(self):
        session_id = "01234567-89ab-cdef-0123-456789abcdef"
        self.hook(json.dumps({"session_id": session_id, "cwd": "/some project"}))
        path = self.root / "rex-workspace/identities" / f"{self.block}.json"
        self.assertEqual({"app": "claude", "pid": os.getpid(), "session_id": session_id}, json.loads(path.read_text()))
        self.assertEqual(0o600, path.stat().st_mode & 0o777)

    def test_invalid_and_non_rex_inputs_do_not_create_identity_files(self):
        for payload in ["not JSON", "[]", '{"session_id":"--continue"}', "{}",
                        '{"session_id":42}', '{"session_id":[]}', '{"session_id":{}}']:
            self.hook(payload)
        self.hook('{"session_id":"01234567-89ab-cdef-0123-456789abcdef"}', {**self.env, "REX_BLOCK": "../../escape"})
        self.assertEqual([], list(self.root.rglob("*.json")))


if __name__ == "__main__":
    unittest.main()
