# workbench harness init

Install Xero Harness (Xero's AI-driven development lifecycle) for the current project.

Run this from the **root of your project**. Xero Harness now ships as a standalone `aidlc` binary
(installed once, machine-wide) plus a Claude Code plugin distributed through a Claude plugin
marketplace — this command drives both, and applies Xero's own configuration on top.

`init` just installs Xero Harness into the current directory. If your component spans several repos,
follow the hub repo pattern. See: [`references/harness-repos.md`](harness-repos.md).

## tl;dr

```bash
workbench harness init [--force] [--yes] [--xero-plugin-path PATH | --xero-plugin-ref REF]
```

## Options

| Option | Default | Description |
|---|---|---|
| `--force` | false | Skip the already-installed and settings-collision checks. Safe: the underlying Xero Harness install refuses to overwrite files that already exist. |
| `--yes` / `-y` | false | Skip the `Install Xero Harness?` confirmation prompt. |
| `--xero-plugin-path PATH` | unset | Install the Xero plugin from a local `xero-harness` checkout. Mutually exclusive with `--xero-plugin-ref`. |
| `--xero-plugin-ref REF` | unset | Install the Xero plugin from this branch or tag of `xero-harness` on GitHub instead of the latest release. Mutually exclusive with `--xero-plugin-path`. |

`CLAUDE_CODE_ENABLE_TODO_TOOLS=1` works around a Claude Code bug. Claude Code 2.1.307 only offers
its task tools (`TaskCreate`/`TaskUpdate`) for a hard-coded list of older models, so newer models
such as Opus 5.5 and Sonnet 5.5 don't get them, and the Xero Harness Code Generation progress
list needs them. Remove the variable once Claude Code fixes the list.

`--xero-plugin-path`/`--xero-plugin-ref` are developer-only: hidden from `--help` unless
`WORKBENCH_DEV_MODE_ENABLED=1` is set, but both work either way.

## What happens

1. Refuses if a directory named `aidlc/` already exists in the current directory — Xero Harness is
   already installed here. Bypass with `--force`.
2. Checks for files Xero Harness's own installer would collide with: `.claude/settings.json` and
   `.claude/CLAUDE.md`. If either already exists, you're told to move it to its `.local`
   counterpart (or, if that counterpart already exists too, to merge into it instead) and
   re-run. Bypass with `--force`.
3. Validates Claude Code (`claude`) is on `PATH`. (Nothing else is checked — `bash`/`curl` on
   macOS/Linux and PowerShell on Windows ship with their OS.)
4. Asks `Install Xero Harness?` (skippable with `--yes`). Declining stops here, with nothing
   installed or changed. On yes it brings the `aidlc` binary to the version this workbench pins:
   - It checks the binary by running `aidlc --version` — not just whether something named `aidlc`
     is on `PATH`, since a broken or half-installed binary would still resolve there. If nothing
     runs from `PATH`, it also looks in aidlc's default install directory (`~/.local/bin`,
     or `%LOCALAPPDATA%\aidlc\bin` on Windows), so an `aidlc` that is installed but not on
     `PATH` isn't reinstalled.
   - **Missing, or a different version:** it downloads the pinned version from Artifactory, checks its
     SHA-256 against the pinned `checksums.txt` (a mismatch installs nothing), installs it, then runs `aidlc --version` again to confirm the new binary works (which also
     warms it up). Init never carries on with a different version: a failed install stops it. If
     the new binary's folder wasn't on `PATH`, you're told to restart your terminal.
   - **Already the pinned version:** nothing is installed.
   - **Not on `PATH`:** this applies both to an aidlc installed during this run and to one that was
     already installed. If the folder is already saved on your `PATH`, nothing is edited and you're
     told to quit and reopen your terminal app or IDE (a new tab inside one that's already open is
     not enough). Otherwise, in a terminal, init asks `Add <folder> to your PATH now (this edits
     ~/.zshrc)?`. `--yes` does not answer this question. On yes it saves the folder (one
     `# BEGIN WORKBENCH:PATH` block in `~/.zshrc`, or the user `PATH` in the Windows
     registry, leaving existing entries as they are) and carries on. If you say no, there's no
     terminal, or there's no `~/.zshrc` to edit, nothing is edited: a fresh install still
     counts as done and prints the steps. For an aidlc that was already installed, init in a
     terminal stops and prints them. With no terminal (CI or a script), it prints them as a
     warning, puts the folder on `PATH` for that run only, and goes on with the rest of the
     setup.
