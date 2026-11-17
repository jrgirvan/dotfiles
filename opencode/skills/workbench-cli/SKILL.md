---
name: workbench-cli
description: Use the workbench (or xwb) CLI to search, install, update, remove, and list AI agent skills from Xero's internal skill marketplace, to restore a repo's declared skills via apm.yml, and to install Xero Harness (Xero's AI-driven development lifecycle) for a project via `workbench harness init`. Use this whenever the user wants to find, add, update, or clean up a skill for Claude Code or another AI harness, either for the current project or globally across their machine, or wants to set up Xero Harness — even if they just say "install skill X" or "what skills do I have" without naming the CLI.
metadata:
  owner: xero-internal/shepherds
  version: "1.0.0"
---

# Workbench CLI

`workbench` (aliased as `xwb`) discovers and manages AI agent skills — both for the current
project and globally across every project on this machine. Everything this skill needs is bundled
alongside this file; it does not depend on any file outside this skill's own directory, since it
may be installed on a machine that has never cloned the `workbench-cli` source repo.

## Getting Help

Run `workbench --help` to see all top-level commands. Run `workbench <command> --help` for usage:

```
workbench --help
workbench skill --help
workbench skill install --help
workbench skill search --help
workbench skill list --help
workbench skill info --help
workbench skill update --help
workbench skill remove --help
workbench restore --help
workbench harness init --help
workbench harness upgrade --help
workbench harness repos add --help
workbench harness repos remove --help
workbench harness repos sync --help
```

## Glossary

**Skill** — A packaged set of instructions (a `SKILL.md` file plus optional supporting files) that
teaches an AI agent how to perform a task or use a tool.

**Scope** — Skills are installed either **locally** (recorded in the current project's `apm.yml`,
deployed under `.claude/`, `.agents/`, etc.) or **globally** (`--global`/`-g`, available across
every project on this machine, not recorded in any project's manifest).

**Marketplace** — Xero's internal skill catalogue. `workbench skill search` and
`workbench skill install <name>` (without a repo) look skills up here by name or description.

## Common Commands

| Command | Purpose |
| --- | --- |
| `workbench skill search QUERY` | Find skills in the marketplace by name or description |
| `workbench skill install [REPO] SKILL` | Install a skill, by marketplace name or directly from a repo |
| `workbench skill list` | List installed skills |
| `workbench skill info NAME` | Show details for an installed or marketplace skill |
| `workbench skill update [[REPO] SKILL] [--check]` | Check for and apply skill updates |
| `workbench skill remove [REPO] SKILL` | Remove an installed skill |
| `workbench restore [--target TARGET] [--global]` | Reconcile local setup with `apm.yml` — not just first-time install, also re-syncs after `apm.yml` changes; project scope by default, `--global` for `~/.apm/apm.yml` |
| `workbench harness init [--force] [--yes]` | Install Xero Harness into the current project (installs the `aidlc` binary first if missing, after confirmation) |
| `workbench harness upgrade` | Upgrade the Xero plugin in the current project to the latest version (first brings `aidlc` to the pinned version, like `harness sync`) |
| `workbench harness sync [--force]` | Install or update the `aidlc` binary to the version this workbench pins; works from anywhere. `--force` reinstalls it without checking it first |
| `workbench doctor [--only aidlc] [--json]` | Show whether workbench, `aidlc` and the Harness plugin are in place; `--only aidlc` prints a notice only when `aidlc` needs attention (always exits 0); `--json` prints JSON; only looks |
| `workbench harness repos add REPO... [--branch B] [--dir D]` | Declare repo(s) (`NAME` or `ORG/NAME`) in `repos.json`, creating it (a hub repo) on first use |
| `workbench harness repos remove REPO...` | Un-declare repo(s) (`NAME` or `ORG/NAME`) from `repos.json`; never deletes the sibling directory |
| `workbench harness repos sync [--force] [--yes]` | Clone/reconcile the repos in `repos.json` |

Add `--global`/`-g` to `install`, `update`, `remove`, or `restore` to operate at user scope
instead of the current project. Every command also accepts `--help` for its full flag list.

### Quick examples

```bash
workbench skill search terraform                       # find a skill by keyword
workbench skill install atlantis                       # install by marketplace name
workbench skill install xero-internal/skills atlantis  # install directly from a repo
workbench skill install --global atlantis               # install for every project on this machine
workbench skill list                                    # see what's installed, global vs local
workbench skill update --check                          # see what's outdated, without changing anything
workbench skill update atlantis                         # update one installed skill
workbench skill remove atlantis                         # remove an installed skill
workbench restore                                       # sync this repo's setup to match apm.yml (install + remove as needed)
workbench restore --target claude                       # same sync, scoped to one harness
workbench restore --global                              # sync globally-installed agent resources to match ~/.apm/apm.yml
workbench harness init                                    # install Xero Harness into the current project
workbench harness init --yes                              # same, skipping the confirmation prompt
workbench harness repos add checkout-web checkout-bff     # declare repos, creating repos.json on first use
workbench harness repos add xero-internal-actions-poc/my-repo   # ORG/NAME for the actions-poc org
workbench harness repos sync                              # clone/reconcile the declared repos
workbench harness repos remove checkout-bff               # un-declare a repo (directory left alone)
```

## Reference Docs

For a command's exact arguments, options, output format, and error messages, read the matching
bundled reference file (in `references/` next to this file) before answering questions or running
a workflow that depends on those specifics:

- [`references/skill-install.md`](references/skill-install.md) — install a skill (marketplace or direct repo, `--global`, `--target`, `--org`, where files land)
- [`references/skill-search.md`](references/skill-search.md) — search the marketplace
- [`references/skill-list.md`](references/skill-list.md) — list installed skills (global vs local)
- [`references/skill-info.md`](references/skill-info.md) — show details for one skill, installation status, update hints
- [`references/skill-update.md`](references/skill-update.md) — check for and apply updates, bulk vs targeted, scopes
- [`references/skill-remove.md`](references/skill-remove.md) — remove an installed skill, multi-skill repo handling
- [`references/restore.md`](references/restore.md) — reconcile local setup with `apm.yml` (install + remove, lockfile sync)
- [`references/harness-init.md`](references/harness-init.md) — install Xero Harness for a project (preflight checks, what happens, errors)
- [`references/harness-repos.md`](references/harness-repos.md) — manage a multi-repo (hub-repo) Xero Harness workspace: `repos add`/`remove`/`sync`, `repos.json`
