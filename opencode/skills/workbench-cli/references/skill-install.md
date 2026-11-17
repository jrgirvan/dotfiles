# workbench skill install

Install a skill by name (marketplace lookup) or directly from a known GitHub repository.

## tl;dr

```bash
# Marketplace lookup — finds the repo for you
workbench skill install [--target TARGET] [--global] SKILL

# Direct install — specify the repo explicitly
workbench skill install [--org ORG] [--target TARGET] [--global] REPO SKILL
```

## Arguments

| Form | Arguments | Behaviour |
|---|---|---|
| Marketplace | `SKILL` | Looks up `SKILL` in the marketplace; shows resolved skill details and asks for confirmation. Prompts to choose a repo first if multiple repos publish it. |
| Direct | `REPO SKILL` | Installs `SKILL` from `REPO` without a marketplace lookup |

## Options

| Option | Env var | Default | Description |
|---|---|---|---|
| `--org ORG` | `WORKBENCH_ORG` | `xero-internal` | GitHub org used when `REPO` is a bare repo name |
| `--target TARGET` | — | auto-detect | AI harness to deploy to (e.g. `claude`, `copilot`, `cursor`, `windsurf`). Comma-separate for multiple (e.g. `--target claude,cursor`); use `--target all` for every harness. |
| `--global` / `-g` | — | false | Install at user scope. The skill is available across all repos on this machine without modifying any repo's `apm.yml`; see **Where the files land** below for the harness-specific install paths. |
| `--yes` / `-y` | — | false | Skip the `Install?` confirmation prompt and proceed. Useful in CI or when scripting/agent-driven installs where no one is present to answer the prompt. |

## Repo forms

`REPO` is parsed with apm-cli's own reference parser, so workbench accepts every GitHub-equivalent spelling apm-cli does — a plain shorthand, a full URL (with or without `.git`), or an SSH form:

| Input | Resolves to |
|---|---|
| `skills` | `xero-internal/skills` (uses `--org` / `WORKBENCH_ORG`) |
| `dotnet/skills` | `dotnet/skills` |
| `github.com/dotnet/skills` | `dotnet/skills` |
| `https://github.com/dotnet/skills` | `dotnet/skills` |
| `https://github.com/dotnet/skills.git` | `dotnet/skills` |
| `https://github.com/dotnet/skills/` | `dotnet/skills` |
| `https://www.github.com/dotnet/skills` | `dotnet/skills` |
| `git@github.com:dotnet/skills.git` | `dotnet/skills` |
| `ssh://git@github.com/dotnet/skills.git` | `dotnet/skills` |

### Not supported

apm-cli itself accepts a few forms workbench doesn't (yet) model. `REPO` is rejected with a clear, specific error rather than a silent misparse:

