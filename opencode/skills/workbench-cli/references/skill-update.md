# workbench skill update

Check for and apply updates to installed skills.

## tl;dr

```bash
workbench skill update --check           # Show what's outdated (read-only)
workbench skill update                   # Update all installed skills
workbench skill update SKILL             # Update one skill, resolved by name
workbench skill update REPO SKILL        # Update one skill from a specific repo
workbench skill update --global          # Global scope only
```

## Options

| Option | Default | Description |
|---|---|---|
| `--check` | false | Show available updates without applying them |
| `--global` / `-g` | false | Operate on global scope only (`~/.apm/`) |
| `--local` / `-l` | false | Operate on local (project) scope only |
| `--yes` / `-y` | false | Skip the confirmation prompt (targeted `Update?` or bulk `Apply updates?`) and proceed. Useful in CI or scripting/agent-driven updates where no one is present to answer the prompt. |

`--global` and `--local` are mutually exclusive. When neither is passed, both scopes are active.
`--check` cannot be combined with `[REPO] SKILL`.

## Arguments

| Form | Arguments | Behaviour |
|---|---|---|
| Bulk | *(none)* | Updates all installed skills across the active scope(s) |
| Targeted, bare name | `SKILL` | Resolves `SKILL` against the active scope(s)' installed skills. Auto-selects the repo when exactly one installed repo provides it (across active scopes); prompts when more than one does; errors when none do. |
| Targeted, direct | `REPO SKILL` | Updates a single named skill from the given repository directly, no lookup |

## Repo forms

