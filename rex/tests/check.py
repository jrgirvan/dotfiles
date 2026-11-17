"""Run task checks; SDK/types are supplied from a separate development directory."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


CONFIG = Path(__file__).resolve().parents[1]
DOTFILES = CONFIG.parent


def run(*argv, **kwargs):
    subprocess.run(argv, cwd=DOTFILES, check=True, **kwargs)


def main():
    dependencies = Path(os.environ["REX_TEST_NODE_MODULES"]).resolve()
    for path in [CONFIG / "workspace.lua", CONFIG / "restore.lua", CONFIG / "watch.lua",
                 CONFIG / "picker.lua", CONFIG / "bookmarks.lua", CONFIG / "session_history.lua",
                 CONFIG / "tests/picker_test.lua"]:
        source = path.read_text()
        formatted = subprocess.run(
            ["stylua", "--syntax", "Lua51", "--indent-type", "Spaces", "--indent-width", "2",
             "--column-width", "120", "--collapse-simple-statement", "Always", "-"],
            input=source, text=True, capture_output=True, check=True,
        ).stdout
        # This repository explicitly forbids StyLua's default trailing commas.
        formatted = re.sub(r",(\s*\n\s*})", r"\1", formatted)
        if source != formatted:
            raise SystemExit(f"Lua formatting mismatch: {path}")
    run("zsh", "-n", str(DOTFILES / "zsh/conf.d/95-rex-restore.zsh"))
    run("rex", "--autostart=false", "config", "check", str(CONFIG / "init.lua"))
    run("lua", "rex/tests/picker_test.lua")
    for path in [CONFIG / "runtime.py", *sorted((CONFIG / "tests").glob("*.py"))]:
        compile(path.read_text(), str(path), "exec")
    temporary_root = os.environ.get("REX_TEST_TMPDIR", str(Path(tempfile.gettempdir()) / "opencode"))
    with tempfile.TemporaryDirectory(prefix="rx-types-", dir=temporary_root) as temporary:
        config = Path(temporary) / "tsconfig.json"
        config.write_text(json.dumps({
            "compilerOptions": {
                "target": "ES2022", "module": "ESNext", "moduleResolution": "Bundler",
                "strict": True, "noEmit": True, "skipLibCheck": True, "types": ["node"],
                "typeRoots": [str(dependencies / "@types")],
                "paths": {
                    "@opencode/plugin/tui": [str(dependencies / "@opencode/plugin/dist/tui/index.d.ts")],
                    "solid-js": [str(dependencies / "solid-js/types/index.d.ts")],
                },
            },
            "files": [str(DOTFILES / "opencode/plugins/rex-workspace/tui.ts")],
        }))
        run("tsc", "--project", str(config))
    run("bun", "test", "./rex/tests/identity_test.ts")
    run(sys.executable, "-m", "unittest", "discover", "-s", "rex/tests", "-p", "test_*.py", "-v")


if __name__ == "__main__":
    main()
