# workbench restore

Reconcile your skills and agent resources with what `apm.yml` declares — for the current repo by default, or globally with `--global`.

Teams declare which skills and agent resources a repo needs in a config file (`apm.yml`) at the repo root. `workbench restore` reads that file and reconciles your project's local setup to match it, so any developer who clones the repo can get a fully configured AI harness with a single command.

This is not only a first-time-setup command. Run it any time `apm.yml` changes — for example, after pulling a teammate's commit that adds or removes a skill or MCP server — to bring your local project back in sync: it installs anything newly declared, removes anything no longer declared, and updates the lockfile (`apm.lock.yaml`) to match.

By default this operates at **project scope** — the repo's `apm.yml`. Pass `--global` to reconcile **global scope** instead — `~/.apm/apm.yml` — so you can rebuild or re-sync your globally-installed artifacts, or drop ones you've since removed from that file. The two scopes are independent and never combined in one run.

## tl;dr

```
workbench restore [--target TARGET] [--global]
```

Run it from the directory `apm.yml` lives in, for project scope. Add `--global` to reconcile your global skills instead — no `apm.yml` file needed in the current directory at all.

## Options

| Option | Env var | Default | Description |
|---|---|---|---|
| `--target TARGET` / `-t` | — | repo's configured targets / auto-detect | AI harness to restore to (e.g. `claude`, `copilot`, `cursor`, `windsurf`). Comma-separate for multiple (`-t claude,cursor`). Use `-t all` to restore to every harness. |
| `--global` / `-g` | — | false | Reconcile `~/.apm/apm.yml` (global scope) instead of the current directory's `apm.yml` (project scope). |

## What happens

**Project scope (default):**

1. It looks for `apm.yml` in the **current directory only** — it does not search parent or child directories, so you must run it from the exact directory `apm.yml` lives in. This is deliberate: restore synchronises a specific, known `apm.yml`, so it should never have to guess which one you are targeting. The file declares the skills and agent resources your repo depends on.
2. Your project's local setup is reconciled against that declaration: anything newly declared (skills, MCP servers and more) is installed and deployed to your AI harness (e.g. Claude Code); anything no longer declared is removed. The lockfile (`apm.lock.yaml`) is updated to match.
3. Safe to run repeatedly, whether it's the first run after cloning or a re-sync after `apm.yml` changed. It reconciles to the currently configured set each time — no duplicate installs, no leftover resources from removed dependencies.

**Global scope (`--global/-g`):**

1. Always reads `~/.apm/apm.yml` regardless of your current directory.
2. Your globally-installed agent resources are reconciled against that declaration the same way — install what's missing, remove what's no longer declared, update the global lockfile.
3. Same idempotency guarantee as project scope: safe to run on a fresh machine (first install) or a machine that already has global skills (re-sync).

### Harness detection with `--global`

When `--global` is used with no `--target` and no AI harness is detected on your machine, workbench falls back to **Claude Code**, since it's the more widely adopted harness at Xero (same as `workbench skill install --global`). Pass `--target` explicitly to choose a different one.

### Keeping multiple harnesses in sync

If a repo is used with more than one AI harness, how targets get resolved matters:

- **Prefer declaring `targets:` in `apm.yml`** (e.g. `targets: [claude, cursor]`) over relying on `--target` or auto-detection. This is the single source of truth restore falls back to whenever `--target` is omitted, so it greatly reduces the chance of harnesses drifting out of sync with each other in the first place — and if something *does* go out of sync (e.g. someone previously ran a scoped restore), a plain `workbench restore` with no `--target` override is exactly what brings every declared harness back to a consistent state. Without it, restore can also outright refuse to run if no harness marker exists yet to auto-detect from, see **No harness could be resolved** under Errors below.
- **Be very mindful of restoring to a subset of your harnesses** (e.g. `--target claude` on a repo that's actually used with both `claude` and `cursor`). `apm.yml` only declares intent — it has no notion of which harness currently has what deployed — so it will never show you the resulting discrepancy. A harness left out of a scoped restore can silently fall behind with no visible signal anywhere in `apm.yml`.
- **If `apm.yml` doesn't declare `targets:`,** at least be explicit with `--target` rather than leaving it to auto-detection — and in most cases, name every harness your repo actually uses (or pass `-t all`), not a subset, so everything stays up to date across all harnesses and in sync with `apm.yml`. Be mindful that reaching for a genuinely narrower `--target` leaves the other harnesses unrestored until your next full run.

`xwb restore` with no --target override (or -t all) should help close the gap between harnesses — but until that happens, an orphaned skill can sit on disk under a harness with no signal in apm.yml that it's gone stale.

**Example `apm.yml`:**

```yaml
name: apm-project-name
version: 1.0.0
dependencies:
  apm:
  - git: xero-internal/skills
    skills:
    - xero-ptp-assessment
  mcp: []
targets:
- claude
```

## Behaviour

| Situation | Result |
|---|---|
| `apm.yml` exists in the current directory | Reconciles local setup to match — installs what's missing, removes what's no longer declared, updates lock file; exits 0 |
| `apm.yml` exists, but no harness is found in the current directory (no `--target`, no `targets:` in `apm.yml`, and auto-detect finds zero or 2+ conflicting harness markers) | Prints apm's detailed fix guidance; exits non-zero — **nothing is installed** |
| `apm.yml` doesn't exist in the current directory (regardless of whether a parent or child directory has one) | Prints an informational message; exits 0 (not an error) |
| `--global` and `~/.apm/apm.yml` exists | Reconciles global setup to match; exits 0 |
| `--global` and `~/.apm/apm.yml` doesn't exist | Prints an informational message; exits 0 (not an error) |

## Examples

Restore for the current repo:

```bash
workbench restore
```

Using the short alias:

```bash
xwb restore
```

Restore to a specific harness only:

```bash
xwb restore --target claude
```

Restore to every harness:

```bash
xwb restore -t all
```

Reconcile your global skills (no repo required):

```bash
xwb restore --global
```

Reconcile global skills for one harness only:

```bash
xwb restore -g -t claude
```

## Errors

**No harness could be resolved** — restore needs to know which harness(es) to deploy to, and found no signal: no `--target` was passed + `apm.yml` has no `targets:` field + either no harness marker (`.claude/`, `.cursor/`, etc.) exists yet in the directory or 2+ conflicting markers were found with nothing declared to disambiguate them. Most common on a truly first restore, before any harness has ever been used here — apm won't guess. It prints its own detailed fix guidance directly, followed by workbench's generic wrapper message:

```
[x] No harness detected

APM scanned for harness markers (...) but found none in this project.
```

Fix: declare `targets:` in `apm.yml` (recommended — see **Keeping multiple harnesses in sync** above, so this doesn't recur), or pass `--target` explicitly for this run.

**Could not reconcile** — the install step encountered an error. Check that your `apm.yml` or `~/.apm/apm.yml` is valid and that you have network access. Re-running after fixing the issue is safe.

```
Error: Could not reconcile your agent resources.
```
