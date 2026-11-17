# Rex Workspace Restore Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Automatically reopen interactive apps in Rex's restored panes, retaining individual OpenCode and Claude conversation IDs where available.

**Architecture:** Rex owns session, tab, split, pane-ID and directory persistence. A background `rex do` Lua script records recognized foreground apps; a one-shot zsh startup hook restores them before the first prompt, without typing commands into a live terminal. An OpenCode TUI plugin and Claude SessionStart hook record conversation IDs tied to their TUI process IDs.

**Tech Stack:** Rex preview.19 / Lua 5.1, zsh, Python standard library (locking and Claude hook), OpenCode V2 TUI plugin / TypeScript, jq.

**Spec:** Approved behavior and test boundaries in this conversation: reopen apps, no exact editor view required; keep agent identities separate for multiple panes in one project. Native execution and both verification boundaries approved via the verification-scope question.

## Global Constraints

- Do not restart or interrupt the live Rex server or its apps.
- Preserve existing keybindings, Neovim configuration, history files and unrelated working-copy changes.
- Reopen only recognized interactive apps; never replay arbitrary commands, prompts, permissions or command-line secrets.
- Never fall back to `--continue`; agent IDs belong to individual pane/process pairs.
- Use 2-space Lua indentation, snake_case names and no trailing commas.
- Put configuration in the Stow-managed XDG configuration tree; private runtime state goes under `$XDG_STATE_HOME/rex-workspace` or `~/.local/state/rex-workspace`.
- Commit only this task's files using the repository's Jujutsu workflow; do not move bookmarks or publish.

## Review Focus

- Two agent panes in the same project must retain different IDs; a PID mismatch must not reuse stale identity.
- A normal app exit must clear its restart record, while a server restart must preserve unclaimed records.
- New shells on the same server must not reopen an app; a restarted pane must restore at most once per server instance.
- Unknown processes, invalid IDs, malformed state, missing executables and unavailable servers must fail closed.
- Spaces and shell metacharacters in directories must be treated as data, never executed; live-terminal input injection is forbidden.

---

### Task 1: Lua app tracking and startup restoration

**Files:** Create `rex/workspace.lua`, `rex/watch.lua`, `rex/restore.lua`, `rex/runtime.py`, `zsh/conf.d/95-rex-restore.zsh`, `rex/tests/workspace_test.lua`, `rex/tests/test_restart.py`.

**Interfaces:** `workspace.snapshot(status)` records allowed foreground apps through Rex APIs. `workspace.restore(status, session_id, block_id)` returns `{ command = string[], cwd = string }` or an empty result, consumes only an older-instance record and never sends terminal input. `runtime.py watch ENDPOINT INSTANCE SCRIPT` uses an advisory lock and execs `rex --autostart=false ... do --all SCRIPT` with a private log.

- [x] Write and run failing Lua public-boundary tests for allowlisting, normal exits, older-instance preservation, one-time restore, invalid state and directory handling.
- [x] Implement the Lua tracker, one-shot restore entrypoint and locked background watcher launcher.
- [x] Add the zsh startup hook, parsing structured JSON into an argv array; execute only a validated app in a validated directory, before the first prompt.
- [x] Run Lua tests, Python compilation, `zsh -n`, StyLua checks and `rex config check`.
- [x] Run a repeatable isolated-server restart test with actual Neovim/lazyjj and compare pane IDs, layouts, working directories and processes. Send SIGTERM to the test's owned subprocess and reap it directly: `rex server stop` otherwise waits for its zombie child under the Python test parent.

### Task 2: Per-pane AI identities

**Files:** Create `opencode/plugins/rex-workspace/tui.ts`, `rex/tests/identity_test.ts`, `rex/tests/test_runtime.py`; extend `rex/runtime.py` and Lua boundary tests; add only a SessionStart hook to the existing external `~/.claude/settings.json`.

**Interfaces:** TUI plugin and Claude hook atomically write `{ app, pid, session_id }` under `identities/<block UUID>.json`. Lua accepts an identity only when both app and foreground PID match. Resume argv is exactly `opencode --session ID` or `claude --resume ID`; missing identity opens the app without selecting an arbitrary conversation.

- [x] Write and run a failing identity-boundary test for two panes, a session switch and stale PID rejection.
- [x] Implement the OpenCode TUI plugin using documented router/session access and lifecycle cleanup; implement the non-blocking Claude identity hook, preserving all other settings.
- [x] Run identity tests, targeted TypeScript typechecking against installed V2 plugin types, Lua tests and Python hook tests.

