# workbench skill search

Search the marketplace for skills whose name or description matches a query.

## tl;dr

```bash
workbench skill search QUERY
```

## Arguments

| Argument | Description |
|---|---|
| `QUERY` | Case-insensitive substring matched against skill name and description |

## Examples

Search by name:

```bash
workbench skill search atlantis
```

Search by keyword in description:

```bash
workbench skill search terraform
```

## Output

Every result shows the skill name, its `owner/repo`, and a short description.

`Recommended` and `Endorsed` skills are shown with an emoji and tier name
after the repo, e.g. `💎 Endorsed`:

```
atlantis (xero-internal/skills) 💎 Endorsed
  Terraform automation via Atlantis.
```

`Community` and `Third-Party` skills carry no tier label — the line ends
after the repo:

```
terraform-lint (some-org/skills)
  Lints Terraform configs before apply.
```

## What happens

1. The marketplace is queried for all skills whose name or description contains `QUERY`.
2. Matches are printed in the order the API returns them.
3. If no skills match, a hint to install directly by repo is shown.

## Next step

Install a skill found in search results:

```bash
workbench skill install SKILL
# or, if you know the repo:
workbench skill install REPO SKILL
```

See [skill-install.md](skill-install.md) for full install reference.
