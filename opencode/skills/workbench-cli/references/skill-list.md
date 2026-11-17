# workbench skill list

List all installed skills, split into Global and Local scopes.

## tl;dr

```bash
workbench skill list
```

## Examples

List all installed skills:

```bash
workbench skill list
```

## Output

Skills are grouped under two headings. Each row shows the skill name, the repository it came from, and its version (when available from the deployed `SKILL.md`).

```
Global skills
  atlantis                         github.com/xero-internal/skills  1.0.1
  xero-ptp-assessment              github.com/xero-internal/skills  2.0.0

Local skills
  my-custom-skill                  github.com/my-org/my-skills
```

If no skills are installed in a scope, `(no skills installed)` is shown for that scope.

```
Global skills
  (no skills installed)

Local skills
  (no skills installed)
```

## Scopes

| Scope | Source | Where skills are installed |
|---|---|---|
| Global | `~/.apm/apm.lock.yaml` | Harness user dirs (`~/.claude/skills/`, etc.) — available across all projects |
| Local | `apm.lock.yaml` in the current directory | Project dirs (`.claude/skills/`, `.agents/skills/`, etc.) — this directory only |

Only direct dependencies are shown. Transitive dependencies (skills pulled in by other skills) are omitted.

## Errors

**Corrupt lock file** — if `apm.lock.yaml` exists but cannot be parsed, the command exits non-zero with a message indicating the file path:

```
Error: Failed to parse lock file: /path/to/apm.lock.yaml
```

**Corrupt `apm.yml`** — if `apm.yml` exists but contains invalid YAML, the command exits non-zero:

```
Error: Failed to read /path/to/apm.yml: ...
```

Missing files are silently skipped — running `workbench skill list` in a directory with no `apm.lock.yaml` is not an error.

## Related

- Install a skill: [skill-install.md](skill-install.md)
- Update installed skills: [skill-update.md](skill-update.md)
- Remove an installed skill: [skill-remove.md](skill-remove.md)
- Search for skills: [skill-search.md](skill-search.md)
