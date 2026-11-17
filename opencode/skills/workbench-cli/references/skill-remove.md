# workbench skill remove

Remove an installed skill from the current project or from your global harness directory.

## tl;dr

```bash
workbench skill remove SKILL               # Remove by name — resolved against installed skills
workbench skill remove REPO SKILL          # Remove from current project
workbench skill remove --global REPO SKILL # Remove from global scope
```

## Arguments

| Form | Arguments | Behaviour |
|---|---|---|
| Bare name | `SKILL` | Resolves `SKILL` against the active scope's installed skills. Auto-selects the repo when exactly one installed repo provides it; prompts when more than one does; errors when none do. |
| Direct | `REPO SKILL` | Removes `SKILL` from the given repository directly, no lookup. |

| Argument | Description |
|---|---|
| `REPO` | Repository the skill was installed from — see **Repo forms** below for accepted spellings |
| `SKILL` | Name of the skill to remove |

## Options

| Option | Env var | Default | Description |
|---|---|---|---|
| `--org ORG` | `WORKBENCH_ORG` | `xero-internal` | GitHub org used when `REPO` is a bare repo name |
| `--global` / `-g` | — | false | Remove from the harness's user-level directory (`~/.claude/skills/`, etc.) instead of the current project |
| `--yes` / `-y` | — | false | Skip the `Remove?` confirmation prompt and proceed. Useful in CI or scripting/agent-driven removals where no one is present to answer the prompt. |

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

Remove a skill by name, resolved against installed skills in the active scope:

```bash
workbench skill remove atlantis
```

Remove a skill from the current project:

```bash
workbench skill remove skills atlantis
```

Remove using an explicit `owner/repo`:

```bash
workbench skill remove xero-internal/skills atlantis
```

Remove from a non-default org (bare repo name resolved to `my-org/skills`):

```bash
workbench skill remove --org my-org skills atlantis
```

Remove a globally installed skill from a non-default org:

```bash
workbench skill remove --global --org my-org skills atlantis
```

Override org via env var:

```bash
WORKBENCH_ORG=my-org workbench skill remove skills atlantis
```

Remove a globally installed skill:

```bash
workbench skill remove --global skills atlantis
```

## What happens

### Bare `SKILL` form

1. The active scope's lock file is scanned for repos providing `SKILL`.
2. Zero matches → the command exits with an error pointing at `workbench skill list`.
3. One match → that repo is used automatically.
4. More than one match → a numbered list of the matching repos is shown and you're asked to pick one. This prompt can't be skipped with `--yes` — nothing can guess which repo you meant — so a non-interactive run (CI, an agent) must resolve the ambiguity itself, e.g. by using the `REPO SKILL` form instead.
5. Continues as below with the resolved `REPO`.

### `REPO SKILL` form