`REPO` follows the same resolution rules as `skill install` — see [skill-install.md#repo-forms](skill-install.md#repo-forms) for the full table, including the forms apm-cli accepts that workbench does not (yet) model (version pins, non-GitHub hosts, sub-paths, local paths — each rejected with a specific error).

| Input | Resolves to |
|---|---|
| `skills` | `xero-internal/skills` |
| `owner/repo` | `owner/repo` |
| `github.com/owner/repo` | `owner/repo` |
| `https://github.com/owner/repo` | `owner/repo` (with or without `.git` / a trailing slash) |
| `git@github.com:owner/repo.git` | `owner/repo` |
| `ssh://git@github.com/owner/repo.git` | `owner/repo` |

## Examples

Show what's outdated across both scopes:

```bash
workbench skill update --check
```

Show what's outdated in global scope only:

```bash
workbench skill update --check --global
```

Update everything across both scopes:

```bash
workbench skill update
```

Update all globally installed skills:

```bash
workbench skill update --global
```

Update one skill by name, resolved against installed skills in the active scope(s):

```bash
workbench skill update atlantis
```

Update one skill by bare repo name (resolves to `xero-internal/skills`):

```bash
workbench skill update skills atlantis
```

Update one skill from an explicit `owner/repo`:

```bash
workbench skill update xero-internal/skills atlantis
```

## What happens

### `--check` mode

1. For each active scope, runs `apm outdated` and prints its output directly to the terminal.
2. No installs, no file changes, no telemetry.

### Targeted mode (`SKILL` or `REPO SKILL`)

1. If `REPO` is given, it's resolved to `owner/repo` directly. If only `SKILL` is given, the active scope(s)' lock files are scanned for repos providing it — zero matches errors, one match is used automatically, more than one prompts with a numbered list. This prompt can't be skipped with `--yes` — nothing can guess which repo you meant — so a non-interactive run (CI, an agent) must resolve the ambiguity itself, e.g. by using `REPO SKILL` instead.
2. For each active scope, confirms the skill is installed (error if not found in any scope).
3. Prints a summary and asks to confirm. Pass `--yes` to skip this prompt.
4. For each scope that has the skill: runs `apm update` for that dep, then checks whether the lock file SHA changed — if so, fires a `skill_updated` telemetry event.
5. Prints `✓ Updated '<skill>' from '<repo>'`.

On decline (typed `n`), the command prints `Aborted.` and applies no updates — this is a clean,
expected outcome, not an error (see **Exit codes** below). Ctrl+C at this prompt, or at the repo
disambiguation prompt above, is treated differently: it's an abort, not an answer, and exits
non-zero like any other interrupt.

### Bulk mode (no arguments)

1. Shows outdated skills per scope (same output as `--check`).
2. Asks to confirm (`Apply updates?`). Pass `--yes` to skip this prompt. Skipped entirely — no
   prompt at all — if no scope has updates available.
3. Runs `apm update` across each active scope.
4. Fires a `skill_updated` telemetry event for each skill whose SHA changed.
5. Prints a summary of updated skills. If a scope fails, it is reported and the other scope is
   still attempted; the command exits non-zero once all scopes have run if any of them failed.

On decline (typed `n`), same as targeted mode: prints `Aborted.`, applies no updates, exits 0.
Ctrl+C at this prompt exits non-zero, same as targeted mode.

> **A second, apm-owned prompt may appear after you confirm.** apm-cli itself — invoked in-process to do the actual deployment — asks its own questions when relevant, independent of workbench's `Install?` prompt and not skipped by workbench's `--yes`. These are apm-cli's own manifest concepts (e.g. an MCP — Model Context Protocol — server entry a skill declares), not something workbench itself manages; workbench doesn't suppress or intercept them, so they can still surface. For example:
>
> - `Trust <package>?` when the skill declares an executable (an MCP server command, a script) that hasn't been approved yet, and
> - `Replace MCP server '<name>'?` when it declares an MCP server whose name collides with one already declared.
>
> Answer these interactively the same way as any other confirmation. apm-cli has its own handling for non-interactive contexts on prompts like these, and workbench doesn't currently handle/bypass them — so a non-interactive run can still hit one unexpectedly and fail.

## Scopes

| Scope | Lock file | Description |
|---|---|---|
| Global | `~/.apm/apm.lock.yaml` | Applies to skills installed with `--global`; available across all projects |
| Local | `apm.lock.yaml` in the current directory | Applies to skills installed for the current project |

## Exit codes

| Outcome | Exit code |
|---|---|
| `--check`, or skills updated (targeted or bulk) | 0 |
| Declined a confirmation prompt (typed `n`) | 0 |
| Ctrl+C at any prompt | non-zero |
| No input available to answer any prompt — when run non-interactively (e.g. CI, an agent) | non-zero |
| Genuine failure — skill not installed, targeted update fails, or (bulk mode) any scope fails | non-zero |

## Telemetry

Every instrumented command fires `command_run` on completion with an `outcome` property that
distinguishes situations sharing the same exit code:

| `outcome` | Meaning |
|---|---|
| `completed` | Ran successfully (including a no-op like "already up to date") |
| `declined` | User typed "no" at a confirmation prompt — exit 0. |
| `interrupted` | Ctrl+C anywhere — workbench's own confirm/selection prompts, an apm-cli confirm (e.g. "Trust `<package>`?"), or mid-operation with no prompt at all — exit 1 |
| `usage_error` | Bad arguments/options (Click's own `UsageError`) — not tracked as a failure |
| `errored` | A genuine failure; also fires `command_errored`. This includes "no input available" at a confirm/selection prompt (stdin closed with nothing to answer, and no `--yes`) — that's reported as a plain `ClickException`, tracked as a real error. |

Command-specific events for `skill update`:

| Scenario | Events fired |
|---|---|
| `--check` | None |
| SHA changed after update | 1 × `skill_updated` per skill |
| SHA unchanged (already up to date) | 0 |
| Confirmation declined | 0 |
| Update fails | 0 |

## Warnings

If a skill package's `skill_subset` shrinks after an update (a skill that was present is no longer listed), a warning is printed with a reinstall hint:

```
⚠ Warning: skill subset for 'xero-internal/skills' changed after update.
  Before: ['atlantis', 'terraform']
  After:  ['atlantis']
  'terraform' may need to be reinstalled: workbench skill install xero-internal/skills terraform
```

This is advisory only — the update is not rolled back.

## Errors

**No input available to confirm** — this specifically means stdin is closed or already at EOF when the prompt runs without `--yes` passed. workbench detects that immediately and reports an error rather than silently declining, so a script can't mistake "nothing was installed" for success:

```
Error: Cannot ask for confirmation: no input available.
  Re-run with --yes to skip the prompt, or run in an interactive terminal.
```

**Skill not installed (`REPO SKILL` form)** — targeted mode exits non-zero if the skill is not present in any active scope:

```
Error: 'atlantis' from 'xero-internal/skills' is not installed in the active scope(s).
  Run: workbench skill install xero-internal/skills atlantis
```

**Skill not installed (bare `SKILL` form)** — exits non-zero if no repo in the active scope(s) provides it:

```
Error: 'atlantis' is not installed in the active scope(s).
  Run: workbench skill list
```

**Ambiguous skill name** — when more than one installed repo across the active scope(s) provides `SKILL`, you're prompted to pick one:

```
Multiple installed repos found for 'atlantis':

  1. xero-internal/skills
  2. my-org/other-skills

Select a number:
```

There's no `--yes` equivalent for this prompt, so with stdin closed or already at EOF, it exits non-zero rather than guessing:

```
Error: Cannot ask which repository to use: no input available.
  Re-run naming the repository explicitly (REPO SKILL), or run in an interactive terminal.
```

**Update failed** — targeted mode exits non-zero with a friendly message. Bulk mode logs the failure per scope and continues to the next scope.

**Check failed** — when `--local` or `--global` is passed explicitly and that scope's check fails, the command exits non-zero. When both scopes are active (the default), a failure in one scope is silently skipped and the other scope is still checked; apm's own output (e.g. `No lockfile found`) explains why.

## Related

- Install a skill: [skill-install.md](skill-install.md)
- List installed skills: [skill-list.md](skill-list.md)
- Remove an installed skill: [skill-remove.md](skill-remove.md)
- Search for skills: [skill-search.md](skill-search.md)