### Task 3: Activation, documentation, review and commit

**Files:** Create `rex/README.md`; update this plan's completion boxes.

- [x] Document supported apps, prerequisites, automatic startup, polling window, agent behavior and failure limitations, citing official Rex/OpenCode references.
- [x] Start only the tracker against the existing server; verify its current-pane record without restoring or interrupting anything.
- [x] Run the complete task test suite and syntax/format/config checks; inspect the full diff and verify unrelated changes remain intact.
- [x] Invoke `code-review` and address actionable findings; rerun affected checks and recall history before completion.
- [x] Commit task-owned paths with a conventional message, leaving the pre-existing `rex/init.lua` change untouched. Report activation and remaining limitations honestly.

## Execution ledger

- Ruling: use the existing Jujutsu working change and commit only task-owned paths, as requested, rather than create a separate Git worktree. The repository has an internal Git store and no working-tree `.git`; the home directory's Git repository is unrelated. Cost: isolation relies on explicit path-scoped commits; the pre-existing `rex/init.lua` addition stays uncommitted.
- Ruling: exercise Lua through the real `rex do` boundary in Python integration tests rather than add a standalone mocked `workspace_test.lua`. This tests actual Rex APIs, file persistence, layouts, zsh startup and OS process identities. Cost: those tests require the local Rex/tools instead of running with plain Lua alone.
- Task 1: the restart test failed with native restoration (apps became shells), then passed with the helper. Normal app exit and replacement by an untracked command each had failing tests before fixes. Background tracking of apps typed inside a shell and one watcher per server instance are covered.
- Task 2: identity plugin tests failed before the plugin existed, then passed with real Solid reactivity and a stubbed host router/slot. Claude hook tests failed before its adapter existed, then passed. The two-pane test caught a late conversation switch restoring the earlier ID; reading the identity at restore time fixed it.
- Activation: installed new XDG symlinks, added exactly one external Claude SessionStart hook (all other settings compared equal to backup), started only the tracker, and ran `opencode reload`. The active OpenCode identity and Rex foreground record both report PID 17932. Rex server PID 33971 and instance `2c147a06-6315-4cab-8fbf-4dd4db4137b2` remained unchanged.
- Review: independent standards and spec reviewers found no hard documented-standard violations. Two substantive recovery issues were reproduced and fixed: failed bootstrap consumed a pending plan, and concurrent snapshots shared a temporary filename. Both regression tests went RED→GREEN; bootstrap now precedes consumption, and snapshots use writer-PID-specific temporary files.
- Ruling: retain the second execution allowlist as defense at the shell boundary rather than remove validation for deduplication. Cost: adding another app requires updating both lists, now documented.
- Ruling: keep agent identity metadata across exits; deleting it during shutdown could prevent resumption. Normal app exits clear their restart records and app/PID matching rejects unrelated identities. Cost: old identity metadata is retained until manually cleared.
- Ruling: OpenCode's producer/PID match is verified live. Claude uses documented exec-form arguments (no intermediate shell), and the actual adapter's parent PID is tested, but a real Claude conversation was not started merely for validation. Cost: Claude remains configured rather than live-conversation verified.
- Deferred minors: duplicated ID-validation shapes, the formatting check's narrow trailing-comma normalization heuristic, and the extra jq parsing are maintainability limitations, not observed runtime failures. A concurrent delete can abort one snapshot tick and retry on the next timer tick. Broader refactoring/test-style nits were kept out of this behavioral change.
- Review note: possible transient foreground changes were considered; a real Neovim `:!sleep 600` probe did not reproduce the proposed foreground-process change. The supported behavior remains the documented last observed app, with a two-second polling window.
- Final verification: `REX_TEST_NODE_MODULES=<temporary SDK node_modules> python3 rex/tests/check.py` passed all checks: 13 Python/Rex integration-hook tests, 2 TUI identity tests, strict TypeScript checking against `@opencode/plugin@2.2.5`, Lua 5.1 format/syntax, zsh/Python syntax and the original 64-binding Rex config. Additional malformed-Claude-input and missing-PID regressions were reproduced and fixed before this run.
- Commit: `0f8902e6 feat(rex): restore apps and per-pane agent conversations`; only task-owned implementation/test paths were selected. Documentation is committed separately. No bookmarks were moved and nothing was pushed.