5. Runs `aidlc config` and `aidlc config models` to set up the Claude harness with Xero's
   default model preset.
6. Rewrites `.claude/settings.json` with Xero's `env` variables (including
   `CLAUDE_CODE_ENABLE_TODO_TOOLS=1`), the company announcement, and the enabled plugin. Then
   registers the Xero Harness plugin marketplace with `claude plugin marketplace add --scope
   project`, pinned to the latest `X.Y.Z` release tag of `xero-harness` (or to
   `--xero-plugin-path` / `--xero-plugin-ref` if given). The plugin only moves to a newer
   release when someone runs `workbench harness upgrade` and commits the result.
7. Installs and syncs the Xero Harness plugin (`claude plugin install`, `aidlc engine plugin
   sync`) — both safe to re-run.
8. **Temporary workaround (SOF-1130):** copies the plugin's bundled `xui-prototyping` skill from
   the Claude plugin cache into `.claude/skills/`, since we don't have a published skill for
   mockups yet. Best-effort — if the cached plugin can't be found, this prints a warning and the
   rest of the install still completes.
9. Adds the bundled `xui` MCP server (local stdio via `npx`) and `kora` MCP server (local stdio
   via `uvx`, needs uv and the VPN) to `.mcp.json`, creating the file if needed and keeping any
   other servers already in it. An existing `kora` entry is left unchanged.
10. Adds `aidlc/spaces/*/intents/audit/` to `.gitignore`, after any block AI-DLC manages itself,
    so the space-level audit log isn't committed. `aidlc config` normally creates `.gitignore`
    first, so in practice git is asked whether the folder is already ignored (by this or any
    other rule). If so, nothing is written or printed. If not, the rule is appended, existing
    content kept, and it prints `Updated .gitignore with <rule>`. If git can't answer (not a git
    repo, git missing), it leaves `.gitignore` unchanged and prints a `⚠` warning. If `.gitignore` is missing, it
    is added with just that rule and prints `Added .gitignore with <rule>`. Per-intent audit
    folders (`aidlc/spaces/<space>/intents/<intent>/audit/`) stay tracked because the AI-DLC
    engine relies on them.
11. Installs Xero's project skills into this project, never globally: currently the endorsed
    `xero-ptp-assessment` skill from `xero-internal/skills` and the `papercuts` skill from
    `xero-internal/papercuts`, and the `building-and-deploying`, `cloud-provisioning`,
    `source-control`, `system-design` and `troubleshooting` skills from
    `xero-internal/skills-cloud-engineering`. Each is recorded in `apm.yml` and
    deployed to `.claude/skills/`. A skill that's already installed is updated instead. Runs
    last, so only once everything above has succeeded. Best-effort — if a skill can't be
    installed or updated (e.g. offline, no VPN), this prints a warning with the
    `workbench skill install`/`update` command to retry, and the install still completes.
    APM's own output is hidden unless a skill fails, so its notices (e.g. "dependency
    unpinned") don't show. Workbench follows the repo's default branch on purpose, and
    `apm.lock.yaml` pins the exact commit.

    - **Commit `apm.yml` and `apm.lock.yaml`** (and keep `apm_modules/` gitignored, which APM
      does for you). Teammates then get the same skills at the same commit with
      `workbench restore`.
    - **Already copied the skill in by hand?** If `.claude/skills/<skill>/` exists but wasn't
      installed by workbench, an identical copy is adopted. A different one is left
      untouched and you get a warning: delete the folder and run the printed
      `workbench skill install` command to replace it with the marketplace version.

12. Prints a welcome message: run `aidlc doctor` to check your setup, then open Claude Code and
    run `/xero-express "<describe what to build>"` to get started.

## Examples

Install Xero Harness for the current repo:

```bash
xwb harness init
```

Skip the confirmation prompt (e.g. in a script):

```bash
xwb harness init --yes
```

Reinstall over an existing `aidlc/` directory:

```bash
xwb harness init --force
```

Install the Xero plugin from a local checkout instead of the latest release on GitHub:

```bash
xwb harness init --xero-plugin-path ~/repos/xero-harness
```

Install the Xero plugin from a branch that's already been pushed:

