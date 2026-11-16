"""Small OS adapters for the Rex Lua workspace tracker (stdlib only)."""

import fcntl
import json
import os
from pathlib import Path
import re
import sys
import uuid


def state_root():
    return Path(os.environ.get("XDG_STATE_HOME", str(Path.home() / ".local/state"))) / "rex-workspace"


def watch(endpoint, instance, script):
    """One watcher per server instance, with a lock released on any exit."""
    os.umask(0o077)
    root = state_root()
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    lock = os.open(root / f"watch-{instance}.lock", os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(lock)
        return
    os.set_inheritable(lock, True)
    log_path = root / "watcher.log"
    if log_path.exists() and log_path.stat().st_size > 1024 * 1024:
        log_path.replace(root / "watcher.previous.log")
    log = os.open(log_path, os.O_CREAT | os.O_APPEND | os.O_WRONLY, 0o600)
    os.dup2(log, 1)
    os.dup2(log, 2)
    os.close(log)
    for key in ("REX_SESSION", "REX_BLOCK", "REX_CLIENT"):
        os.environ.pop(key, None)
    os.execvp("rex", ["rex", "--autostart=false", "-S", endpoint, "do", "--all", script, f"instance={instance}"])


def claude_identity():
    """Claude exec-form SessionStart hook: stdin has the exact conversation ID."""
    try:
        block = os.environ.get("REX_BLOCK", "")
        if not re.fullmatch(r"block:[0-9a-fA-F-]{36}", block):
            return
        key = str(uuid.UUID(block.removeprefix("block:")))
        payload = json.loads(sys.stdin.read(16385))
        if not isinstance(payload, dict) or not isinstance(payload.get("session_id"), str):
            return
        session_id = str(uuid.UUID(payload["session_id"]))
        directory = state_root() / "identities"
        os.umask(0o077)
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        path = directory / f"{key}.json"
        temporary = directory / f"{key}.{os.getpid()}.tmp"
        temporary.write_text(json.dumps({"app": "claude", "pid": os.getppid(), "session_id": session_id}))
        temporary.replace(path)
    except (OSError, ValueError, TypeError, KeyError):
        # Never prevent Claude from starting because persistence is unavailable.
        return


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "watch":
        watch(*sys.argv[2:])
    elif sys.argv[1:] == ["claude"]:
        claude_identity()
    else:
        raise SystemExit("usage: runtime.py watch ENDPOINT INSTANCE SCRIPT | claude")
