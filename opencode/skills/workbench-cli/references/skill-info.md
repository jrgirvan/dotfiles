# workbench skill info

Show detailed information about a skill from the marketplace.

## tl;dr

```bash
workbench skill info NAME
```

## Arguments

| Argument | Description |
|---|---|
| `NAME` | Exact skill name to look up (case-insensitive) |

## Examples

Look up a skill by name:

```bash
workbench skill info atlantis
```

## Output

The command prints a card for each skill matching the name. When the skill is installed (in any scope), its installation scope and an update hint (if applicable) are also shown.

```
Name         : atlantis
Author       : xero-internal/shepherds
Type         : 💎 Endorsed
Version      : 1.0.1
Status       : Installed (global)

About        : Xero's tool for PR-driven Terraform automation (Atlantis-as-a-Service / AaaS).

Description  :
  Guides engineers through setting up, configuring, using, and troubleshooting
  Atlantis (Atlantis-as-a-Service / AaaS) for GitOps Terraform workflows at Xero.

Source       : https://github.com/xero-internal/skills
Marketplace  : https://skills.workbench.xero.dev/skill/xero-internal/skills/atlantis

An update to this skill is available, run workbench skill update xero-internal/skills atlantis to update
```

Fields that the API does not return for a skill (author, version, description, marketplace URL) are omitted rather than shown as blank.

## Type labels

| API value | Display |
|---|---|
| `Recommended` | `⭐ Recommended` |
| `Endorsed` | `💎 Endorsed` |
| `Community` | `🤝 Community` |
| `Third-Party` | `🌐 Third-Party` |
| anything else | the raw value |

## Installation status

| Scenario | Status shown |
|---|---|
| Not installed anywhere | `Not Installed` |
| Installed globally only | `Installed (global)` |
| Installed locally only | `Installed (local)` |
| Installed in both scopes | `Installed (global + local)` |

Global scope uses `~/.apm/apm.lock.yaml`; local scope uses `apm.lock.yaml` in the exact current directory (parent directories are not searched).

## Multiple matches

When multiple skills share the same name (e.g. from different repositories), all matching cards are shown sequentially separated by a blank line. No disambiguation prompt is shown — `skill info` is read-only.

## Update hint

When the skill is installed and the installed version (read from the deployed `SKILL.md`) differs from the marketplace version, the command prints:

```
An update to this skill is available, run workbench skill update <repo> <name> to update
```

No hint is shown when the installed version cannot be read (e.g. `SKILL.md` is absent or has no version field) — the command degrades gracefully rather than reporting a false update.

## Not found

When no skill matches the given name, the command exits 0 with:

```
Skill not found, try workbench skill search <name> to search for options.
```

## Errors

**Network or API error** — exits non-zero with a user-friendly message.

**Missing `NAME` argument** — exits non-zero with usage help.

## Related

- Search for skills: [skill-search.md](skill-search.md)
- Install a skill: [skill-install.md](skill-install.md)
- Update an installed skill: [skill-update.md](skill-update.md)
- List installed skills: [skill-list.md](skill-list.md)