| Input example | Error |
|---|---|
| `owner/repo#v1.0.0` (a version/branch/commit pin) | `Version pinning is not supported yet, got: 'owner/repo#v1.0.0'. Drop the '#v1.0.0' suffix.` |
| `gitlab.com/owner/repo` (a non-GitHub host) | `Only GitHub repositories are supported, got: 'gitlab.com/owner/repo'` |
| `owner/repo/skills/review` (apm-cli's virtual sub-path syntax) | `Sub-paths are not supported, got: 'owner/repo/skills/review'. Pass the skill as a separate SKILL argument instead.` |
| `./local/pkg` or `/abs/path` (a local filesystem path) | `Local paths are not supported, got: './local/pkg'` |

## Examples

Install by name (marketplace looks up the repo):

```bash
workbench skill install atlantis
```

Install the `atlantis` skill from the Xero skills repo directly (bare repo name, resolves to `xero-internal/skills`):

```bash
workbench skill install skills atlantis
```

Install targeting Claude Code explicitly:

```bash
workbench skill install --target claude skills atlantis
```

Install from an explicit `owner/repo`:

```bash
workbench skill install xero-internal/skills atlantis
```

Install from a full URL:

```bash
workbench skill install https://github.com/xero-internal/skills atlantis
```

Install via SSH:

```bash
workbench skill install git@github.com:xero-internal/skills.git atlantis
```

Override the default org via env var:

```bash
WORKBENCH_ORG=xero-internal-actions-poc workbench skill install my-skills-repo my-skill
```

Install to user scope (available across all repos on this machine):

```bash
workbench skill install --global skills atlantis
```

Install to user scope targeting Claude Code explicitly:

```bash
workbench skill install -g --target claude skills atlantis
```

## What happens

1. **Marketplace mode** (single argument): the marketplace is queried for skills named `SKILL`. If exactly one match is found, a summary table (skill, repository, source, target, scope) is shown. If multiple repos publish that skill, you are shown a numbered list (with type and description for each) and prompted to choose, after which the same summary table is shown. This prompt can't be skipped with `--yes` — nothing can guess which repo you meant — so a non-interactive run (CI, an agent) must resolve the ambiguity itself, e.g. by using direct mode (`REPO SKILL`) instead.
2. **Direct mode** (two arguments): `REPO` is normalised to `owner/repo`, then the summary table is shown.
3. The same summary table (skill, repository, source, target, scope) is shown in all three cases — direct mode, a unique marketplace match, and after choosing from a marketplace list — followed by the same `Install?` confirmation prompt (defaults to no). Pass `--yes` to skip this prompt.
4. On confirmation, the skill is deployed to your AI harness. With `--global` the skill is installed to the harness's user-scoped directory and becomes available across all repos on this machine.
5. On decline (typed `n`), the command prints `Aborted.` and makes no changes — this is a clean, expected outcome, not an error (see **Exit codes** below). Ctrl+C at this prompt, or at the marketplace disambiguation prompt above, is treated differently: it's an abort, not an answer, and exits non-zero like any other interrupt.

> **A second, apm-owned prompt may appear after you confirm.** apm-cli itself — invoked in-process to do the actual deployment — asks its own questions when relevant, independent of workbench's `Install?` prompt and not skipped by workbench's `--yes`. These are apm-cli's own manifest concepts (e.g. an MCP — Model Context Protocol — server entry a skill declares), not something workbench itself manages; workbench doesn't suppress or intercept them, so they can still surface. For example:
>
> - `Trust <package>?` when the skill declares an executable (an MCP server command, a script) that hasn't been approved yet, and
> - `Replace MCP server '<name>'?` when it declares an MCP server whose name collides with one already declared.
>
> Answer these interactively the same way as any other confirmation. apm-cli has its own handling for non-interactive contexts on prompts like these, and workbench doesn't currently handle/bypass them — so a non-interactive run can still hit one unexpectedly and fail.
>
> **Multi-harness repos:** If your repo's `apm.yml` declares more than one harness (e.g. `targets: [claude, cursor]`), installing with a narrower `--target` deploys to that harness only; the others fall behind until the next `workbench restore` with no `--target` override (or `-t all`), which always re-syncs every declared harness. See [`references/restore.md`](restore.md#keeping-multiple-harnesses-in-sync) for details.

## Exit codes

| Outcome | Exit code |
|---|---|
| Skill installed | 0 |
| Declined the `Install?` prompt (typed `n`) | 0 |
| Ctrl+C at any prompt | non-zero |
| No input available to answer any prompt — when run non-interactively (e.g. CI, an agent) | non-zero |
| Genuine failure (harness not detected, skill not found, network error, etc.) | non-zero |

## Telemetry

`command_run`'s `outcome` property distinguishes these non-error, non-zero-exit-code cases from
a genuine failure — see [skill-update.md](skill-update.md#telemetry) for the full set of
`outcome` values.

## Global installation (`--global`)

Without `--global`, apm deploys the skill into the **current project directory** (e.g. `.claude/skills/`, `.agents/skills/`) and records the dependency in `apm.yml`. The skill only exists in that repo; teammates get it by running `workbench restore` after cloning.

With `--global` / `-g`, apm deploys the skill to each detected harness's **user-scoped directory** instead. The skill becomes available in every project on your machine.

### Harness detection with `--global`

`--target` is not required. When omitted, apm auto-detects by checking which harness config directories already exist under your home folder (`~/.claude`, `~/.copilot`, `~/.cursor`, etc.) and deploys to **every harness detected — not just one**. If your machine has both Claude Code and GitHub Copilot set up, for example, a single `--global` install writes to both harnesses' skill directories in the same run.

If no harness directory is detected at all, apm-cli's own default would be GitHub Copilot — workbench overrides that and falls back to **Claude Code** instead, since it's the more widely used harness at Xero.

```bash
# Machine has both ~/.claude and ~/.copilot set up — installs to BOTH
workbench skill install --global skills atlantis

# Restrict to a single harness explicitly
workbench skill install --global --target claude skills atlantis
```

### Where the files land

apm routes to each detected harness's user-level location, not the project directory. Most harnesses share a single cross-tool directory per apm's "skills convergence" scheme — Claude Code, Windsurf, and Kiro are the exceptions and keep their own root:

| Harness | User-scope path |
|---------|-----------------|
| Claude Code | `~/.claude/skills/<name>/` |
| GitHub Copilot | `~/.agents/skills/<name>/` |
| Cursor | `~/.agents/skills/<name>/` |
| OpenCode | `~/.agents/skills/<name>/` |
| Gemini CLI | `~/.agents/skills/<name>/` |
| Codex CLI | `~/.agents/skills/<name>/` |
| Windsurf | `~/.codeium/windsurf/skills/<name>/` |
| Kiro | `~/.kiro/skills/<name>/` |

> `~/.apm/` shown in the confirmation output is apm's own config directory. The skill content itself lands at the harness path(s) above.

### Project-scoped vs. `--global`

| | Project-scoped | `--global` |
|---|---|---|
| Deployed to | `.claude/skills/`, `.agents/skills/`, etc. | Harness user dirs (`~/.claude/skills/`, `~/.agents/skills/`, etc. — often more than one at once) |
| Recorded in `apm.yml` | Yes | No — personal only |
| Available in | That repo only | Every project on this machine |
| Shared with teammates | Via git (`apm.yml`) | No |

## Harness auto-detection

When `--target` is omitted, harness detection is delegated to apm, which inspects project markers automatically. If no harness is detected, pass `--target` explicitly.

## Errors

If the install fails, the command exits non-zero and prints a message. Common causes:

**No input available to confirm** — this specifically means stdin is closed or already at EOF when the prompt runs without `--yes` passed. workbench detects that immediately and reports an error rather than silently declining, so a script can't mistake "nothing was installed" for success:

```
Error: Cannot ask for confirmation: no input available.
  Re-run with --yes to skip the prompt, or run in an interactive terminal.
```

**No input available to choose a repository** — marketplace mode with an ambiguous `SKILL` (more than one repo publishes a skill with the same name), with stdin closed or already at EOF when the numbered selection prompt runs. Since there's no `--yes` equivalent for this prompt, the more robust fix is to disambiguate up front with direct mode instead:

```
Error: Cannot ask which repository to use: no input available.
  Re-run naming the repository explicitly (REPO SKILL), or run in an interactive terminal.
```

**No AI harness detected** — run the command from a project directory that has a recognised harness marker, or pass `--target` explicitly:

```bash
workbench skill install --target claude skills atlantis
```

**Skill not found in repository** — apm exits 0 even when the named skill doesn't exist in a bundle. workbench detects this and surfaces a clear error:

```
Error: Skill 'my-skill' was not found in 'xero-internal/skills'.
Make sure 'my-skill' exists as a skill in that repository.
```

When this happens, workbench automatically removes the repository entry that apm added to `apm.yml` and `apm.lock.yaml`, leaving your manifest unchanged from its pre-install state.

After install, workbench checks whether the skill was actually deployed. When `--target` is specified, only that harness's directory is checked. When auto-detecting, all known locations are scanned.

Project-scope skills land in:

- `.claude/skills/` — claude target
- `.agents/skills/` — copilot, cursor, codex, gemini, opencode, agent-skills, antigravity
- `.windsurf/skills/` — windsurf target
- `.kiro/skills/` — kiro target
- `apm_modules/<owner>/<repo>/skills/` — always checked regardless of target (SKILL_BUNDLE package cache)

Global-scope skills (`--global`) land in:

- `~/.claude/skills/` — claude target (respects `$CLAUDE_CONFIG_DIR` if set)
- `~/.agents/skills/` — copilot, cursor, codex, gemini, opencode (the same convergence path as project scope — see **Where the files land** above)
- `~/.codeium/windsurf/skills/` — windsurf target
- `~/.kiro/skills/` — kiro target

All paths work on macOS, Linux, and Windows.