```bash
xwb harness init --xero-plugin-ref SOF-1136-my-branch
```

## Testing a Xero plugin branch/PR

The Xero plugin is normally pulled from the latest release tag of `xero-harness`. To test an
in-progress branch or PR against a real Xero Harness install without merging it, use one of:

- **`--xero-plugin-path`** — a local checkout.
- **`--xero-plugin-ref`** — a branch or tag name, resolved straight from GitHub.

They're mutually exclusive — pass at most one.

0. Both are developer-only flags, so they're hidden from `xwb harness init --help` by default. Set
   `WORKBENCH_DEV_MODE_ENABLED=1` (e.g. in your shell profile) to see them there — either
   flag works whether or not it's shown in `--help`.
1. **Local path:** check out the branch in your `xero-harness` clone and run `./build.sh`
   there to rebuild `dist/claude/` from your changes, then run `xwb harness init --xero-plugin-path
   /path/to/your/xero-harness` in the project you want to test against. This registers
   the plugin marketplace with a local `directory` source instead of the `github` one, pointing at
   your checkout's root (the same directory that contains `.claude-plugin/marketplace.json`).
   **Branch ref:** push the branch, then run `xwb harness init --xero-plugin-ref <branch-name>` —
   this registers the marketplace with a `github` source pinned to that `ref` instead of the
   latest release.
2. After making further changes, re-run `./build.sh` (for a local path) or push again (for a
   ref), then `claude plugin update aidlc-xero@xero-aidlc` and `aidlc engine plugin sync` to pick them up.

## Errors

**Already installed:**

```
Error: Xero Harness is already installed here (found 'aidlc/').
  Re-run with --force to proceed anyway.
```

**Settings collision** — one or both of these blocks, depending on what's on disk:

```
Error: 'settings.json' already exists in '/path/to/.claude'.
  Move it to 'settings.local.json', then delete 'settings.json', and re-run.
```

**Claude Code missing:**

```
Error: Claude Code is required and was not found on PATH.
  Install it: https://docs.claude.com/en/docs/claude-code/setup
```

## workbench harness sync

```
xwb harness sync [--force]
```

Installs the Xero Harness binary (`aidlc`) if it's missing, or replaces it if its version differs
from the one this workbench pins. It works from anywhere (it changes the binary on the machine, not
a project). It prints `Xero Harness X is already installed.` when nothing needed doing, and it uses
the same install steps as `harness init`, including the terminal-restart note.

It asks nothing about the install itself. The one question it can ask, in a terminal, is the
`PATH` one described under `harness init` above, when aidlc is installed but your terminal can't
find it. With no terminal it prints the steps as a warning, finishes the sync and exits 0, so it
never waits on input. aidlc's folder is on `PATH` for that run only, so new terminals still need
the steps.

- **`--force`:** skips every check and goes straight to the install step, reinstalling aidlc
  even if it looks healthy. Use it when the checks are the problem: for example when
  `aidlc --version` doesn't answer in time (a normal `sync` refuses to replace a binary it
  can't check). The new binary is still verified afterwards.

If a different aidlc comes before the install folder on your `PATH`, `sync` still installs the
pinned version, then warns you and says to uninstall the other one. Running it again doesn't download anything while the install folder already has the pinned
version.

The installers (`install.sh` and `install.ps1`) and `harness init` run this same sync, so a fresh
workbench install also installs the aidlc version it pins. If that step fails the installer still
finishes and tells you to run `xwb harness sync`.

## workbench doctor --only aidlc

```
xwb doctor --only aidlc
```

Prints a notice when aidlc is missing, isn't on your `PATH`, is a different version from the one this
workbench pins, or doesn't answer in time, and prints nothing when all is well. When the pinned
version is already installed behind another aidlc that comes first on your `PATH`, it names the
other aidlc instead, and when you have two copies it says so. It only looks: it never asks and never
installs or edits anything about aidlc, it makes no network lookup at all, and it always
exits 0. When aidlc is found but can't be started, it prints `Could not run aidlc: <reason>`. With `--json` it prints the same JSON object as `xwb doctor --json`, with only the AIDLC
component and `last_aidlc_check` null. `xwb upgrade` is what fixes what it reports, by running
`harness sync` after it upgrades workbench. The Homebrew formula runs it to show its notice after
`brew install` and `brew upgrade`.
