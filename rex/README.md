# Rex workspace restoration

## Keyboard navigation and copy mode

Move between panes with **Ctrl+a, then h/j/k/l** (left/down/up/right).
To navigate terminal text and scrollback instead, press **Ctrl+a, then [**.
This enters Rex's native copy mode; the connected app must support
`pane.copy_mode.enter` (verified with macOS snapshot.2104).
The default **Cmd+Shift+C** entry shortcut remains available too.

Inside copy mode, Rex supplies these keys without additional Lua bindings:

| Key | Behavior |
| --- | --- |
| `h/j/k/l` or arrow keys | Move the copy cursor. |
| `w/b/e` | Move forward/backward by word, or to a word's end. |
| `0` / `$` | Move to the start/end of the line. |
| `g` / `G` | Move to the top/bottom of history. |
| `Ctrl+u` / `Ctrl+d` | Move up/down half a page. |
| `Ctrl+b` / `Ctrl+f` | Move up/down a full page. |
| `v` | Toggle character selection; move to extend it. |
| `V` (`Shift+v`) | Toggle whole-line selection; move to extend it. |
| `Ctrl+v` | Toggle rectangular selection. |
| `o` | Swap the cursor and selection anchor. |
| `y` or Enter | Yank the selection to the system clipboard and exit copy mode. |
| `/` / `?` | Search forward/backward from the copy cursor. |
| `n` / `N` | Repeat the search in the same/opposite direction. |
| Escape or `q` | Exit copy mode and restore the previous scroll position. |

For example: **Ctrl+a, [**, navigate with `k`, press `V`, extend with `k/j`,
then press `y` to copy the selected lines. These plain-letter keys only control
copy mode while it is active; normal shell/editor input is unchanged.
Copy mode operates on terminal output, not on the running editor's buffers.

After changing `init.lua`, run `rex config check && rex config reload`, or use
**Ctrl+a, then r** to reload. No server restart is needed.

Reference: [Rex macOS copy-mode actions and default keys](https://www.superlogical.com/rex/docs/reference/mac-actions.md#action-pane-copy-mode-enter).

## Moving panes between tabs

- **Ctrl+a, then b**: break the focused pane out into a new tab.
- **Ctrl+a, then m**: choose an existing destination tab for the focused pane.

These use Rex's native `pane.move_to_new_tab` and `pane.move_to_tab` actions.
Tmux calls tabs “windows”; these shortcuts do not create a separate macOS window.

## Native project picker

Press **Ctrl+a, then f** to search existing Rex sessions and immediate
subdirectories of `~/`, `~/personal` and `~/work`, including hidden directories.
Edit `rex/bookmarks.lua` to pin projects in both pickers. Bookmarks appear first
with a star, followed by running sessions and folders with their own icons.
Selecting a bookmark reuses a session in that directory or starts one there;
bookmarked paths don't also appear as ordinary directory rows.

Sessions use the focused terminal's current directory as the title
(falling back to another terminal, then the session label). Paths and session
labels distinguish projects with the same name. The picker does not rename sessions.

Enter switches to an existing session or creates a shell session in the selected
directory. Escape cancels. Directory rows already represented by a local session
are omitted; multiple existing sessions in the same directory remain selectable.
Directories are not scanned recursively. Paths are matched literally, not resolved
through symlinks. The native picker has no preview and is limited to 2,000 entries;
truncation and unreadable roots are reported in Rex's logs. Missing roots are skipped.

This uses `rex.ui.pick` (API revision 17+, available in preview.21), with no new
runtime dependencies. At least one local terminal must exist for directory listing;
without one, existing sessions are still listed. **Ctrl+a, then w** retains Rex's
standard session switcher. Run `rex config reload` after updating this config.
Implementation: `picker.lua`, loaded by `init.lua`.

**Ctrl+a, then uppercase L** toggles to the previous still-open session. The
picker and toggle record up to four local session visits, newest first, in
`$XDG_CACHE_HOME/rex/session-history.json` (default `~/.cache/rex/session-history.json`).
Repeat visits are kept unless the session is already first. Closed sessions are
skipped when toggling. The sidebar and native switcher do not update this history
on their own. This is implemented by `session_history.lua` using Rex actions and
Lua file I/O—no watcher or AppleScript.

## Workspace restoration

Rex preview.19 already saves sessions, tabs, splits, pane IDs and working
directories (`--restore=true` by default). It deliberately does **not** replay
terminal creation commands when restoring. These helpers reopen interactive apps
in the shells Rex restores, without sending keystrokes to a live terminal.

## Behavior

- Reopens **Neovim, Vim, lazyjj, lazygit, btop, htop and top** in their last
  observed working directories. Editor buffers, cursor positions, command-line
  arguments and unsaved edits are not restored.
- Reopens **OpenCode** using `--session <exact ID>` and **Claude Code** using
  `--resume <exact ID>` when the pane's identity hook has recorded that process.
  Different panes in the same project retain different conversation IDs.
- Tracks OpenCode's selected conversation when you switch sessions inside its
  TUI. A selection made after the last app-tracking tick is read at restore time.
- Opens the agent normally if its identity is missing, malformed or belongs to
  a different PID. It never uses `--continue`, guesses the latest conversation,
  submits prompts or changes permissions.
- Does not replay unknown commands, deployment scripts, shell pipelines or
  arbitrary arguments. The recognized-app table is in `workspace.lua`, with an
  independent execution allowlist in the zsh hook; extend both to add an app.

This setup targets the **local default Rex server on macOS and interactive zsh**.
Rex must restore panes as zsh shells, and `rex`, `python3`, `jq` and the apps to
reopen must be on the shell's `PATH`. No third-party Python packages are needed.
Rex's saved-session restoration must remain enabled.

## Components and startup

| File | Responsibility |
| --- | --- |
| `workspace.lua` | Inspect apps and produce validated restart plans. |
| `watch.lua` | Run an app snapshot every two seconds using `rex do --all`. |
| `runtime.py` | Hold an OS lock for one watcher per server instance; record Claude identities. |
| `restore.lua` | Entrypoint for startup, tracking and manual snapshots. |
| `../zsh/conf.d/95-rex-restore.zsh` | One-shot startup hook, before the first prompt; execute restart argv directly. |
| `../opencode/plugins/rex-workspace/tui.ts` | Record the active OpenCode conversation locally in each TUI. |

The zsh hook obtains a restart plan and ensures a tracker is running. It removes
itself before executing an app, so returning to the prompt does not reopen it.
Plans from the current server instance are never restored. An older-instance
plan is consumed before launching, preventing repeated startup attempts.

The restoration automation does not change `init.lua` or its keybindings. It uses
separate `rex do` scripts because config-load Lua cannot run event loops/timers.

### Installation

Keep `~/.config/rex` linked to this directory. Link the zsh hook into the existing
`~/.config/zsh/conf.d/` directory, which the current `.zshrc` sources, and the
OpenCode plugin directory into `~/.config/opencode/plugins/rex-workspace`.
Do not replace an existing target when installing links.

Add this entry to Claude's existing `hooks.SessionStart` list in
`~/.claude/settings.json`, preserving all other hooks. Use your actual absolute
XDG configuration path in `args` (exec-form arguments do not expand `~`):

```json
{
  "hooks": [
    {
      "type": "command",
      "command": "python3",
      "args": ["/absolute/path/to/.config/rex/runtime.py", "claude"],
      "timeout": 5
    }
  ]
}
```

Start tracking an already-running Rex server, without restarting it:

```sh
rex --autostart=false do ~/.config/rex/restore.lua mode=start
```

Use `opencode reload` to load the new TUI plugin in an existing OpenCode window.
The Claude hook applies when a conversation next starts or resumes. Neither
operation requires restarting the Rex server.

## State and limits

Runtime metadata lives under `$XDG_STATE_HOME/rex-workspace`, defaulting to
`~/.local/state/rex-workspace`. App and identity subdirectories are private.
Only app names, directories, pane/server/process IDs and conversation IDs are
saved, not transcripts, prompts, arbitrary argv or credentials. `watcher.log`
contains tracker diagnostics and rotates on tracker startup after 1 MiB.

App detection polls every **two seconds**. A launch or normal exit immediately
before a crash may not be observed; graceful restart tests cover the last
recorded state. Abrupt crashes additionally depend on Rex's latest native layout
checkpoint. Closing a pane/session intentionally is not an undo operation.
Metadata for closed panes and past server-instance lock files is retained; unique
pane IDs prevent reuse, but the state directory may be cleared manually while
the tracker/server is stopped if you no longer want those records.

No live process memory is preserved. If an agent conversation was deleted or
cannot be resumed, the agent handles that error; the helper does not silently
switch to another conversation. Missing apps/directories produce a warning and
leave a shell rather than retrying on every prompt.

Set `REX_WORKSPACE_DISABLE=1` **before the shell starts** to skip restoration and
tracker startup from that shell. This does not stop an existing tracker. To
disable automatic restoration permanently, remove the zsh hook's config link.

## Verification

Tests create separate Rex servers with their own sockets/config/state and never
restart the live server. Neovim/lazyjj tests use the real apps; agent relaunch
tests use small compiled fixtures, so no AI requests are made. Identity tests use
real Solid reactivity at the TUI-plugin boundary. Prerequisites: the runtime tools
above, `jj`, a C compiler, Bun, TypeScript and StyLua.

Install matching SDK types into a **temporary development directory**, not the
dotfiles configuration, with lifecycle scripts disabled:

```sh
mkdir -p "${TMPDIR:-/tmp}/opencode"
dev_dir=$(mktemp -d "${TMPDIR:-/tmp}/opencode/rex-types.XXXXXX")
npm install --prefix "$dev_dir" --ignore-scripts --legacy-peer-deps --no-audit --no-fund \
  @opencode/plugin@2.2.5 @types/node@22.19.1 solid-js@1.9.9
REX_TEST_NODE_MODULES="$dev_dir/node_modules" python3 rex/tests/check.py
```

Run the last command from the dotfiles root. The check runner validates Lua 5.1
syntax/style (honoring the repository's no-trailing-commas rule), zsh syntax,
Python syntax, the existing Rex config, the TUI plugin against the actual V2 SDK
types, and both test suites. `REX_TEST_TMPDIR` can select an existing scratch
directory for test artifacts.

## References

- [Rex Lua scripts and timers](https://www.superlogical.com/rex/docs/automate/lua-scripts.md)
- [Rex config execution model](https://www.superlogical.com/rex/docs/customize/config.md#execution-model)
- [Rex Lua API](https://www.superlogical.com/rex/docs/reference/lua.md)
- [Rex server restoration flags](https://www.superlogical.com/rex/docs/reference/cli.md#rex-server-run)
- [OpenCode V2 TUI plugins](https://opencode.ai/v2/docs/build/plugins/cli)
- [OpenCode local plugin discovery](https://opencode.ai/v2/docs/cli/plugins)
- [Claude SessionStart hooks](https://code.claude.com/docs/en/hooks#sessionstart)
- Installed `opencode --help` and `claude --help` for the verified resume flags.
