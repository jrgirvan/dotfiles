# workbench harness upgrade

Upgrade an existing project's Xero plugin to the latest release. Run from the **root of your
project**, then commit any changed files so your team picks up the new version.

If an install done between soft launch and GA is upgraded to post-GA, **every teammate** must 
run `workbench harness upgrade` in the project after pulling the upgraded repo
**before opening Claude for the first time**. Otherwise, Claude may create unexpected 
local changes that need to be reverted.

## tl;dr

```bash
workbench harness upgrade
```

Requires an `aidlc/` directory and Claude Code (`claude`) on `PATH`. If Xero Harness isn't
installed yet, run `workbench harness init` instead.

## What happens

1. Resolves the latest `X.Y.Z` release tag of `xero-harness`.
   Refuses to downgrade a project whose composed plugin version is newer than that release,
   changing nothing.
2. Syncs the machine's `aidlc` binary to the version this workbench pins, installing or replacing
   it if needed. Uses the same binary and `PATH` handling as
   [`harness init`](harness-init.md).
3. Registers and refreshes the marketplace, pinning the selected source in
   `.claude/settings.json`, then installs and updates the project-scoped Claude Code plugin.
   This also works for a teammate who hasn't installed the marketplace or plugin yet.
4. Runs `aidlc engine plugin sync` to refresh the project's generated harness files.

Leaves aidlc config, MCP config, and other Claude settings unchanged. Assumes the project already
enables the plugin; it does not rerun `harness init`.

## Examples

```bash
xwb harness upgrade
```