1. `REPO` is normalised to `owner/repo`.
2. The skill is looked up in the active scope's lock file. The command exits with an error if it is not found.
3. A summary (skill name, repository, scope) is printed and you are asked to confirm. Pass `--yes` to skip this prompt.
4. On confirmation:
   - workbench edits `apm.yml` directly, removing only `SKILL` from its repository entry's `skills:` list (comment-preserving). If that was the last skill from the repository, the whole entry is dropped.
   - workbench reconciles the scope against the updated `apm.yml` — the same mechanism `workbench restore` uses — which redeploys anything still declared and cleans up files for anything no longer declared, so only the target skill's files are removed.
   - If reconciliation fails, the `apm.yml` edit is rolled back to its exact original content before the error is raised — `apm.yml` and disk never end up inconsistent (see [Errors](#errors)).
   - workbench verifies the skill directory no longer exists on disk.
5. On decline (typed `n`), the command prints `Aborted.` and makes no changes — this is a clean, expected outcome, not an error (see **Exit codes** below). Ctrl+C at this prompt, or at the bare-`SKILL`-form disambiguation prompt above, is treated differently: it's an abort, not an answer, and exits non-zero like any other interrupt.

> **A second, apm-owned prompt may appear after you confirm.** apm-cli itself — invoked in-process to do the actual deployment — asks its own questions when relevant, independent of workbench's `Install?` prompt and not skipped by workbench's `--yes`. These are apm-cli's own manifest concepts (e.g. an MCP — Model Context Protocol — server entry a skill declares), not something workbench itself manages; workbench doesn't suppress or intercept them, so they can still surface. For example:
>
> - `Trust <package>?` when the skill declares an executable (an MCP server command, a script) that hasn't been approved yet, and
> - `Replace MCP server '<name>'?` when it declares an MCP server whose name collides with one already declared.
>
> Answer these interactively the same way as any other confirmation. apm-cli has its own handling for non-interactive contexts on prompts like these, and workbench doesn't currently handle/bypass them — so a non-interactive run can still hit one unexpectedly and fail.

## Exit codes

| Outcome | Exit code |
|---|---|
| Skill removed | 0 |
| Declined the `Remove?` prompt (typed `n`) | 0 |
| Ctrl+C at any prompt | non-zero |
| No input available to answer any prompt — when run non-interactively (e.g. CI, an agent) | non-zero |
| Genuine failure (skill not installed, reconciliation failed, etc.) | non-zero |

## Multi-skill repositories

Because removal edits `apm.yml` at the skill level — not the repository level — removing one skill from a repository that provides several never touches its siblings. Only the target skill is dropped from the `skills:` list; the repository's whole entry is only removed once that list is empty. No manual steps are needed.

## Telemetry

`command_run`'s `outcome` property records `"declined"` for a *typed* decline — never for
Ctrl+C, which is always `"interrupted"` instead — distinct from `"completed"` (success) and
`"errored"` (a genuine failure). See [skill-update.md](skill-update.md#telemetry) for the full
set of `outcome` values.

| Scenario | Events fired |
|---|---|
| Skill removed successfully | 1 × `skill_removed` |
| Skill not installed | 0 |
| Confirmation declined | 0 |
| Removal fails | 0 |

## Errors

### No input available to confirm

**No input available to confirm** — this specifically means stdin is closed or already at EOF when the prompt runs without `--yes` passed. workbench detects that immediately and reports an error rather than silently declining, so a script can't mistake "nothing was installed" for success:

```
Error: Cannot ask for confirmation: no input available.
  Re-run with --yes to skip the prompt, or run in an interactive terminal.
```

### Resolving the skill and repository

Can occur before you're asked to confirm — resolving `SKILL`/`REPO` against the active scope's lock file (steps 1–3 of [What happens](#what-happens)).

**Skill not installed (`REPO SKILL` form)** — exits non-zero if the skill is not found in the active scope:

```
Error: 'atlantis' from 'xero-internal/skills' is not installed in the local scope.
  Run: workbench skill list
```

**Skill not installed (bare `SKILL` form)** — exits non-zero if no repo in the active scope provides it:

```
Error: 'atlantis' is not installed in the local scope.
  Run: workbench skill list
```

**Ambiguous skill name** — when more than one installed repo in the active scope provides `SKILL`, you're prompted to pick one:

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

### Removing the skill

Can occur after you confirm, during the edit → reconcile → verify sequence (step 4 of [What happens > `REPO SKILL` form](#repo-skill-form)) — each error below is named after the specific sub-step that produces it.

**apm.yml edit — not declared in apm.yml** — the skill was confirmed installed via the lock file, but its repository has no matching entry (or no matching `skills:` entry) in `apm.yml` — a manifest/lock mismatch. No edit is made and reconciliation never runs:

```
Error: 'atlantis' from 'xero-internal/skills' is not declared in apm.yml (apm.yml and apm.lock.yaml mismatch). Double check your inputs and/or run `workbench restore` (or `workbench restore --global` when removing globally) to reconcile your agent resources and lock file with apm.yml before re-running the command.
```

**Reconcile — reconciliation failed** — the `apm.yml` edit succeeded but reconciling deployed files/lockfile against it failed. The edit is rolled back to its original content before this error is raised, so apm.yml is left exactly as it was before the command ran:

```
Error: Could not reconcile your agent resources. apm.yml has been rolled back and left unchanged.
```

**Post-removal verify — files still present after removal** — workbench verifies the skill directory is gone after removal and exits non-zero if it is not. The most common cause: `apm.yml` (or `~/.apm/apm.yml` for `--global`) has no `targets:` declared, so auto-detect only resolves harnesses with their own marker present (e.g. `.claude/`, `.cursor/`) — it can silently skip a harness whose skills deploy under the shared `.agents/` directory (copilot, cursor etc.) if that harness's own marker isn't there to detect. The error names this potential cause directly and recommends declaring `targets:` in `apm.yml` and running `workbench restore`:

```
Error: Skill 'atlantis' from 'xero-internal/skills' could not be fully removed.
Some skill files may remain on disk.

A likely cause: apm.yml has no 'targets:' declared. Auto-detect only operates on harnesses
with their own marker present (e.g. .claude/, .cursor/) and can silently skip a harness that
deploys skills under the shared .agents/ directory (copilot, cursor, codex, gemini, opencode)
if that harness's own marker isn't there to detect. If this is the case, declare 'targets:' in
apm.yml naming every harness you actually use and run `workbench restore`. This should stop
similar scenarios from recurring.
```

## Related

- Install a skill: [skill-install.md](skill-install.md)
- List installed skills: [skill-list.md](skill-list.md)
- Update installed skills: [skill-update.md](skill-update.md)
